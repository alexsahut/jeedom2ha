// ARTEFACT — Story 25.9 (AC2, AC4, AC5, AC7) : JS en ligne de plugin_info/configuration.php. La valeur de `excludedPlugins` écrite par la
// liste à cocher (D2) : ordre conservé, ajout en fin, retrait de toutes les occurrences, verbatim si rien ne change ; « Appliquer et
// rescanner » n'envoie plus excludedObjects ; budgets et messages inchangés. Vrai code sur vm, puis en VRAI Chromium sur la page rendue
// (faux cœur Jeedom). Plugins fictifs (CC-48).
'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const vm = require('node:vm');
const { execFileSync } = require('node:child_process');
const test = require('node:test');
const assert = require('node:assert/strict');

const root = path.join(__dirname, '..', '..');
const config = fs.readFileSync(path.join(root, 'plugin_info/configuration.php'), 'utf8');

// Garde levée (front v3, Lot 3) : la liste à cocher des plugins, le réglage « En cas de doute » et « Enregistrer et relire
// Jeedom » quittent la configuration (une seule source : le panneau « Choisir ce qui est publié » de la page du plugin, qui écrit
// les MÊMES clés par la MÊME route, `saveFilteringConfig`). Les tests de la valeur D2 écrite par les cases (ordre, ajout en fin,
// verbatim) sont remplacés par la garde inverse : la configuration n'écrit plus ces clés, ni par sa propre requête, ni par
// « Sauvegarder » du cœur (aucun champ `configKey` de ces clés). La valeur D2 reste couverte côté panneau
// (test_front_v2_exclusions : serializePluginList, inverseWrites).
test('front v3 (Lot 3) — la configuration ne règle plus ce qui est publié : une seule source, le panneau', () => {
  assert.doesNotMatch(config, /data-l1key="?(excludedPlugins|confidencePolicy|excludedObjects)/);
  assert.doesNotMatch(config, /saveFilteringConfig|scanTopology|j2haComputeExcludedPlugins|bt_applyAndRescan/);
  assert.match(config, /href="index\.php\?v=d&amp;m=jeedom2ha&amp;p=jeedom2ha#j2ha-choisir"[^>]*>.*\{\{Choisir ce qui est publié\}\} <i class="fas fa-external-link-alt"><\/i><\/a>/);
  const panel = fs.readFileSync(path.join(root, 'desktop/js/jeedom2ha_exclusions.js'), 'utf8');
  assert.match(panel, /action: 'saveFilteringConfig',\s*excludedPlugins: serializePluginList\(model\.base\.pluginsCsv, c\.plugins\),\s*confidencePolicy: cleanPolicy\(c\.policy \|\| confidencePolicy\),/);
  const home = fs.readFileSync(path.join(root, 'desktop/js/jeedom2ha.js'), 'utf8');
  assert.match(home, /window\.location\.hash === '#j2ha-choisir'/);
});

test('25.9 / AC4 — le JS reste EN LIGNE dans configuration.php (jamais dans desktop/js)', () => {
  assert.match(config, /NE PAS déplacer dans desktop\/js\/jeedom2ha\.js/);
  assert.doesNotMatch(fs.readFileSync(path.join(root, 'desktop/js/jeedom2ha.js'), 'utf8'), /j2haComputeExcludedPlugins|j2haExcludedPluginsValue/);
});

// --- Vrai Chromium sur la page rendue (faux cœur Jeedom) ---

const JQUERY = [process.env.JEEDOM2HA_JQUERY, '/usr/share/javascript/jquery/jquery.min.js', '/usr/share/javascript/jquery/jquery.js']
  .filter(Boolean).find((file) => fs.existsSync(file));
let phpAvailable = true;
try { execFileSync('php', ['-v'], { stdio: 'ignore' }); } catch { phpAvailable = false; }

function renderConfiguration(fixture) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'j2ha-cfg-'));
  const plugin = path.join(tmp, 'plugins', 'jeedom2ha');
  for (const dir of ['plugin_info', 'core/php', 'desktop/php']) fs.mkdirSync(path.join(plugin, dir), { recursive: true });
  fs.mkdirSync(path.join(tmp, 'core', 'php'), { recursive: true });
  fs.copyFileSync(path.join(root, 'plugin_info/configuration.php'), path.join(plugin, 'plugin_info/configuration.php'));
  for (const file of fs.readdirSync(path.join(root, 'core/php')).filter((f) => f.endsWith('.php'))) fs.copyFileSync(path.join(root, 'core/php', file), path.join(plugin, 'core/php', file));
  fs.copyFileSync(path.join(root, 'desktop/php/jeedom2ha_overview_helpers.php'), path.join(plugin, 'desktop/php/jeedom2ha_overview_helpers.php'));
  fs.writeFileSync(path.join(tmp, 'fixture.json'), JSON.stringify(fixture));
  fs.writeFileSync(path.join(tmp, 'core', 'php', 'core.inc.php'), `<?php
$GLOBALS['j2ha_fixture'] = json_decode(file_get_contents(${JSON.stringify(path.join(tmp, 'fixture.json'))}), true);
class J2haFakeEq { private $t; public function __construct($t) { $this->t = $t; } public function getEqType_name() { return $this->t; } }
class eqLogic { public static function all() { return array_map(function ($t) { return new J2haFakeEq($t); }, $GLOBALS['j2ha_fixture']['eq_types']); } }
class J2haFakePlugin { private $id; public function __construct($id) { $this->id = $id; } public function isActive() { $a = isset($GLOBALS['j2ha_fixture']['active_plugins']) ? $GLOBALS['j2ha_fixture']['active_plugins'] : array(); return in_array($this->id, $a, true) ? 1 : 0; } public function getName() { $n = $GLOBALS['j2ha_fixture']['plugin_names']; if (!isset($n[$this->id])) { throw new Exception('introuvable'); } return $n[$this->id]; } }
class plugin { public static function byId($id) { return new J2haFakePlugin($id); } }
class config { public static function byKey($key, $plugin = 'core', $default = '') { $c = $GLOBALS['j2ha_fixture']['config']; return array_key_exists($key, $c) ? $c[$key] : $default; } }
function isConnect($right = '') { return true; }
function include_file() {}
`);
  try {
    return execFileSync('php', [path.join(plugin, 'plugin_info/configuration.php')], { encoding: 'utf8' });
  } finally {
    fs.rmSync(tmp, { recursive: true, force: true });
  }
}

const FIXTURE = {
  eq_types: ['plugin_alpha', 'plugin_beta', 'plugin_gamma', 'jeedom2ha'],
  plugin_names: { plugin_alpha: 'Alpha', plugin_beta: 'Beta', plugin_gamma: 'Gamma' },
  config: { excludedPlugins: 'plugin_beta,plugin_gone', excludedObjects: '5,12' },
};

