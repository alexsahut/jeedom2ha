#!/usr/bin/env node
/** Story 20.0 — lanceur du gate. Ne pas exécuter sans relecture ClaudeBox. */

import { execFile } from 'node:child_process';
import { mkdir, readFile, rm, stat, writeFile } from 'node:fs/promises';
import { lstat, realpath } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { assertNoOverrideOn, compareWitness, countWindow, takeWitness } from './lib/box-witness.mjs';
import { installInterceptor, ROUTE_FETCH_TIMEOUT_MS } from './lib/interceptor.mjs';
import { loadPlaywright } from './lib/playwright.mjs';
import { requireGateEnv, requireGateOrigin } from './lib/gate-env.mjs';
import {
  ac4Values,
  artifactsContain,
  calculateChecks,
  compareProbes,
  CONFIG_KEYS,
  extractBridgeStatus,
  extractConfigValues,
  hashValue,
  parseCredentials,
  sanitizeConsoleErrors,
  sanitizeReason,
  summarizeJournal,
  normalizeParcoursRecord,
} from './lib/report.mjs';
import { createState } from './lib/simulate.mjs';
import { setRoomExclusionBase } from './lib/simulate.mjs';
import { classifyRequest } from './lib/policy.mjs';

// Défaut neutre, jamais contacté : l'outil s'arrête si la variable manque ou n'est pas une origine https exacte.
const ORIGIN = process.env.JEEDOM2HA_GATE_ORIGIN || 'https://domobox.example.org';
const PLUGIN = '/index.php?v=d&m=jeedom2ha&p=jeedom2ha';
const CREDENTIALS = process.env.JEEDOM2HA_GATE_CREDENTIALS
  || '/home/dev/.config/jeedom2ha-gate/jeedom.env';

/** Lance le self-test isolé avant tout contact avec la box. */
function runChild(file) {
  return new Promise((resolve, reject) => {
    execFile(process.execPath, [file], { encoding: 'utf8', timeout: 120_000 }, (error) => {
      if (error) reject(new Error(`processus-echec: ${error.message}`));
      else resolve();
    });
  });
}

function withTimeout(promise, milliseconds, reason) {
  let timer;
  return Promise.race([
    promise,
    new Promise((_, reject) => { timer = setTimeout(() => reject(new Error(reason)), milliseconds); }),
  ]).finally(() => clearTimeout(timer));
}

export function journalEntriesSnapshot(journal) {
  const snapshot = (journal?.entries ?? []).map((entry) => Object.freeze({ ...entry }));
  return Object.freeze(snapshot);
}

function navigationFailure(journal, url) {
  const entry = {
    timestamp: new Date().toISOString(), method: 'GET', resourceType: 'document',
    path: (() => { try { return new URL(url).pathname; } catch { return null; } })(),
    action: null, verdict: 'navigation-non-autorisee', reason: 'navigation-non-autorisee',
  };
  journal.entries.push(entry);
  journal.failures.push(entry);
  journal.failed = true;
}

/** Les redirections non-navigation (ressources, documents annexes) sont suspectes. */
export function isRedirectedNonNavigationRequest(request) {
  try {
    return request.redirectedFrom() !== null && !request.isNavigationRequest();
  } catch {
    // Une exception empêche de prouver l'absence de redirection : refus par défaut.
    return true;
  }
}

export function redirectedRequestFailure(journal, request) {
  const url = request.url();
  const entry = {
    timestamp: new Date().toISOString(),
    method: request.method(), resourceType: request.resourceType(),
    path: (() => { try { return new URL(url).pathname; } catch { return null; } })(),
    action: null, verdict: 'redirection-non-autorisee', reason: 'redirection-non-autorisee',
  };
  journal.entries.push(entry);
  journal.failures.push(entry);
  journal.failed = true;
}

/** Journalise sans valeur le seul essai de connexion autorisé. */
export function recordLoginAttempt(journal, accepted) {
  const entry = {
    timestamp: new Date().toISOString(),
    method: 'POST', resourceType: 'request', path: '/core/ajax/user.ajax.php',
    action: 'login', verdict: 'auth', reason: accepted ? 'connexion-ok' : 'connexion-refusee',
  };
  journal.entries.push(entry);
  if (!accepted) failJournal(journal, entry);
  return entry;
}

