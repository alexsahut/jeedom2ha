// ARTEFACT — Liens « En savoir plus » : chaque ancre utilisée par l'interface existe dans la documentation FR et EN.
// L'adresse de la documentation suit la langue de Jeedom (plugin_info/info.json, `#language#`), l'ancre reste le nom français :
// - docs/fr_FR/index.md : l'ancre est celle d'un titre ;
// - docs/en_US/index.md : l'ancre est celle d'un titre, ou un `<a id="…"></a>` posé juste avant le titre visé.
'use strict';

const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const assert = require('node:assert/strict');

const root = path.join(__dirname, '..', '..');
const read = (file) => fs.readFileSync(path.join(root, file), 'utf8');
const slug = (title) => title.toLowerCase().replace(/[^\p{L}\p{N}\s-]/gu, '').replace(/\s/g, '-');
const titles = (md) => md.split('\n').filter((l) => /^#{1,6} /.test(l)).map((l) => slug(l.replace(/^#+ /, '').trim()));
const ids = (md) => [...md.matchAll(/<a id="([^"]+)"><\/a>/g)].map((m) => m[1]);

function sources(dir) {
  return fs.readdirSync(path.join(root, dir), { withFileTypes: true }).flatMap((e) => {
    const rel = path.join(dir, e.name);
    if (e.isDirectory()) return sources(rel);
    return /\.(php|js)$/.test(e.name) ? [rel] : [];
  });
}

// Formes utilisées par l'interface : attribut posé dans le PHP, option `doc` (valeur directe ou par défaut), variable `doc`
// (choix entre deux ancres), 2e argument de `typeInfo`, constante `…ANCHOR`.
const LITERAL = /'([^'\n]+)'/g;
const FORMS = [
  /data-j2ha-doc="([^"<>]+)"/g,
  /\b(?:doc:|var doc =)([^;}\n]*)/g,
  /\btypeInfo\([^\n]*?(?<!null),\s*('[^'\n]+')\s*[,)]/g,
  /\b\w*ANCHOR = ('[^'\n]+')/g,
];

function usedAnchors() {
  const used = new Map();
  const add = (anchor, file) => used.set(anchor.replace(/^#/, ''), file);
  for (const file of ['desktop', 'plugin_info', 'core'].flatMap(sources)) {
    const code = read(file).split('\n').filter((l) => !/^\s*\/\//.test(l)).join('\n');
    FORMS.forEach((form, i) => {
      for (const m of code.matchAll(form)) {
        if (i === 0) add(m[1], file);
        else for (const lit of m[1].replace(/\/.*?\/\.test\([^?]*\?/, '').matchAll(LITERAL)) add(lit[1], file);
      }
    });
  }
  return used;
}

const used = usedAnchors();
const fr = read('docs/fr_FR/index.md');
const en = read('docs/en_US/index.md');

test('ancres « En savoir plus » — le relevé couvre le PHP et le JS', () => {
  assert.deepEqual([...used.keys()].sort(), [
    'alarmes', 'ce-qui-est-publié-avancé', 'choisir-ce-qui-est-publié', 'configuration', 'connexion-au-broker-mqtt',
    'corriger-le-type', 'la-barre-détat', 'le-guide-de-démarrage', 'les-causes-de-blocage', 'santé-de-jeedom',
    'vérifier-linstallation',
  ].sort());
});

test('ancres « En savoir plus » — chacune est un titre de la documentation française', () => {
  const known = titles(fr);
  for (const [anchor, file] of used) assert.ok(known.includes(anchor), `${file} → docs/fr_FR/index.md#${anchor}`);
});

test('ancres « En savoir plus » — chacune est un titre ou un id de la documentation anglaise', () => {
  const known = [...titles(en), ...ids(en)];
  for (const [anchor, file] of used) {
    assert.equal(known.filter((k) => k === anchor).length, 1, `${file} → docs/en_US/index.md#${anchor} (une seule fois)`);
  }
});

test('ancres anglaises — chaque id est posé juste avant le titre de même rang que le titre français', () => {
  const heads = (md) => md.split('\n').filter((l) => /^#{1,6} /.test(l));
  const [frHeads, enHeads] = [heads(fr), heads(en)];
  assert.equal(enHeads.length, frHeads.length, 'mêmes sections en FR et en EN');
  for (const m of en.matchAll(/<a id="([^"]+)"><\/a>\n\n([^\n]*)/g)) {
    assert.equal(enHeads.indexOf(m[2]), titles(fr).indexOf(m[1]), `${m[1]} → ${m[2]}`);
  }
  assert.equal([...en.matchAll(/<a id="[^"]+"><\/a>\n\n#/g)].length, ids(en).length, 'aucun id isolé');
});