async function withConfigurationPage(t, fixture, fn, options = {}) {
  if (!phpAvailable || !JQUERY) { t.skip('PHP ou jQuery indisponible'); return; }
  let playwright;
  try {
    const { pathToFileURL } = require('node:url');
    const { loadPlaywright } = await import(pathToFileURL(path.join(root, 'tests/e2e/gate/lib/playwright.mjs')).href);
    playwright = loadPlaywright();
  } catch { t.skip('Playwright indisponible'); return; }
  // jQuery est chargé AVANT le HTML de la page : le script en ligne de configuration.php s'exécute à l'analyse.
  const page0 = '<!doctype html><html><head><meta charset="utf-8"><script src="/assets/jquery.js"></script></head><body><div id="div_plugin_configuration">'
    + renderConfiguration(fixture).replace(/\{\{([^}]*)\}\}/g, '$1') + '</div></body></html>';
  const browser = await playwright.chromium.launch({ headless: true });
  try {
    const context = await browser.newContext();
    const page = await context.newPage();
    const requests = [];
    const errors = [];
    const dialogs = [];
    // Pas de bootbox dans le banc : la confirmation passe par window.confirm. Acceptée par défaut, refusable par option.
    page.on('dialog', async (dialog) => {
      dialogs.push(dialog.message());
      if (options.dismissDialogs) await dialog.dismiss(); else await dialog.accept();
    });
    if (options.initScript) await page.addInitScript(options.initScript);
    await page.route('http://cfg.test/**', async (route) => {
      const url = new URL(route.request().url());
      if (url.pathname === '/') { await route.fulfill({ contentType: 'text/html', body: page0 }); return; }
      if (url.pathname === '/assets/jquery.js') { await route.fulfill({ contentType: 'application/javascript', body: fs.readFileSync(JQUERY, 'utf8') }); return; }
      if (url.pathname.endsWith('/jeedom2ha.ajax.php')) {
        const params = new URLSearchParams(route.request().postData() || '');
        requests.push(Object.fromEntries(params.entries()));
        const action = params.get('action');
        if (action === 'testMqttConnection' && options.mqttDelayMs) await new Promise((resolve) => setTimeout(resolve, options.mqttDelayMs));
        let body = { state: 'error', result: 'inattendu' };
        if (action === 'getMqttConfig') body = { state: 'ok', result: { source: 'none', has_password: false } };
        else if (action === 'saveFilteringConfig') body = { state: 'ok', result: { saved: true } };
        else if (action === 'scanTopology') body = { state: 'ok', result: { status: 'ok', operation_result: 'succes', payload: { mapping_summary: { light_published: 2 } } } };
        else if (action === 'testMqttConnection' && options.mqttTestFromDaemon) body = (await page.evaluate(() => window.__core.up())) ? { state: 'ok', result: { status: 'ok', error_code: null, message: 'Connexion réussie' } } : { state: 'error', code: 503, result: 'Le démon est arrêté' };
        else if (action === 'testMqttConnection') body = options.mqttTest || { state: 'ok', result: { status: 'ok', error_code: null, message: 'Connexion réussie' } };
        else if (action === 'forceMqttManagerImport') body = { state: 'ok', result: { status: 'ok', host: 'broker.test', port: 1883, user: 'jeedom', tls: false, has_password: true } };
        await route.fulfill({ contentType: 'application/json', body: JSON.stringify(body) });
        return;
      }
      await route.fulfill({ status: 404, body: '' });
    });
    page.on('pageerror', (e) => errors.push(e.message));
    await page.goto('http://cfg.test/');
    await fn(page, { requests, errors, dialogs });
  } finally {
    await browser.close();
  }
}

// Garde levée (front v3, Lot 3) : la liste à cocher, le renvoi des pièces et leur nombre quittent la page (voir plus haut).
test('front v3 (Lot 3) réel — aucune case de plugin ; lien « Choisir ce qui est publié ↗ » ; « Sauvegarder » du cœur ne lit plus ces clés', async (t) => {
  await withConfigurationPage(t, FIXTURE, async (page, ctx) => {
    assert.equal(await page.locator('#div_excludedPluginsList, input.j2ha-excluded-plugin, #bt_applyAndRescan').count(), 0);
    assert.equal(await page.locator('.configKey[data-l1key=excludedPlugins], .configKey[data-l1key=confidencePolicy], .configKey[data-l1key=excludedObjects]').count(), 0);
    const link = page.locator('#lnk_j2haChoosePublished');
    assert.equal((await link.innerText()).trim(), 'Choisir ce qui est publié');
    assert.equal(await link.getAttribute('href'), 'index.php?v=d&m=jeedom2ha&p=jeedom2ha#j2ha-choisir');
    // Garde levée (front v3, Lot 6) : le texte de ⓘ est dans `data-j2ha-tip` (bulle au clic), plus dans `title` ; même assertion.
    assert.match(await page.locator('#p_j2haChoosePublished .j2ha-info').getAttribute('data-j2ha-tip'), /En cas de doute/);
    const keys = await page.evaluate(() => [...document.querySelectorAll('#div_plugin_configuration .configKey')].map((el) => el.getAttribute('data-l1key')));
    // story/system-health : une seule clé hors broker, la case « Publier la santé de Jeedom » (décochée par défaut).
    // FR49 (story 12.4) : et la case « Retirer le code » de l'alarme (le champ du code n'est configKey que s'il est saisi).
    assert.ok(keys.every((k) => /^mqtt/.test(k) || k === 'publishSystemHealth' || k === 'alarmDisarmCodeClear'), keys.join(','));
    assert.deepEqual(ctx.requests.map((r) => r.action), ['getMqttConfig']);
    assert.deepEqual(ctx.errors, []);
  });
});

test('front v3 (Lot 3) réel — avertissement cron5 d\'une ligne, seulement si cron5 est décoché', async (t) => {
  await withConfigurationPage(t, FIXTURE, async (page) => {
    assert.equal(await page.locator('#p_cron5Note').isVisible(), false, 'cron5 actif (défaut) : rien');
  });
  const off = Object.assign({}, FIXTURE, { config: Object.assign({}, FIXTURE.config, { 'functionality::cron5::enable': 0 }) });
  await withConfigurationPage(t, off, async (page) => {
    const note = page.locator('#p_cron5Note');
    assert.equal(await note.isVisible(), true);
    assert.equal((await note.innerText()).trim(), 'cron5 désactivé : mises à jour manuelles');
    // Garde levée (front v3, Lot 6) : le texte de ⓘ est dans `data-j2ha-tip` (bulle au clic), plus dans `title` ; même assertion.
    assert.match(await note.locator('.j2ha-info').getAttribute('data-j2ha-tip'), /Toutes les 5 minutes/);
    // La case du cœur (bloc « Fonctionnalités ») recochée sur la même page : l'avertissement disparaît.
    await page.evaluate(() => {
      $('body').append('<input type="checkbox" class="configKey" data-l1key="functionality::cron5::enable">');
      $('[data-l1key="functionality::cron5::enable"]').prop('checked', true).trigger('change');
    });
    assert.equal(await note.isVisible(), false);
  });
});