function failJournal(journal, entry) {
  journal.failures.push(entry);
  journal.failed = true;
}

export function documentAllowed(url, ctx) {
  return classifyRequest({ method: 'GET', url, resourceType: 'document', postData: null, headers: {} }, ctx).verdict === 'document';
}

/** Contrôle réponses de navigation et toutes les URL de leur chaîne de redirection. */
export function installNavigationGuard(context, ctx, journal) {
  context.on('response', (response) => {
    try {
      const request = response.request();
      if (!request.isNavigationRequest()) return;
      const chain = [];
      for (let cursor = request; cursor; cursor = cursor.redirectedFrom()) chain.push(cursor.url());
      chain.push(response.url());
      for (const url of new Set(chain)) if (!documentAllowed(url, ctx)) navigationFailure(journal, url);
    } catch {
      navigationFailure(journal, 'about:blank');
    }
  });
}

export function assertOpenPagesAllowed(context, ctx, journal) {
  for (const page of context.pages()) {
    const url = page.url();
    if (url !== 'about:blank' && !documentAllowed(url, ctx)) {
      navigationFailure(journal, url);
      throw new Error('navigation-non-autorisee');
    }
  }
}

// Garde-fou contre un usage accidentel des pouvoirs du lanceur, pas bac à sable :
// un parcours est du code du dépôt, relu avant exécution, dans ce même processus.
const FORBIDDEN_PARCOURS_SOURCE = [/\.route\s*\(/, /\bunroute\b/, /\brouteFromHAR\b/, /\brouteWebSocket\b/, /\.request\b/, /\.context\s*\(/, /\baddInitScript\b/, /\bexposeFunction\b/, /\bexposeBinding\b/, /\bimport\b/, /\brequire\b/, /\bimport\s*\(/];

export async function loadParcours(modulePath) {
  const resolved = path.resolve(modulePath);
  const source = await readFile(resolved, 'utf8');
  if (FORBIDDEN_PARCOURS_SOURCE.some((pattern) => pattern.test(source))) throw new Error('parcours-refuse');
  return import(pathToFileURL(resolved).href);
}

// Story 24.11 : déclaration d'une cible à l'exécution, bornée. Un parcours qui exporte `dynamicTarget`
// doit l'exporter à `true` exactement, avec `declaredEquipments` et `declaredPublicationOverrides` vides :
// la seule cible possible est alors celle que `helpers.declareTarget` accepte (voir `createDeclareTarget`).
// Un parcours sans `dynamicTarget` garde ses déclarations statiques (y compris `{}` en lecture seule) et ne
// reçoit jamais `declareTarget`.
function isEmptyPlainObject(value) {
  return !!value && typeof value === 'object' && !Array.isArray(value)
    && Object.getPrototypeOf(value) === Object.prototype && Object.keys(value).length === 0;
}

export function isValidDynamicTargetDeclaration(parcours) {
  if (parcours.dynamicTarget === undefined) return true;
  if (parcours.dynamicTarget !== true) return false;
  return isEmptyPlainObject(parcours.declaredEquipments) && isEmptyPlainObject(parcours.declaredPublicationOverrides);
}

// Actions d'écriture ou d'effet de bord (policy.mjs) : leur présence au journal, simulée ou refusée,
// interdit toute déclaration de cible après coup.
const TARGET_WRITE_ACTIONS = new Set([
  'saveMappingOverride', 'revertMappingOverride', 'savePublicationOverride', 'revertPublicationOverride',
  'saveRoomExclusion', 'scanTopology', 'executeHaAction', 'saveFilteringConfig', 'forceMqttManagerImport',
  'testMqttConnection',
  'saveScenarioPublication', // front v3 (Lot 4a)
]);
const TARGET_ID = /^[1-9][0-9]{0,9}$/;

/** Vrai si le journal contient déjà une écriture interceptée (simulée ou refusée). */
export function hasInterceptedWrite(entries) {
  return (entries ?? []).some((entry) => !!entry
    && (entry.verdict === 'simulee' || TARGET_WRITE_ACTIONS.has(entry.action)));
}

/**
 * Story 24.11 : fabrique `helpers.declareTarget(eqId)`. Utilisable une seule fois (un appel refusé
 * consomme aussi le droit), avant toute écriture interceptée, pour un id numérique sans réglage dans le
 * témoin « avant ». N'ajoute l'id qu'aux deux déclarations d'écriture de publication, avec
 * `{ commands: [] }`, et l'écrit dans le rapport (`cible`). La politique d'interception n'est pas touchée :
 * elle continue de n'admettre, en simulation, que les écritures d'un équipement déclaré.
 */
export function createDeclareTarget({ before, ctx, journal, record }) {
  let used = false;
  return (eqId) => {
    if (used) throw new Error('cible-deja-declaree');
    used = true;
    if (journal?.failed || hasInterceptedWrite(journal?.entries)) throw new Error('cible-apres-ecriture');
    const id = typeof eqId === 'number' && Number.isSafeInteger(eqId) ? String(eqId) : eqId;
    if (typeof id !== 'string' || !TARGET_ID.test(id)) throw new Error('cible-id-invalide');
    assertNoOverrideOn(before, [id]);
    if (!isEmptyPlainObject(ctx?.declaredEquipments) || !isEmptyPlainObject(ctx?.declaredPublicationOverrides)) {
      throw new Error('cible-declarations-non-vides');
    }
    record('cible', id);
    ctx.declaredEquipments[id] = { commands: [] };
    ctx.declaredPublicationOverrides[id] = { commands: [] };
    return id;
  };
}

/**
 * Story 24.11 (revue Codex P2) : vrai si `declareTarget(eqId)` accepterait cet id d'après le témoin « avant »
 * (id numérique, aucun réglage d'équipement NI de commande). Lecture seule : ne consomme pas la déclaration.
 * Permet au parcours d'écarter pendant la recherche un candidat portant un réglage invisible dans la vue
 * (type HA forcé sur une commande), au lieu d'échouer sur la déclaration et d'interrompre le parcours.
 */
export function isDeclarableTarget(before, eqId) {
  const id = typeof eqId === 'number' && Number.isSafeInteger(eqId) ? String(eqId) : eqId;
  if (typeof id !== 'string' || !TARGET_ID.test(id)) return false;
  try {
    assertNoOverrideOn(before, [id]);
    return true;
  } catch {
    return false;
  }
}

// Story 20-2 (point 8, revue P2) : `declaredPublicationOverrides` est optionnel — un parcours
// qui ne teste aucun override de publication n'a pas à le déclarer (défaut `{}` au call site).
export function isValidParcours(parcours) {
  // Story 24.11 : une cible choisie à l'exécution exige `dynamicTarget === true` ET des déclarations vides.
  if (parcours && !isValidDynamicTargetDeclaration(parcours)) return false;
  return !!(parcours
    && parcours.name
    && parcours.declaredEquipments
    && Array.isArray(parcours.declaredBascules)
    && typeof parcours.run === 'function');
}

/** Lit les deux paramètres obligatoires du lanceur. */
function parseArgs() {
  const values = process.argv.slice(2);
  const get = (name) => values[values.indexOf(name) + 1];
  if (!get('--parcours') || !get('--report')) {
    throw new Error('usage: --parcours <module> --report <dossier>');
  }
  return { parcours: get('--parcours'), report: get('--report') };
}

/** Lit le fichier protégé d'identifiants sans exposer son contenu. */
async function readCredentials() {
  const details = await stat(CREDENTIALS);
  if ((details.mode & 0o777) !== 0o600) throw new Error('droits-identifiants-non-600');
  return parseCredentials(await readFile(CREDENTIALS, 'utf8'));
}

/** Envoie une sonde AJAX et exige une réponse JSON exploitable. */
export function isExpectedJsonResponse(response) {
  return response?.status?.() === 200;
}

/** Conserve le premier échec tout en permettant aux témoins finaux de se poursuivre. */
export async function captureFinallyFailure(state, operation) {
  try {
    return await operation();
  } catch (error) {
    state.failure ??= error instanceof Error ? error : new Error(String(error));
    return undefined;
  }
}

const REPO_ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..', '..', '..');

function isOutside(root, target) {
  const relative = path.relative(root, target);
  return relative === '..' || relative.startsWith(`..${path.sep}`) || path.isAbsolute(relative);
}

/** Chemin réel du plus proche ancêtre existant (liens symboliques suivis). */
async function realpathOfNearest(target) {
  let current = target;
  for (;;) {
    try {
      return await realpath(current);
    } catch (error) {
      const parent = path.dirname(current);
      if (error?.code !== 'ENOENT' || parent === current) throw error;
      current = parent;
    }
  }
}

/**
 * Échec visible avant la fermeture de la page : exception levée, erreur console (ac3_3) ou requête
 * bloquée (ac3_1). Les écarts du témoin box et des journaux ne sont connus qu'après fermeture.
 */
export function failureVisibleBeforeSeal({ failure, consoleErrors, journal }) {
  return Boolean(failure) || (consoleErrors?.length ?? 0) > 0 || Boolean(journal?.failed);
}

/**
 * Capture pleine page `failure.png` d'un gate en échec, seulement si `JEEDOM2HA_GATE_SCREENSHOT_DIR` est défini.
 * La page montre la configuration réelle : un dossier situé dans le dépôt, y compris à travers un lien symbolique,
 * est refusé, ainsi qu'un `failure.png` existant qui est un lien symbolique. La capture ne fait jamais échouer le
 * gate et ne remplace pas le premier échec.
 */
export async function captureFailureScreenshot(page, { dir = process.env.JEEDOM2HA_GATE_SCREENSHOT_DIR, repoRoot = REPO_ROOT } = {}) {
  if (!dir || !page) return null;
  const target = path.resolve(dir);
  const file = path.join(target, 'failure.png');
  try {
    const realRoot = await realpath(repoRoot);
    // Contrôle avant mkdir : aucun dossier n'est créé dans le dépôt.
    if (!isOutside(repoRoot, target) || !isOutside(realRoot, await realpathOfNearest(target))) {
      console.error('capture-echec-ignoree: dossier-dans-le-depot');
      return null;
    }
    await mkdir(target, { recursive: true });
    if (!isOutside(realRoot, await realpath(target))) {
      console.error('capture-echec-ignoree: dossier-dans-le-depot');
      return null;
    }
    const existing = await lstat(file).catch((error) => {
      if (error?.code === 'ENOENT') return null;
      throw error;
    });
    if (existing?.isSymbolicLink()) {
      console.error('capture-echec-ignoree: lien-symbolique');
      return null;
    }
    await page.screenshot({ path: file, fullPage: true, timeout: 15_000 });
    return file;
  } catch {
    return null;
  }
}

export async function jsonPost(request, url, form) {
  const response = await request.post(url, { form, maxRedirects: 0 });
  if (!isExpectedJsonResponse(response)) throw new Error(`sonde-http-invalide:${response.status()}`);
  return response.json();
}

/** Relève le bridge et les huit clés, bornés strictement à la lecture seule. */
async function probe(request) {
  const bridgeResponse = await jsonPost(
    request,
    `${ORIGIN}/plugins/jeedom2ha/core/ajax/jeedom2ha.ajax.php`,
    { action: 'getBridgeStatus' },
  );
  const configResponses = {};
  for (const key of CONFIG_KEYS) {
    configResponses[key] = await jsonPost(
      request,
      `${ORIGIN}/core/ajax/config.ajax.php`,
      { action: 'getKey', plugin: 'jeedom2ha', key },
    );
  }
  const configValues = extractConfigValues(configResponses);
  return {
    bridge: extractBridgeStatus(bridgeResponse),
    configHash: hashValue(configValues),
    configValues,
  };
}

/** Vérifie que la navigation est restée exactement sur la page plugin attendue. */
function expectedUrl(page) {
  const url = new URL(page.url());
  return url.origin === ORIGIN
    && url.pathname === '/index.php'
    && url.searchParams.get('v') === 'd'
    && url.searchParams.get('m') === 'jeedom2ha'
    && url.searchParams.get('p') === 'jeedom2ha';
}

/** Vérifie les origines de toute la chaîne de redirections. */
function redirectsStayOnOrigin(response) {
  let request = response?.request()?.redirectedFrom();
  while (request) {
    if (new URL(request.url()).origin !== ORIGIN) return false;
    request = request.redirectedFrom();
  }
  return true;
}

/** Ferme toutes les pages, y compris les popups ouvertes par le parcours. */
async function closePages(context) {
  if (!context) return;
  await Promise.all(context.pages().map((page) => page.close().catch(() => undefined)));
}

/**
 * Mène chaque page (popups comprises) vers `about:blank` : un gestionnaire de
 * dialogue accepte `beforeunload` (laisse partir la navigation) et rejette le
 * reste, puis `page.goto('about:blank')` tue les scripts de la page pendant
 * que l'intercepteur de route est encore actif. Une page qui ne finit pas sur
 * `about:blank` (ex. formulaire soumis dans une iframe juste avant) n'est plus
 * couverte par cette garantie : elle est consignée en échec.
 */
export async function neutralizeOpenPages(context, journal) {
  if (!context) return;
  const pages = context.pages();
  for (const page of pages) {
    page.on('dialog', (dialog) => {
      const outcome = dialog.type() === 'beforeunload' ? dialog.accept() : dialog.dismiss();
      outcome.catch(() => undefined);
    });
    await page.goto('about:blank', { timeout: 5000 }).catch(() => undefined);
  }
  let stuck = false;
  for (const page of pages) {
    if (page.url() !== 'about:blank') {
      navigationFailure(journal, page.url());
      stuck = true;
    }
  }
  if (stuck) throw new Error('neutralisation-incomplete');
}

/**
 * CC-43 (reprise) : neutralise les pages avant de cesser de collecter la
 * console puis de couper le réseau du contexte, dans cet ordre précis. Chaque
 * étape est bornée pour que l'échec d'une étape n'empêche jamais les
 * suivantes de s'exécuter — en particulier `setOffline(true)`, seul rempart
 * contre un `sendBeacon` qui survit à son document.
 */
export async function sealContext(context, { journal, stopCollecting } = {}) {
  if (!context) return;
  const state = { failure: undefined };
  await captureFinallyFailure(state, () => neutralizeOpenPages(context, journal));
  await captureFinallyFailure(state, () => stopCollecting?.());
  await captureFinallyFailure(state, () => context.setOffline(true));
  if (state.failure) throw state.failure;
}

const QUIET_WINDOW_MS = 90_000;

/**
 * Calcule le délai de calme restant (fonction pure) : compte depuis le plus tardif de
 * `journal.lastInterceptedAt` (posé dès l'entrée du gestionnaire de route, avant tout
 * `await`) et de l'horodatage de la dernière entrée du journal (qui peut être consignée
 * après coup, par exemple après l'attente du long-polling `changes`). Si aucun des deux
 * n'est lisible, le calme n'est pas prouvé : on attend les 90 s pleines.
 */
export function calculateQuietDelay(journal, now = Date.now()) {
  const intercepted = typeof journal?.lastInterceptedAt === 'number' && Number.isFinite(journal.lastInterceptedAt)
    ? journal.lastInterceptedAt
    : NaN;
  const lastEntry = Date.parse(journal?.entries?.at(-1)?.timestamp ?? '');
  const candidates = [intercepted, lastEntry].filter(Number.isFinite);
  if (candidates.length === 0) return QUIET_WINDOW_MS;
  const last = Math.max(...candidates);
  return Math.max(0, QUIET_WINDOW_MS - (now - last));
}

/**
 * Marge au-delà de `ROUTE_FETCH_TIMEOUT_MS` (interceptor.mjs) : une lecture encore en
 * cours jusqu'à ce timeout ne doit jamais déclencher `requetes-en-cours-timeout` avant
 * que `route.fetch` lui-même n'ait eu la chance d'aboutir ou d'échouer, sans quoi un
 * témoin serait pris pendant qu'une requête tourne encore.
 */
const IN_FLIGHT_WAIT_MS = ROUTE_FETCH_TIMEOUT_MS + 10_000;

/** Attend 90 secondes après la dernière requête enregistrée par l'intercepteur. */
async function waitForQuietWindow(journal) {
  const deadline = Date.now() + IN_FLIGHT_WAIT_MS;
  while ((journal.inFlight ?? 0) > 0) {
    if (Date.now() >= deadline) throw new Error('requetes-en-cours-timeout');
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  await new Promise((resolve) => setTimeout(resolve, calculateQuietDelay(journal)));
}

/** Crée le collecteur borné des constats DOM transmis par le parcours. */
function createRecorder(parcours) {
  return (key, value) => {
    const [safeKey, safeValue] = normalizeParcoursRecord(key, value);
    if (Object.hasOwn(parcours, safeKey)) throw new Error('parcours-record-cle-dupliquee');
    parcours[safeKey] = safeValue;
  };
}

/** Supprime les rapports si un contrôle AC4 détecte une valeur en clair. */
export async function enforceAc4(reportDir, values) {
  const files = ['gate-report.md', 'gate-report.json'].map((name) => path.join(reportDir, name));
  const texts = await Promise.all(files.map((file) => readFile(file, 'utf8')));
  const categories = artifactsContain(values, texts);
  if (categories.length === 0) return;
  await Promise.all(files.map((file) => rm(file, { force: true })));
  await writeFile(path.join(reportDir, 'gate-report-ac4.txt'), `FAIL ac4\n${categories.join('\n')}\n`);
  throw new Error(`ac4-fuite-rapport:${categories.join(',')}`);
}

/** Écrit le rapport final, y compris lorsqu'un parcours a échoué après le témoin initial. */
async function writeReport(reportDir, data, secrets) {
  const { checks, activity } = calculateChecks(data);
  const payload = {
    verdict: !data.failure && Object.values(checks).every(Boolean) ? 'PASS' : 'FAIL',
    checks,
    differences: [...data.witnessDifferences, ...data.probeDifferences],
    window: data.window,
    interceptor: {
      verdicts: summarizeJournal(data.journal),
      failures: data.journal.failures,
      simulated: data.journal.entries.filter(
        (entry) => ['simulee', 'lecture-simulee', 'apercu-simule', 'lecture-derivee'].includes(entry.verdict),
      ),
    },
    console: { count: data.consoleErrors.length, messages: sanitizeConsoleErrors(data.consoleErrors) },
    parcours: data.parcours,
    reason: data.failure ? sanitizeReason(data.failure) : null,
    note: 'badge « pas encore appliqué » non prouvé par le gate',
  };
  const lines = Object.entries(checks).map(([name, pass]) => `- ${name}: ${pass ? 'PASS' : 'FAIL'}`);
  const markdown = [
    '# Gate report',
    '',
    `Verdict: **${payload.verdict}**`,
    '',
    ...(activity ? ['activité sur la box pendant le parcours : parcours non concluant', ''] : []),
    ...lines,
    ...(payload.reason ? ['', `Raison: ${payload.reason}`] : []),
    '',
    payload.note,
    '',
  ].join('\n');
  await mkdir(reportDir, { recursive: true });
  await rm(path.join(reportDir, 'gate-report-ac4.txt'), { force: true });
  await writeFile(path.join(reportDir, 'gate-report.json'), JSON.stringify(payload, null, 2));
  await writeFile(path.join(reportDir, 'gate-report.md'), markdown);
  await enforceAc4(reportDir, secrets);
  return payload;
}

/** Exécute le parcours puis garantit le témoin final et un rapport après témoin initial. */
async function main() {
  const { parcours: modulePath, report: reportDir } = parseArgs();
  requireGateOrigin();
  for (const name of ['JEEDOM2HA_GATE_SSH', 'JEEDOM2HA_GATE_TOOLS', 'JEEDOM2HA_GATE_CREDENTIALS']) requireGateEnv(name);
  const ownDirectory = path.dirname(fileURLToPath(import.meta.url));
  await runChild(path.join(ownDirectory, 'interceptor-selftest.mjs'));
  const credentials = await readCredentials();
  const parcours = await loadParcours(modulePath);
  if (!isValidParcours(parcours)) throw new Error('parcours-invalide');

  const before = await takeWitness();
  if (!before.readable || !['info', 'debug'].includes(before.daemon.logLevel)) {
    throw new Error('temoin-avant-invalide');
  }
  assertNoOverrideOn(before, Object.keys(parcours.declaredEquipments));

  const journal = { entries: [], failed: false, failures: [] };
  const consoleErrors = [];
  const data = {
    journal,
    consoleErrors,
    witnessDifferences: [],
    probeDifferences: [],
    parcours: {},
    window: {},
  };
  let browser;
  let context;
  let failure;
  let probeBefore;
  let probeAfter;
  let authenticated = false;
  let stopConsoleCollection;
  let failurePage;
  try {
    const { chromium } = loadPlaywright();
    browser = await chromium.launch({ headless: true });
    context = await browser.newContext({ serviceWorkers: 'block' });
    const simState = createState();
    const ctx = {
      origin: ORIGIN,
      loginAttempts: 0,
      declaredEquipments: parcours.declaredEquipments,
      declaredPublicationOverrides: parcours.declaredPublicationOverrides || {},
      // Story 25.8 : exclusions de pièce déclarées par le parcours ({ [objectId]: { excluded: '1' | '0' } }), défaut {}.
      declaredRoomExclusions: parcours.declaredRoomExclusions || {},
      // Front v2 (Lot 6) : plugins exclus déclarés par le parcours ({ excludedPlugins: [valeurs], confidencePolicy }), défaut null.
      declaredFilteringConfig: parcours.declaredFilteringConfig || null,
      declaredRescan: parcours.declaredRescan === true,
      // Front v2 (Lot 5) : publications d'équipement simulées déclarées par le parcours ({ [eqId]: true }), défaut {}.
      declaredEquipmentPublications: parcours.declaredEquipmentPublications || {},
      // Front v3 (Lot 4a) : scénarios dont le choix de publication est simulé ({ [scenarioId]: true }), défaut {}.
      declaredScenarioPublications: parcours.declaredScenarioPublications || {},
      lastPreviewType: simState.lastPreviewType,
    };
    // Story 24.11 : un parcours à cible dynamique part de déclarations vides, propres à cette exécution.
    if (parcours.dynamicTarget === true) {
      ctx.declaredEquipments = {};
      ctx.declaredPublicationOverrides = {};
    }
    await installInterceptor(context, { ctx, simState, journal, declaredBascules: parcours.declaredBascules });
    installNavigationGuard(context, ctx, journal);
    context.on('request', (request) => {
      if (isRedirectedNonNavigationRequest(request)) redirectedRequestFailure(journal, request);
    });
    const onConsoleMessage = (message) => { if (message.type() === 'error') consoleErrors.push(message.text()); };
    const onWebError = (webError) => {
      const error = typeof webError?.error === 'function' ? webError.error() : webError;
      consoleErrors.push(error?.message ?? String(error));
    };
    context.on('console', onConsoleMessage);
    context.on('weberror', onWebError);
    stopConsoleCollection = () => {
      context.off('console', onConsoleMessage);
      context.off('weberror', onWebError);
    };
    try {
      const login = await jsonPost(context.request, `${ORIGIN}/core/ajax/user.ajax.php`, {
        action: 'login',
        username: credentials.username,
        password: credentials.password,
        twoFactorCode: '',
        storeConnection: '0',
      });
      if (login?.state !== 'ok') throw new Error('connexion-echouee');
      authenticated = true;
    } finally {
      recordLoginAttempt(journal, authenticated);
    }
    probeBefore = await probe(context.request);
    // Story 25.8 : la liste d'exclusions SIMULÉE part de la valeur RÉELLE de `excludedObjects` (lecture seule, déjà relevée par la
    // sonde) ; la configuration réelle n'est jamais écrite (`saveRoomExclusion` est simulée par la politique).
    setRoomExclusionBase(simState, probeBefore.configValues.excludedObjects);
    const page = await context.newPage();
    failurePage = page;
    const navigation = await page.goto(`${ORIGIN}${PLUGIN}`, { waitUntil: 'load' });
    if (!expectedUrl(page) || !redirectsStayOnOrigin(navigation)) {
      throw new Error('navigation-finale-invalide');
    }
    // Story 24.11 : seul un parcours à cible dynamique reçoit `declareTarget` ; les autres gardent l'appel
    // d'origine, inchangé (branche `else` : le lanceur n'est modifié que par ajout, cf. test 25.4).
    if (parcours.dynamicTarget === true) {
      const record = createRecorder(data.parcours);
      await withTimeout(parcours.run(page, {
        helpers: {
          record,
          journalEntries: () => journalEntriesSnapshot(journal),
          declareTarget: createDeclareTarget({ before, ctx, journal, record }),
          canDeclareTarget: (eqId) => isDeclarableTarget(before, eqId),
        },
      }), 180_000, 'parcours-timeout');
    } else
    await withTimeout(parcours.run(page, {
      helpers: { record: createRecorder(data.parcours), journalEntries: () => journalEntriesSnapshot(journal) },
    }), 180_000, 'parcours-timeout');
    assertOpenPagesAllowed(context, ctx, journal);
  } catch (error) {
    failure = error instanceof Error ? error : new Error(String(error));
  } finally {
    // Point d'appel unique, avant sealContext/closePages : la page est encore affichée.
    if (failureVisibleBeforeSeal({ failure, consoleErrors, journal })) await captureFailureScreenshot(failurePage);
    const finalization = { failure };
    // CC-43 (reprise G43b) : neutraliser les pages (navigation vers about:blank,
    // réseau encore ouvert) avant de couper le réseau du contexte, avant de
    // fermer les pages. Une navigation (formulaire soumis dans une iframe) ou
    // un sendBeacon lancés juste avant la fermeture ne doivent jamais pouvoir
    // atteindre la box en échappant au gestionnaire de route.
    await captureFinallyFailure(finalization, () => sealContext(context, {
      journal,
      stopCollecting: stopConsoleCollection,
    }));
    await captureFinallyFailure(finalization, () => closePages(context));
    if (authenticated) {
      await captureFinallyFailure(finalization, () => waitForQuietWindow(journal));
      probeAfter = await captureFinallyFailure(finalization, () => context ? probe(context.request) : undefined);
    }
    const after = await captureFinallyFailure(finalization, () => takeWitness());
    await captureFinallyFailure(finalization, () => {
      if (!after) throw new Error('temoin-apres-illisible');
      data.witnessDifferences = compareWitness(before, after);
    });
    await captureFinallyFailure(finalization, () => {
      data.probeDifferences = probeBefore && probeAfter
        ? compareProbes(probeBefore, probeAfter)
        : ['sondes-illisibles'];
    });
    await captureFinallyFailure(finalization, async () => { data.window = await countWindow(before, after); });
    data.failure = finalization.failure;
    const configValues = probeBefore?.configValues ?? probeAfter?.configValues ?? {};
    let secrets;
    try {
      secrets = ac4Values(credentials.values, configValues);
    } catch (error) {
      finalization.failure ??= error instanceof Error ? error : new Error(String(error));
      // Sans valeurs à contrôler, un rapport serait trompeur : échec explicite, fail-closed.
      console.error(sanitizeReason(finalization.failure));
      process.exitCode = 1;
      await captureFinallyFailure(finalization, () => context?.close());
      await captureFinallyFailure(finalization, () => browser?.close());
      return;
    }
    data.failure = finalization.failure;
    try {
      const result = await captureFinallyFailure(finalization, () => writeReport(reportDir, data, secrets));
      if (!result) {
        console.error(sanitizeReason(finalization.failure));
        process.exitCode = 1;
      } else if (result.verdict !== 'PASS') {
        process.exitCode = 1;
      }
    } finally {
      await captureFinallyFailure(finalization, () => context?.close());
      await captureFinallyFailure(finalization, () => browser?.close());
    }
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch((error) => {
    console.error(sanitizeReason(error));
    process.exitCode = 1;
  });
}
