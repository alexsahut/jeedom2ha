// ARTEFACT — Q-01 : le résultat d'une action Home Assistant lancée depuis la page (jeedom2ha.js) cite un nom libre
// Jeedom ; `showAlert` rend du HTML, le message y entre donc échappé, une seule fois. Exécute le vrai code de
// l'interface sur le faux DOM. Données d'exemple génériques uniquement.
'use strict';

const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const { createUi, BRIDGE_UP } = require('./helpers/ui_harness');

const ROOM = { object_id: 7, object_name: 'Pièce A', equipments: [{ eq_id: 1, eq_name: 'Équipement 1', enabled: true }] };

function republish(payload) {
  const ui = createUi([ROOM]);
  ui.respond('getBridgeStatus', { state: 'ok', result: BRIDGE_UP });
  ui.click('.j2ha-ha-action[data-ha-action="republier"]');
  ui.lastConfirmation().options.buttons.confirm.callback();
  ui.respond('executeHaAction', { state: 'ok', result: { payload } });
  assert.equal(ui.dom.alerts.length, 1);
  return ui.dom.alerts[0];
}

describe('Q-01 — message d’action de la page échappé avant showAlert', () => {
  it('un nom contenant du HTML (périmètre et message du démon) s’affiche comme du texte', () => {
    const alert = republish({ resultat: 'succes', message: 'Équipement <b>B</b> publié.', perimetre_impacte: { nom: '<img src=x onerror=1>' } });
    assert.equal(alert.message, '&lt;img src=x onerror=1&gt; — Équipement &lt;b&gt;B&lt;/b&gt; publié.');
    assert.equal(alert.level, 'success');
  });

  it('un nom avec « & » n’est échappé qu’une fois', () => {
    const alert = republish({ resultat: 'succes', message: 'Fait.', perimetre_impacte: { nom: 'Pièce A & B' } });
    assert.equal(alert.message, 'Pièce A &amp; B — Fait.');
  });

  it('un message sans caractère spécial est inchangé', () => {
    const alert = republish({ resultat: 'echec', message: 'Échec.', perimetre_impacte: { nom: 'Pièce A' } });
    assert.equal(alert.message, 'Pièce A — Échec.');
    assert.equal(alert.level, 'danger');
  });
});