// --- Front v2 / Lot 4 (E8) : connexion guidée, messages par code, confirmations, glossaire ---

function loadMessages() {
  const begin = config.indexOf('/* j2ha-mqtt-test-messages:begin */');
  const end = config.indexOf('/* j2ha-mqtt-test-messages:end */');
  assert.ok(begin > 0 && end > begin, 'bloc balisé des messages présent');
  const sandbox = {};
  vm.runInNewContext(config.slice(begin, end), sandbox);
  const strip = (v) => (typeof v === 'string' ? v.replace(/\{\{([^}]*)\}\}/g, '$1').replace(/\\'/g, "'") : v);
  return {
    describe: (data) => { const o = sandbox.j2haDescribeMqttTest(data); return { kind: o.kind, code: o.code, message: strip(o.message), remedy: strip(o.remedy) }; },
    check: (h, p) => sandbox.j2haCheckMqttForm(h, p),
    normalize: (c) => sandbox.j2haNormalizeMqttConfiguration(c),
  };
}

test('Lot 4 / E8 — un message et un remède par error_code du test de connexion', () => {
  const m = loadMessages();
  const table = {
    host_unreachable: ['Ce nom ou cette adresse ne répond pas.', "Vérifiez l'adresse du broker."],
    port_refused: ['Le broker refuse la connexion sur ce port.', '1883 en général, 8883 avec TLS.'],
    auth_failed: ['Identifiant ou mot de passe refusé.', "Vérifiez l'utilisateur MQTT créé pour Jeedom."],
    tls_error: ['La connexion chiffrée a échoué.', 'Décochez « Vérifier le certificat » pour un certificat auto-signé.'],
    timeout: ["Le broker n'a pas répondu à temps.", 'Vérifiez le réseau et le pare-feu.'],
    missing_host: ['Adresse manquante', ''],
    invalid_port: ['Port invalide', ''],
  };
  for (const [code, [message, remedy]] of Object.entries(table)) {
    const out = m.describe({ state: 'ok', result: { status: 'error', error_code: code, message: 'texte brut du démon' } });
    assert.deepEqual(out, { kind: 'failed', code, message, remedy }, code);
  }
  assert.deepEqual(m.describe({ state: 'ok', result: { status: 'ok', error_code: null } }), { kind: 'ok', code: null, message: 'Connexion réussie.', remedy: '' });
  const unknown = m.describe({ state: 'ok', result: { status: 'error', error_code: 'unknown_error', message: 'Broker refusé (code 3)' } });
  assert.equal(unknown.message, 'La connexion au broker a échoué.');
  assert.equal(unknown.remedy, 'Broker refusé (code 3)');
  assert.equal(m.describe({ state: 'ok', result: { status: 'error', error_code: 'toString' } }).message, 'La connexion au broker a échoué.', 'pas de clé héritée');
  assert.equal(m.describe({ state: 'error', result: 'Le démon ne répond pas' }).kind, 'no_daemon');
  assert.equal(m.describe(null).kind, 'no_daemon');
  assert.match(m.describe({ state: 'error', result: 'x', code: 0 }).message, /^Le démon ne répond pas/);
  assert.match(m.describe({ state: 'error', result: 'x', code: 503 }).message, /^Le démon est arrêté/);
  assert.match(config, /saisissez 127\.0\.0\.1/);
});

// Garde levée (front v3, Lot 3) : le libellé de fin de relecture part avec « Enregistrer et relire Jeedom ».
test('Lot 4 / E8 — contrôle local du formulaire (mêmes règles que le démon)', () => {
  const m = loadMessages();
  assert.equal(m.check('', '1883'), 'missing_host');
  assert.equal(m.check('   ', ''), 'missing_host');
  assert.equal(m.check('broker.test', ''), null);
  assert.equal(m.check('broker.test', '8883'), null);
  for (const bad of ['0', '65536', 'abc', '-1', '18.83']) assert.equal(m.check('broker.test', bad), 'invalid_port', bad);
});

test('Lot 4 / E8 — le mot de passe n\'est jamais affiché, journalisé ni recopié', () => {
  const script = config.slice(config.indexOf('<script>'));
  assert.doesNotMatch(script, /console\.(log|info|warn|error|debug)/);
  // La valeur saisie n'est lue qu'à deux endroits : la requête de test et le test « champ non vide ».
  const reads = [...script.matchAll(/\$\('#in_mqttPassword'\)\.val\(\)/g)].length;
  const sent = (script.match(/password:\s+\$\('#in_mqttPassword'\)\.val\(\),/g) || []).length;
  const emptiness = (script.match(/\$\('#in_mqttPassword'\)\.val\(\) !== ''/g) || []).length;
  assert.equal(sent, 1);
  assert.equal(reads, sent + emptiness);
  assert.doesNotMatch(script, /\.(text|html|append)\([^)]*(password|in_mqttPassword)/i);
});

test('Lot 4 / glossaire — plus de « rescanner » ni de « Rescan » dans les textes de la page ; identifiants DOM conservés', () => {
  const texts = [...config.matchAll(/\{\{([^}]*)\}\}/g)].map((m) => m[1]).join('\n');
  assert.doesNotMatch(texts, /rescan|synchro/i);
  // Garde levée (front v3, Lot 3) : « Enregistrer et relire Jeedom » et « En cas de doute » quittent la page (panneau « Choisir… »).
  assert.match(texts, /Tester, enregistrer et redémarrer le démon/);
});

