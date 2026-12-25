// Règle unique des gardes « aucune ligne retirée » pour les données neutralisées, et réglages du gate lus dans l'environnement.
'use strict';

const path = require('node:path');
const { pathToFileURL } = require('node:url');
const test = require('node:test');
const assert = require('node:assert/strict');
const { removedLines, neutralize } = require('./helpers/git_base');

const REAL = ['192.', '168.', '1.', '21'].join('');
const diffOf = (file, ...lines) => [`diff --git a/${file} b/${file}`, `--- a/${file}`, `+++ b/${file}`, '@@ -1 +1 @@', ...lines].join('\n') + '\n';

test('garde — une ligne retirée n’est admise que par sa version neutralisée, dans le même fichier', () => {
  const old = `-host = "${REAL}"`;
  assert.equal(neutralize(old), '-host = "192.0.2.21"');
  assert.deepEqual(removedLines(diffOf('a', old, '+host = "192.0.2.21"')), []);
  assert.deepEqual(removedLines(diffOf('a', old)), [old], 'sans ajout');
  assert.deepEqual(removedLines(diffOf('a', old, '+host = "192.0.2.22"')), [old], 'autre valeur');
  assert.deepEqual(removedLines(diffOf('a', old, '+host = "192.0.2.21" # x')), [old], 'ligne modifiée en plus');
  assert.deepEqual(removedLines(diffOf('a', old) + diffOf('b', '+host = "192.0.2.21"')), [old], 'autre fichier');
  assert.deepEqual(removedLines(diffOf('a', old, old, '+host = "192.0.2.21"')), [old], 'un ajout n’admet qu’un retrait');
  assert.deepEqual(removedLines(diffOf('a', '-x = 1', '+x = 1')), ['-x = 1'], 'ligne sans donnée de la maison');
});

test('garde — l’origine du gate : une ligne exacte, dans ses deux fichiers seulement', () => {
  const old = `-const ORIGIN = 'https://domobox.${['famille-', 'sahut', '.fr'].join('')}';`;
  const now = "+const ORIGIN = process.env.JEEDOM2HA_GATE_ORIGIN || 'https://domobox.example.org';";
  for (const file of ['tests/e2e/gate/run-gate.mjs', 'tests/e2e/gate/page-load-request-inventory.mjs']) {
    assert.deepEqual(removedLines(diffOf(file, old, now)), [], file);
    assert.deepEqual(removedLines(diffOf(file, old)), [old], 'sans ajout');
    assert.deepEqual(removedLines(diffOf(file, old, now + ' // x')), [old], 'ajout inexact');
    assert.deepEqual(removedLines(diffOf(file, old.replace('const', 'let'), now)), [old.replace('const', 'let')], 'retrait inexact');
  }
  assert.deepEqual(removedLines(diffOf('tests/e2e/gate/lib/policy.mjs', old, now)), [old], 'autre fichier');
});

test('gate — variable absente ou origine inexacte : refus', async () => {
  const { requireGateEnv, requireGateOrigin } = await import(pathToFileURL(path.join(__dirname, '..', 'e2e', 'gate', 'lib', 'gate-env.mjs')).href);
  assert.throws(() => requireGateEnv('X', {}), /variable-absente: X/);
  assert.throws(() => requireGateOrigin({}), /variable-absente: JEEDOM2HA_GATE_ORIGIN/);
  for (const value of ['http://box.example.org', 'https://box.example.org/', 'https://box.example.org/x', 'https://u:p@box.example.org',
    'https://*.example.org', 'https://a.example.org,https://b.example.org', '*', 'box.example.org']) {
    assert.throws(() => requireGateOrigin({ JEEDOM2HA_GATE_ORIGIN: value }), /variable-invalide/, value);
  }
  assert.equal(requireGateOrigin({ JEEDOM2HA_GATE_ORIGIN: 'https://box.example.org' }), 'https://box.example.org');
});
