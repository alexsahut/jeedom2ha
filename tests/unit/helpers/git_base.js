'use strict';

/* Base de comparaison des gardes « diff vide » de la Story 25.4 : main, origin/main, puis le SHA de main à la création de la
 * branche (4ff80cd, PR #300 fusionnée). Rend null si aucune base n'est disponible (clone superficiel) : le garde est alors
 * sans effet, comme ceux de 25.3. */

const { execFileSync } = require('node:child_process');
const path = require('node:path');

const ROOT = path.join(__dirname, '..', '..', '..');
const BASES = ['main', 'origin/main', '4ff80cdbb04532ff01d7d6fbe6ee640333a21898'];

function git(args) {
  for (const base of BASES) {
    try {
      return execFileSync('git', args.map((a) => a.split('{base}').join(base)), { encoding: 'utf8', cwd: ROOT, stdio: ['ignore', 'pipe', 'ignore'] });
    } catch { /* base suivante */ }
  }
  return null;
}

/** `git diff <options> {base} -- <files>` : texte du diff, '' si vide, null si aucune base. */
function diffAgainstBase(options, files) {
  return git(['diff', ...options, '{base}', '--', ...files]);
}

/** Contenu d'un fichier à la base de comparaison (`git show <base>:<fichier>`), null si aucune base (story 24.2). */
function fileAtBase(file) {
  return git(['show', '{base}:' + file]);
}

/* Seule ligne retirée admise dans jeedom2ha_mapping_override.js : le JSDoc `@returns {{…}|null}` de 25.7, dont le `{{` était
 * apparié par le traducteur du cœur Jeedom avec le `}}` d'un libellé plus bas (« {{par le plugin X » sur la box, gate 25.6).
 * Commentaire seul : aucune règle d'état n'est touchée. Voir test_jeedom_traducteur_marqueurs. */
const ALLOWED_REMOVED = new Set(['-   * @returns {{kind: string, code: string}|null}']);

/* Données de la maison (décision d'Alexandre du 25/12/2026) : une ligne retirée est admise SEULEMENT si sa version neutralisée
 * figure, à l'identique, dans les lignes ajoutées du même fichier. Règle unique, commune à toutes les gardes. Les motifs sont
 * assemblés par morceaux : le dépôt public ne doit pas les porter en clair (voir tests/test_donnees_neutres.py). */
const NEUTRAL = [
  [['192.', '168.', '1.'], '192.0.2.'], [['Art', 'hur'], 'Nord'], [['Mar', 'gaux'], 'Sud'], [['Mel', 'anie'], 'Ouest'],
  [['M\u00e9l', 'anie'], 'Ouest'], [['M\\u00e9l', 'anie'], 'Ouest'], [['Parc', 'ieux'], 'Commune'],
  [['famille-', 'sahut', '.fr'], 'example.org'], [['/Users/', 'alexandre'], '/Users/dev'], [['asa', 'hut'], 'dev'],
].map(([parts, to]) => [parts.join(''), to]);
/* Seule autre réécriture admise (accord de ClaudeBox du 25/12/2026) : l'origine du gate passe dans l'environnement. Une ligne
 * exacte, dans ces deux fichiers seulement, remplacée par une ligne exacte. */
const ORIGIN_FILES = new Set(['tests/e2e/gate/run-gate.mjs', 'tests/e2e/gate/page-load-request-inventory.mjs']);
const ORIGIN_BEFORE = "const ORIGIN = 'https://domobox.example.org';"; // version neutralisée de la ligne retirée
const ORIGIN_AFTER = "const ORIGIN = process.env.JEEDOM2HA_GATE_ORIGIN || 'https://domobox.example.org';";
const neutralize = (text) => NEUTRAL.reduce((t, [from, to]) => t.split(from).join(to), text);

/** Diff sans les lignes retirées dont la version neutralisée est ajoutée dans le même fichier (une ligne ajoutée n'en admet qu'une). */
function withoutNeutralized(diff) {
  return diff.split(/^(?=diff --git )/m).map((part) => {
    const lines = part.split('\n');
    const file = (/^\+\+\+ b\/(.+)$/m.exec(part) || [])[1];
    const added = lines.filter((l) => l.startsWith('+') && !l.startsWith('+++')).map((l) => l.slice(1));
    return lines.filter((l) => {
      if (!l.startsWith('-') || l.startsWith('---')) return true;
      const neutral = neutralize(l.slice(1));
      const expected = ORIGIN_FILES.has(file) && neutral === ORIGIN_BEFORE ? ORIGIN_AFTER : neutral;
      const at = neutral === l.slice(1) ? -1 : added.indexOf(expected);
      if (at === -1) return true;
      added.splice(at, 1);
      return false;
    }).join('\n');
  }).join('');
}

const removedLines = (diff) => withoutNeutralized(diff).split('\n').filter((l) => l.startsWith('-') && !l.startsWith('---') && !ALLOWED_REMOVED.has(l));

module.exports = { diffAgainstBase, fileAtBase, removedLines, neutralize, withoutNeutralized, BASES, ALLOWED_REMOVED };