test('Lot 4 / E8 — chaîne du cœur : jeedom.config.save puis jeedom.plugin.deamonStart({forceRestart: 1}) ; aucune action ajax ajoutée', () => {
  assert.match(config, /jeedom\.config\.save\(\{\s*configuration: snapshot\.configuration,\s*plugin: J2HA_PLUGIN_ID,/);
  assert.match(config, /configuration = j2haNormalizeMqttConfiguration\(container\.getJeeValues\('\.configKey'\)\[0\]\);/);
  assert.match(config, /jeedom\.plugin\.deamonStart\(\{\s*id: J2HA_PLUGIN_ID,\s*forceRestart: 1,/);
  const actions = [...new Set([...config.matchAll(/action:\s*'([A-Za-z]+)'/g)].map((m) => m[1]))].sort();
  // Garde levée (front v3, Lot 3) : saveFilteringConfig et scanTopology quittent la page (panneau « Choisir… » de la page du plugin).
  assert.deepEqual(actions, ['forceMqttManagerImport', 'getMqttConfig', 'testMqttConnection']);
});

// Faux cœur JS : getJeeValues (domUtils 4.4+), jeedom.config.save, jeedom.plugin.deamonStart, bloc Démon. Les appels sont consignés.
const FAKE_CORE_JS = (mode) => `
  window.__core = { saves: [], starts: [], refreshes: 0 };
  let lastLaunch = '2026-01-15 08:00:00'; // démon en marche, lancé depuis longtemps ; pas d'écart d'heure fourni par ce banc
  Element.prototype.getJeeValues = function (selector) {
    const values = {};
    this.querySelectorAll(selector).forEach((el) => { values[el.getAttribute('data-l1key')] = el.type === 'checkbox' ? (el.checked ? '1' : '0') : el.value; });
    return [values];
  };
  window.jeeFrontEnd = { modifyWithoutSave: true, md_pluginDaemon: { refreshDeamonInfo() { window.__core.refreshes += 1; } } };
  window.jeedom = {
    config: { save(p) { window.__core.saves.push({ plugin: p.plugin, configuration: p.configuration }); setTimeout(() => (${JSON.stringify(mode)} === 'save_error' ? p.error({ message: 'Erreur fictive du cœur' }) : p.success()), 10); } },
    plugin: { deamonStart(p) { window.__core.starts.push({ id: p.id, forceRestart: p.forceRestart }); setTimeout(() => (${JSON.stringify(mode)} === 'start_error' ? p.error({ message: 'Démarrage refusé' }) : (lastLaunch = '2026-01-15 10:00:00', p.success())), 10); },
      getDeamonInfo(p) { setTimeout(() => p.success({ launchable_message: '', launchable: 'ok', state: 'ok', log: 'jeedom2ha', auto: 1, last_launch: lastLaunch }), 10); } },
  };
`;
const MQTT_FIXTURE = Object.assign({}, FIXTURE, { config: Object.assign({}, FIXTURE.config, { mqttHost: '' }) });
const steps = (page) => page.locator('#ul_mqttGuidedSteps li').evaluateAll((items) => items.map((li) => `${li.dataset.step}:${li.dataset.state}`));
const fill = async (page) => {
  await page.locator('.configKey[data-l1key=mqttHost]').fill('broker.test');
  await page.locator('.configKey[data-l1key=mqttUser]').fill('jeedom');
  await page.locator('#in_mqttPassword').fill('secret-fictif-42');
};

test('Lot 4 réel — mauvais mot de passe : message « Identifiant ou mot de passe refusé. », rien enregistré, démon non redémarré', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=test]').dataset.state === 'failed');
    assert.equal(await page.locator('#span_mqttTestResult').innerText(), 'Identifiant ou mot de passe refusé.');
    assert.match(await page.locator('#span_mqttTestRemedy').innerText(), /Vérifiez l'utilisateur MQTT créé pour Jeedom\./);
    assert.deepEqual(await steps(page), ['test:failed', 'save:pending', 'restart:pending']);
    const core = await page.evaluate(() => window.__core);
    assert.deepEqual(core.saves, [], 'rien n\'est enregistré');
    assert.deepEqual(core.starts, [], 'le démon n\'est pas redémarré');
    assert.ok(!(await page.locator('body').innerText()).includes('secret-fictif-42'), 'mot de passe jamais affiché');
    assert.equal(await page.locator('#bt_mqttTestSaveRestart').isDisabled(), false);
    assert.deepEqual(ctx.errors, []);
  }, { initScript: FAKE_CORE_JS('ok'), mqttTest: { state: 'ok', result: { status: 'error', error_code: 'auth_failed', message: 'Authentification refusée' } } });
});

test('Lot 4 réel — bons réglages : les trois coches s\'allument, enregistrement par le cœur puis redémarrage forcé', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=restart]').dataset.state === 'done');
    assert.deepEqual(await steps(page), ['test:done', 'save:done', 'restart:done']);
    const core = await page.evaluate(() => window.__core);
    assert.equal(core.saves.length, 1);
    assert.equal(core.saves[0].plugin, 'jeedom2ha');
    assert.equal(core.saves[0].configuration.mqttHost, 'broker.test');
    assert.equal(core.saves[0].configuration.mqttPassword, 'secret-fictif-42', 'le mot de passe saisi part avec la sauvegarde du cœur');
    assert.deepEqual(core.starts, [{ id: 'jeedom2ha', forceRestart: 1 }]);
    assert.ok(core.refreshes >= 1, 'bloc Démon rafraîchi');
    assert.equal(await page.evaluate(() => window.jeeFrontEnd.modifyWithoutSave), false);
    assert.equal(await page.locator('#in_mqttPassword').inputValue(), '', 'le mot de passe quitte le formulaire une fois enregistré');
    assert.match(await page.locator('#div_mqttTestResult').innerText(), /MQTT Connecté/);
    const test = ctx.requests.find((r) => r.action === 'testMqttConnection');
    assert.equal(test.host, 'broker.test');
    assert.deepEqual(ctx.requests.map((r) => r.action).filter((a) => a !== 'getMqttConfig'), ['testMqttConnection'], 'aucune autre action du plugin');
    assert.ok(!(await page.locator('body').innerText()).includes('secret-fictif-42'));
    assert.deepEqual(ctx.errors, []);
  }, { initScript: FAKE_CORE_JS('ok') });
});

test('Lot 4 réel — repli : API du cœur absente ou redémarrage en échec → « Redémarrez le démon ci-dessus » et bouton vers le bloc Démon', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=save]').dataset.state === 'failed');
    assert.match(await page.locator('#div_mqttGuidedFallback').innerText(), /redémarrez le démon ci-dessus/);
    await page.locator('#bt_mqttGoToDaemon').click();
    assert.deepEqual(ctx.errors, []);
  });
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=restart]').dataset.state === 'failed');
    assert.deepEqual(await steps(page), ['test:done', 'save:done', 'restart:failed']);
    assert.match(await page.locator('#div_mqttGuidedFallback').innerText(), /Réglages enregistrés\. Redémarrez le démon ci-dessus\./);
    assert.equal(await page.locator('#bt_mqttGoToDaemon').isVisible(), true);
    assert.deepEqual(ctx.errors, []);
  }, { initScript: FAKE_CORE_JS('start_error') });
});

test('Lot 4 réel — démon injoignable : le test le dit, « Enregistrer et redémarrer sans tester » demande confirmation', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.locator('#lnk_mqttSaveRestartWithoutTest').waitFor({ state: 'visible' });
    assert.match(await page.locator('#span_mqttTestResult').innerText(), /Le démon ne répond pas/);
    assert.deepEqual((await page.evaluate(() => window.__core)).saves, []);
    await page.locator('#lnk_mqttSaveRestartWithoutTest').click();
    await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=restart]').dataset.state === 'done');
    assert.deepEqual(await steps(page), ['test:skipped', 'save:done', 'restart:done']);
    assert.equal(ctx.dialogs.length, 1);
    assert.deepEqual(ctx.errors, []);
  }, { initScript: FAKE_CORE_JS('ok'), mqttTest: { state: 'error', result: 'Le démon ne répond pas' } });
});

test('Lot 4 réel — hôte vide : « Adresse manquante » sans appel au démon', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await page.locator('#bt_testMqttConnection').click();
    assert.equal(await page.locator('#span_mqttTestResult').innerText(), 'Adresse manquante');
    assert.equal(ctx.requests.filter((r) => r.action === 'testMqttConnection').length, 0);
  }, { initScript: FAKE_CORE_JS('ok') });
});

// Garde levée (front v3, Lot 3) : « Enregistrer et relire Jeedom » n'existe plus sur cette page.
test('Lot 4 réel — « Récupérer depuis MQTT Manager » : absent sans le plugin ; avec lui, confirmation avant d\'écraser', async (t) => {
  await withConfigurationPage(t, FIXTURE, async (page) => {
    assert.equal(await page.locator('#bt_importMqttManager').count(), 0);
  });
  const withManager = Object.assign({}, FIXTURE, { active_plugins: ['mqtt2'] });
  await withConfigurationPage(t, withManager, async (page, ctx) => {
    await page.locator('#bt_importMqttManager').click();
    assert.match(ctx.dialogs[0], /Remplacer l'adresse, le port, l'utilisateur, le mot de passe et le réglage TLS par ceux de MQTT Manager/);
    assert.equal(ctx.requests.filter((r) => r.action === 'forceMqttManagerImport').length, 0, 'annuler n\'écrase rien');
  }, { dismissDialogs: true });
  await withConfigurationPage(t, withManager, async (page, ctx) => {
    await page.locator('#bt_importMqttManager').click();
    await page.waitForFunction(() => document.querySelector('#div_mqtt_autodetect_status').classList.contains('alert-success'));
    assert.equal(ctx.requests.filter((r) => r.action === 'forceMqttManagerImport').length, 1);
    assert.equal(await page.locator('.configKey[data-l1key=mqttHost]').inputValue(), 'broker.test');
  });
});

// Garde levée (front v3, Lot 3) : zéro phrase permanente. L'intro du broker passe en info-bulle ⓘ du titre ; « Une seule
// installation par broker » devient un avertissement d'une ligne (sa conséquence en ⓘ) ; la phrase HomeKit des pièces exclues
// part avec le bloc « Ce qui est publié » (le panneau dit « Reste publié : exposé à HomeKit » équipement par équipement).
test('Lot 4 réel — en-tête, retour à la page du plugin, avertissement d\'une ligne, aucune phrase permanente', async (t) => {
  for (const fixture of [FIXTURE, Object.assign({}, FIXTURE, { active_plugins: ['homebridge', 'mqtt2'] })]) {
    await withConfigurationPage(t, fixture, async (page) => {
      const text = (await page.locator('#div_plugin_configuration').innerText()).replace(/\s+/g, ' ');
      assert.doesNotMatch(text, /Indiquez le broker que Home Assistant utilise déjà/);
      // Garde levée (front v3, Lot 6) : le texte de ⓘ est dans `data-j2ha-tip` (bulle au clic), plus dans `title` ; même assertion.
      assert.match(await page.locator('#i_mqttBrokerIntro').getAttribute('data-j2ha-tip'), /Indiquez le broker que Home Assistant utilise déjà/);
      assert.equal((await page.locator('#p_mqttOneInstance').innerText()).trim(), 'Une seule installation jeedom2ha par broker MQTT.');
      // Garde levée (front v3, Lot 6) : le texte de ⓘ est dans `data-j2ha-tip` (bulle au clic), plus dans `title` ; même assertion.
      assert.match(await page.locator('#p_mqttOneInstance .j2ha-info').getAttribute('data-j2ha-tip'), /retirerait les boutons de scénario/);
      assert.match(text, /Tester, enregistrer et redémarrer le démon/);
      assert.match(text, /Tester seulement/);
      assert.equal(await page.locator('#p_j2haBackTop a, #p_j2haBackBottom a').count(), 2);
      assert.equal(await page.locator('#p_homekitRoomNote, #p_mqttSaveHint, #p_mqttBrokerIntro, .help-block:not(#span_mqttPasswordStatus)').count(), 0, 'aucune phrase d\'aide');
      assert.equal(await page.locator('.btn-primary').count(), 1, 'un bouton principal (bloc du broker)');
      assert.doesNotMatch(text, /rescan/i);
    });
  }
});

test('Lot 4 / revue — port vide enregistré à 1883 (comme le test), instantané non modifié', () => {
  const m = loadMessages();
  for (const empty of ['', '   ', undefined, null]) {
    const input = { mqttHost: 'broker.test', mqttPort: empty, mqttUser: 'jeedom' };
    const out = m.normalize(input);
    assert.equal(out.mqttPort, '1883', JSON.stringify(empty));
    assert.equal(input.mqttPort, empty, 'copie : l\'entrée n\'est pas modifiée');
  }
  assert.equal(m.normalize({ mqttPort: '8883' }).mqttPort, '8883');
  assert.equal(m.normalize({}).mqttPort, '1883');
});

test('Lot 4 / revue réel — port laissé vide : testé ET enregistré à 1883', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await fill(page);
    assert.equal(await page.locator('.configKey[data-l1key=mqttPort]').inputValue(), '');
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=restart]').dataset.state === 'done');
    const core = await page.evaluate(() => window.__core);
    assert.equal(core.saves[0].configuration.mqttPort, '1883');
    assert.equal(ctx.requests.find((r) => r.action === 'testMqttConnection').port, '1883');
  }, { initScript: FAKE_CORE_JS('ok') });
});

test('Lot 4 / revue réel — réglages figés au clic : le broker testé est celui enregistré ; champs verrouillés pendant la chaîne puis rendus', async (t) => {
  const locked = (page) => page.evaluate(() => ({
    host: document.querySelector('.configKey[data-l1key=mqttHost]').disabled,
    port: document.querySelector('.configKey[data-l1key=mqttPort]').disabled,
    password: document.querySelector('#in_mqttPassword').disabled,
    tls: document.querySelector('.configKey[data-l1key=mqttTls]').disabled,
    main: document.querySelector('#bt_mqttTestSaveRestart').disabled,
    testOnly: document.querySelector('#bt_testMqttConnection').getAttribute('aria-disabled'),
    reset: document.querySelector('#lnk_resetMqttForm').getAttribute('aria-disabled'),
  }));
  for (const mqttTest of [undefined, { state: 'ok', result: { status: 'error', error_code: 'auth_failed', message: 'x' } }]) {
    await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
      await fill(page);
      await page.locator('#bt_mqttTestSaveRestart').click();
      assert.deepEqual(await locked(page), { host: true, port: true, password: true, tls: true, main: true, testOnly: 'true', reset: 'true' });
      // Modification pendant la chaîne (script ou extension) : sans effet sur ce qui est testé et enregistré.
      await page.evaluate(() => { $('.configKey[data-l1key=mqttHost]').val('broker-b.test'); $('.configKey[data-l1key=mqttUser]').val('autre'); });
      // « Tester seulement » et la réinitialisation sont inopérants pendant la chaîne.
      await page.evaluate(() => { $('#bt_testMqttConnection').trigger('click'); $('#lnk_resetMqttForm').trigger('click'); });
      await page.waitForFunction(() => {
        const s = [...document.querySelectorAll('#ul_mqttGuidedSteps li')].map((li) => li.dataset.state);
        return s[2] === 'done' || s[0] === 'failed';
      });
      const tests = ctx.requests.filter((r) => r.action === 'testMqttConnection');
      assert.equal(tests.length, 1, 'un seul test : « Tester seulement » ignoré');
      assert.equal(tests[0].host, 'broker.test');
      assert.equal(tests[0].user, 'jeedom');
      const core = await page.evaluate(() => window.__core);
      if (mqttTest) {
        assert.deepEqual(core.saves, [], 'test en échec : rien enregistré');
      } else {
        assert.equal(core.saves[0].configuration.mqttHost, 'broker.test', 'le broker enregistré est le broker testé');
        assert.equal(core.saves[0].configuration.mqttUser, 'jeedom');
      }
      assert.deepEqual(await locked(page), { host: false, port: false, password: false, tls: false, main: false, testOnly: 'false', reset: 'false' });
      assert.deepEqual(ctx.errors, []);
    }, { initScript: FAKE_CORE_JS('ok'), mqttDelayMs: 400, mqttTest });
  }
});

// story/system-health — la case « Publier la santé de Jeedom » : décochée par défaut, enregistrée par « Sauvegarder » du
// cœur (champ configKey `publishSystemHealth`), hors du bloc MQTT (jamais verrouillée par la chaîne de test du broker).
test('story/system-health — source : case configKey publishSystemHealth, info-bulle vers « Santé de Jeedom »', () => {
  assert.match(config, /<input type="checkbox" class="configKey" data-l1key="publishSystemHealth" id="cb_publishSystemHealth"\/>/);
  assert.match(config, /<label class="col-md-4 control-label" for="cb_publishSystemHealth">\{\{Publier la santé de Jeedom\}\}<\/label>/);
  assert.match(config, /data-j2ha-doc="santé-de-jeedom"/);
  assert.doesNotMatch(config, /data-l1key="publishSystemHealth"[^>]*checked/, 'jamais cochée d\'office');
  // Le verrou de la chaîne MQTT ne vise que les champs du broker.
  assert.match(config, /\$\('\.configKey\[data-l1key\^=mqtt\], #in_mqttPassword, #bt_importMqttManager, #bt_mqttTestSaveRestart'\)\.prop\('disabled', locked\);/);
});

test('story/system-health réel — case présente, décochée par défaut, dans la configuration du plugin', async (t) => {
  await withConfigurationPage(t, FIXTURE, async (page, ctx) => {
    const box = page.locator('#div_plugin_configuration .configKey[data-l1key=publishSystemHealth]');
    assert.equal(await box.count(), 1);
    assert.equal(await box.getAttribute('type'), 'checkbox');
    assert.equal(await box.isChecked(), false, 'désactivée par défaut');
    assert.equal(await box.isDisabled(), false);
    assert.equal((await page.locator('label[for=cb_publishSystemHealth]').innerText()).trim(), 'Publier la santé de Jeedom');
    assert.match(await page.locator('#i_systemHealth').getAttribute('data-j2ha-tip'), /jamais leur texte/);
    await box.check();
    assert.equal(await box.isChecked(), true);
    assert.deepEqual(ctx.requests.map((r) => r.action), ['getMqttConfig'], 'cocher n\'envoie rien : « Sauvegarder » du cœur enregistre');
    assert.deepEqual(ctx.errors, []);
  });
});

// --- Règle des 45 s du cœur entre deux lancements du démon (Jeedom 4.4, 4.5 et 4.6, plugin::deamon_start) ---
// Faux cœur fidèle : forceRestart arrête d'abord le démon ; un lancement à moins de 45 s du précédent est refusé, l'exception
// est seulement journalisée et l'ajax répond quand même succès. getDeamonInfo rend { state, launchable, last_launch, … },
// last_launch au format « AAAA-MM-JJ HH:MM:SS » de l'heure du serveur, ou « Inconnue ». Le temps de la page va 50 fois plus
// vite et l'horloge du navigateur avance de 3 h sur celle du serveur.
// `clock` : écart d'heure donné à la page par le cœur, serveur à UTC+1 (« exact »), absent (null) ou « faux » (une heure d'erreur).
const REAL_CORE_JS = ({ running, launchedAgo = null, launch = 'ok', clock = 'exact' }) => `
  ${FAKE_CORE_JS('ok')}
  (() => {
    const SPEED = 50;
    const realNow = performance.now.bind(performance);
    const realSetTimeout = window.setTimeout.bind(window);
    const realSetInterval = window.setInterval.bind(window);
    const base = Date.UTC(2026, 0, 15, 10, 0, 0);
    const elapsedMs = () => realNow() * SPEED;
    window.setTimeout = (fn, ms, ...args) => realSetTimeout(fn, (ms || 0) / SPEED, ...args);
    window.setInterval = (fn, ms, ...args) => realSetInterval(fn, (ms || 0) / SPEED, ...args);
    performance.now = elapsedMs;
    Date.now = () => base + 3 * 3600 * 1000 + elapsedMs();
    const serverNow = () => Math.floor((base + elapsedMs()) / 1000);
    const clock = ${JSON.stringify(clock)};
    if (clock) Object.assign(window.jeeFrontEnd, { clientServerDiffDatetime: -3 * 3600 * 1000 + (clock === 'faux' ? 3600 * 1000 : 0), serverTZoffsetMin: 60 });
    const format = (s) => new Date((s + 3600) * 1000).toISOString().slice(0, 19).replace('T', ' ');
    const core = window.__core;
    let running = ${JSON.stringify(running)};
    let lastLaunch = ${JSON.stringify(launchedAgo)} === null ? null : serverNow() - ${JSON.stringify(launchedAgo)};
    Object.assign(core, { refusals: 0, stopped: 0, launches: 0, infos: 0, up: () => running });
    window.jeedom.plugin.getDeamonInfo = (p) => {
      core.infos += 1;
      setTimeout(() => p.success({ launchable_message: '', launchable: 'ok', state: running ? 'ok' : 'nok', log: 'jeedom2ha', auto: 1,
        last_launch: lastLaunch === null ? 'Inconnue' : format(lastLaunch), plugin: { id: 'jeedom2ha' } }), 100);
    };
    window.jeedom.plugin.deamonStart = (p) => {
      core.starts.push({ id: p.id, forceRestart: p.forceRestart });
      if (p.forceRestart && running) { running = false; core.stopped += 1; }
      if (running) { setTimeout(() => p.success(), 100); return; }
      if (${JSON.stringify(launch)} === 'refused' || (lastLaunch !== null && serverNow() - lastLaunch < 45)) {
        core.refusals += 1;
        setTimeout(() => p.success(), 100);
        return;
      }
      lastLaunch = serverNow();
      core.launches += 1;
      setTimeout(() => { running = ${JSON.stringify(launch)} === 'ok'; p.success(); }, 2000);
    };
  })();
`;
const COUNTDOWN = /Jeedom impose 45 s entre deux démarrages du démon : redémarrage dans \d+ s/;
// Fin de la chaîne : le bouton est de nouveau utilisable. Rend l'état final, et si le compte à rebours a été affiché.
async function runGuided(page) {
  await fill(page);
  await page.evaluate(() => {
    window.__seen = [];
    new MutationObserver(() => window.__seen.push(document.querySelector('#div_plugin_configuration').innerText))
      .observe(document.querySelector('#div_plugin_configuration'), { subtree: true, childList: true, characterData: true });
  });
  await page.locator('#bt_mqttTestSaveRestart').click();
  await page.waitForFunction(() => !document.querySelector('#bt_mqttTestSaveRestart').disabled, null, { timeout: 12000 });
  return page.evaluate(() => ({ core: { saves: window.__core.saves, starts: window.__core.starts, launches: window.__core.launches, refusals: window.__core.refusals, stopped: window.__core.stopped }, up: window.__core.up(), seen: window.__seen.join('\n') }));
}
const with45s = (t, core, fn) => withConfigurationPage(t, MQTT_FIXTURE, fn, { initScript: REAL_CORE_JS(core), mqttTestFromDaemon: true });

test('45 s / A — démon lancé il y a 10 s : compte à rebours, puis « Démon redémarré » seulement quand le démon tourne', async (t) => {
  await with45s(t, { running: true, launchedAgo: 10 }, async (page, ctx) => {
    const end = await runGuided(page);
    assert.deepEqual({ steps: await steps(page), up: end.up }, { steps: ['test:done', 'save:done', 'restart:done'], up: true });
    assert.match(end.seen, COUNTDOWN);
    assert.equal(end.core.launches, 1);
    assert.ok(end.core.starts.length <= 2, 'une seule nouvelle tentative');
    assert.deepEqual(ctx.errors, []);
  });
});

test('45 s / A — le cœur refuse toujours le lancement : échec affiché, marche à suivre, deux tentatives au plus', async (t) => {
  await with45s(t, { running: true, launchedAgo: 600, launch: 'refused' }, async (page, ctx) => {
    const end = await runGuided(page);
    assert.deepEqual(await steps(page), ['test:done', 'save:done', 'restart:failed']);
    assert.equal(await page.locator('#div_mqttGuidedFallback').isVisible(), true);
    assert.ok(end.core.starts.length <= 2, `${end.core.starts.length} tentatives`);
    assert.deepEqual(ctx.errors, []);
  });
});

test('45 s / A — le démon est lancé mais ne répond jamais (state nok) : échec, jamais « Démon redémarré »', async (t) => {
  await with45s(t, { running: true, launchedAgo: 600, launch: 'dead' }, async (page, ctx) => {
    const end = await runGuided(page);
    assert.deepEqual(await steps(page), ['test:done', 'save:done', 'restart:failed']);
    assert.equal(await page.locator('#div_mqttGuidedFallback').isVisible(), true);
    assert.ok(end.core.starts.length <= 2);
    assert.deepEqual(ctx.errors, []);
  });
});

for (const [label, launchedAgo] of [['jamais lancé', null], ['arrêté, lancé il y a 5 s', 5]]) {
  test(`45 s / B — démon ${label} : la chaîne le démarre, teste, enregistre et redémarre sans intervention`, async (t) => {
    await with45s(t, { running: false, launchedAgo }, async (page, ctx) => {
      const end = await runGuided(page);
      assert.deepEqual({ steps: await steps(page), up: end.up }, { steps: ['test:done', 'save:done', 'restart:done'], up: true });
      assert.equal(end.core.saves.length, 1);
      assert.match(end.seen, COUNTDOWN);
      assert.equal(await page.locator('#div_mqttNoDaemon').isVisible(), false);
      assert.match(end.seen, /Aucun broker MQTT détecté/);
      assert.equal(await page.locator('#div_mqtt_autodetect_status').isVisible(), false, '« Aucun broker MQTT détecté » retiré après l\'enregistrement');
      assert.deepEqual(ctx.errors, []);
    });
  });
}

test('45 s / B — démon arrêté qui ne démarre pas : essai fait par la chaîne, puis repli manuel, rien enregistré', async (t) => {
  await with45s(t, { running: false, launchedAgo: null, launch: 'dead' }, async (page, ctx) => {
    const end = await runGuided(page);
    assert.ok(end.core.starts.length >= 1 && end.core.starts.length <= 2, `${end.core.starts.length} tentatives`);
    assert.deepEqual(await steps(page), ['test:failed', 'save:pending', 'restart:pending']);
    assert.deepEqual(end.core.saves, []);
    assert.equal(await page.locator('#div_mqttNoDaemon').isVisible(), true);
    assert.match(await page.locator('#span_mqttTestResult').innerText(), /^Le démon est arrêté/);
    assert.equal(await page.locator('#div_mqtt_autodetect_status').isVisible(), true, 'rien d\'enregistré : l\'avertissement reste');
    assert.deepEqual(ctx.errors, []);
  });
});

test('45 s — pendant l\'attente, réglages verrouillés et clics sans effet', async (t) => {
  await with45s(t, { running: true, launchedAgo: 10 }, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.waitForFunction(() => /redémarrage dans \d+ s/.test(document.querySelector('#div_plugin_configuration').innerText), null, { timeout: 3000 });
    const locked = await page.evaluate(() => {
      const button = document.querySelector('#bt_mqttTestSaveRestart');
      button.click();
      window.j2haRunGuidedConnection(false);
      return [button.disabled, document.querySelector('.configKey[data-l1key=mqttHost]').disabled, document.querySelector('#in_mqttPassword').disabled];
    });
    assert.deepEqual(locked, [true, true, true]);
    await page.waitForFunction(() => !document.querySelector('#bt_mqttTestSaveRestart').disabled, null, { timeout: 12000 });
    assert.equal(ctx.requests.filter((r) => r.action === 'testMqttConnection').length, 1);
    assert.equal(await page.evaluate(() => window.__core.saves.length), 1);
    assert.deepEqual(ctx.errors, []);
  });
});

test('45 s — écart d\'heure fourni par le cœur : attendre AVANT d\'arrêter un démon qui tourne, aucun refus', async (t) => {
  await with45s(t, { running: true, launchedAgo: 10 }, async (page, ctx) => {
    await fill(page);
    await page.locator('#bt_mqttTestSaveRestart').click();
    await page.locator('#div_mqttGuidedWait').waitFor({ state: 'visible', timeout: 3000 });
    const during = await page.evaluate(() => ({ up: window.__core.up(), starts: window.__core.starts.length, text: document.querySelector('#div_mqttGuidedWait').innerText }));
    assert.equal(during.up, true, 'le démon tourne pendant l\'attente');
    assert.equal(during.starts, 0);
    const left = Number(/redémarrage dans (\d+) s/.exec(during.text)[1]);
    assert.ok(left > 20 && left <= 36, `reste des 45 s, pas 46 s pleines : ${left}`);
    await page.waitForFunction(() => !document.querySelector('#bt_mqttTestSaveRestart').disabled, null, { timeout: 12000 });
    const core = await page.evaluate(() => ({ starts: window.__core.starts.length, refusals: window.__core.refusals, stopped: window.__core.stopped, up: window.__core.up() }));
    assert.deepEqual(core, { starts: 1, refusals: 0, stopped: 1, up: true });
    assert.deepEqual(await steps(page), ['test:done', 'save:done', 'restart:done']);
    assert.equal(await page.locator('#div_mqttGuidedWait').isVisible(), false);
    assert.deepEqual(ctx.errors, []);
  });
});

for (const [label, clock] of [['absent', null], ['incohérent', 'faux']]) {
  test(`45 s — écart d'heure ${label} : refus constaté, 46 s pleines, une seule nouvelle tentative, vrai succès`, async (t) => {
    await with45s(t, { running: true, launchedAgo: 10, clock }, async (page, ctx) => {
      const end = await runGuided(page);
      assert.deepEqual(await steps(page), ['test:done', 'save:done', 'restart:done']);
      assert.deepEqual({ starts: end.core.starts.length, refusals: end.core.refusals, launches: end.core.launches, up: end.up }, { starts: 2, refusals: 1, launches: 1, up: true });
      assert.match(end.seen, /redémarrage dans 46 s/);
      assert.deepEqual(ctx.errors, []);
    });
  });
}

test('45 s — calcul de l\'attente : marge d\'une seconde, bornes, valeurs absentes ou incohérentes', () => {
  const ctx = {};
  vm.runInNewContext(config.slice(config.indexOf('/* j2ha-daemon-wait:begin */'), config.indexOf('/* j2ha-daemon-wait:end */')) + '\nthis.wait = j2haDaemonWaitSeconds;', ctx);
  const server = { clientServerDiffDatetime: -10800000, serverTZoffsetMin: 60 };
  const at = (seconds) => Date.UTC(2026, 0, 15, 12, 0, 0) + seconds * 1000; // navigateur : 3 h d'avance ; lancement à 10:00:00 (UTC+1)
  const wait = (seconds, last = '2026-01-15 10:00:00', fe = server) => ctx.wait(last, fe, at(seconds));
  assert.deepEqual([-60, -6, -2, 0, 10, 44, 45, 46, 600].map((s) => wait(s)), [0, 0, 46, 46, 36, 2, 1, 0, 0]);
  assert.equal(wait(10, 'Inconnue'), 0);
  assert.equal(wait(10, null), 0);
  assert.equal(wait(10, '2026-01-15 10:00:00', null), 0);
  assert.equal(wait(10, '2026-01-15 10:00:00', { clientServerDiffDatetime: null, serverTZoffsetMin: null }), 0, 'valeurs initiales du cœur');
});

// --- « Vérifier le certificat » : cochée par défaut (core/config/jeedom2ha.config.ini, lu par le cœur) ---
// Comme la page de Jeedom (desktop/js/plugin.js) : jeedom.config.load puis setJeeValues ; une valeur enregistrée l'emporte.
const LOAD_CONFIG_JS = (stored) => {
  const file = path.join(root, 'core/config/jeedom2ha.config.ini');
  const ini = fs.existsSync(file) ? fs.readFileSync(file, 'utf8') : '';
  const defaults = Object.fromEntries([...ini.matchAll(/^(\w+)\s*=\s*"?([^"\n]*)"?\s*$/gm)].map((m) => [m[1], m[2]]));
  return `${FAKE_CORE_JS('ok')}
  document.addEventListener('DOMContentLoaded', () => {
    const values = ${JSON.stringify(Object.assign(defaults, stored))};
    document.querySelectorAll('.configKey').forEach((el) => {
      const value = values[el.getAttribute('data-l1key')] ?? '';
      if (el.type === 'checkbox') el.checked = value === '1'; else el.value = value;
    });
  });`;
};
for (const [label, stored, expected] of [['installation neuve', {}, '1'], ['0 déjà enregistré', { mqttTlsVerify: '0' }, '0'], ['1 déjà enregistré', { mqttTlsVerify: '1' }, '1']]) {
  test(`TLS réel — ${label} : « Vérifier le certificat » affichée, testée et enregistrée à ${expected}`, async (t) => {
    await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
      assert.equal(await page.locator('.configKey[data-l1key=mqttTlsVerify]').isChecked(), expected === '1');
      assert.equal(await page.locator('.configKey[data-l1key=mqttTls]').isChecked(), false);
      await fill(page);
      await page.locator('#bt_mqttTestSaveRestart').click();
      await page.waitForFunction(() => document.querySelector('#ul_mqttGuidedSteps li[data-step=restart]').dataset.state === 'done');
      assert.equal(ctx.requests.find((r) => r.action === 'testMqttConnection').tls_verify, expected);
      assert.equal((await page.evaluate(() => window.__core.saves[0])).configuration.mqttTlsVerify, expected);
      assert.deepEqual(ctx.errors, []);
    }, { initScript: LOAD_CONFIG_JS(stored) });
  });
}

test('TLS réel — « Réinitialiser le formulaire » remet « Vérifier le certificat » à sa valeur par défaut : cochée', async (t) => {
  await withConfigurationPage(t, MQTT_FIXTURE, async (page, ctx) => {
    await page.evaluate(() => $('#lnk_resetMqttForm').trigger('click'));
    assert.equal(await page.locator('.configKey[data-l1key=mqttTlsVerify]').isChecked(), true);
    assert.equal(await page.locator('.configKey[data-l1key=mqttTls]').isChecked(), false);
    assert.deepEqual(ctx.errors, []);
  }, { initScript: LOAD_CONFIG_JS({ mqttTlsVerify: '0', mqttTls: '1' }) });
});
