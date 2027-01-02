"""Un événement Jeedom plus récent que la lecture d'une synchro n'est jamais écrasé par elle.

Cas réel (thermostat) : la synchro de service lit la topologie (« Actif » = 1), le chauffage
s'arrête pendant la lecture (événement 0, ``idle`` publié), puis la requête arrive au démon avec
l'ancien 1 : ``heating`` était republié (retenu) et restait jusqu'au changement suivant.
Identifiants synthétiques du corpus doré (CC-48).
"""

from __future__ import annotations

import copy
import json
import time
from pathlib import Path

import pytest

import transport.http_server as http_server
from sync.state import StateSynchronizer

THERMOSTAT = 11000
MODE = 110004
STATE = 110008
ACTION_TOPIC = f"jeedom2ha/{THERMOSTAT}/action"
ALARM = 230
ALARM_ENABLE = 23001
ALARM_STATUS = 23002
ALARM_MODE = 23006
ALARM_TOPIC = f"jeedom2ha/{ALARM}/alarm/state"
HEADERS = {"X-Local-Secret": "s"}
PAYLOAD = json.loads(
    (Path(__file__).resolve().parents[1] / "fixtures" / "golden_corpus" / "sync_payload.json")
    .read_text(encoding="utf-8"))


class _Bridge:
    def __init__(self):
        self.is_connected = True
        self.published = []
        self.on_publish = None

    def publish_message(self, topic, payload, qos=0, retain=False):
        self.published.append((topic, payload))
        if self.on_publish is not None:
            self.on_publish(topic)
        return True

    def last(self, topic):
        values = [payload for published, payload in self.published if published == topic]
        return values[-1] if values else None


def _payload(read_at=None, **values):
    """Topologie du corpus, valeurs remplacées (``c<cmd_id>=valeur``), heure de lecture du PHP."""
    payload = copy.deepcopy(PAYLOAD)
    for eq in payload["eq_logics"]:
        for cmd in eq["cmds"]:
            cmd["current_value"] = values.get(f"c{cmd['id']}", cmd.get("current_value"))
    if read_at is not None:
        payload["topology_read_at"] = read_at
    return payload


@pytest.fixture
async def env(aiohttp_client, tmp_path, monkeypatch):
    monkeypatch.setattr(http_server, "_resolve_data_dir", lambda _request: str(tmp_path))
    app = http_server.create_app(local_secret="s")
    bridge = _Bridge()
    app["mqtt_bridge"] = bridge
    sync = StateSynchronizer(app, bridge)
    sync.alarm_coalesce_s = 0
    app["state_synchronizer"] = sync
    cli = await aiohttp_client(app)

    async def post_sync(payload):
        resp = await cli.post("/action/sync", headers=HEADERS, json={
            "action": "sync", "payload": payload, "request_id": "r", "timestamp": "t"})
        assert resp.status == 200, await resp.text()

    return cli, bridge, sync, post_sync


# --- Hypothèse du signalement : deux événements dans la même seconde, valeur voisine périmée ---

@pytest.mark.parametrize("events", [
    [(STATE, "0"), (MODE, "Mode A")],
    [(MODE, "Mode A"), (STATE, "0")],
])
async def test_arret_et_mode_dans_les_deux_ordres_finissent_a_idle(env, events):
    _cli, bridge, sync, post_sync = env
    await post_sync(_payload())  # la topologie (voisine) garde « Actif » = 1
    assert bridge.last(ACTION_TOPIC) == "heating"
    for cmd_id, value in events:
        await sync.handle_state_message(THERMOSTAT, cmd_id, value)
    assert bridge.last(ACTION_TOPIC) == "idle"


# --- Cause réelle : synchro lue avant l'événement ----------------------------------------------

async def test_arret_recu_pendant_la_lecture_php_survit_a_la_synchro(env):
    _cli, bridge, sync, post_sync = env
    await post_sync(_payload())
    read_at = time.time() - 2  # le PHP a commencé à lire il y a 2 s
    await sync.handle_state_message(THERMOSTAT, STATE, "0")
    assert bridge.last(ACTION_TOPIC) == "idle"
    await post_sync(_payload(read_at))  # porte encore « Actif » = 1
    assert bridge.last(ACTION_TOPIC) == "idle"
    assert sync.last_event_value(THERMOSTAT, STATE) == "0"
    # Un événement de mode ultérieur ne ressuscite pas l'ancienne valeur.
    await sync.handle_state_message(THERMOSTAT, MODE, "Mode B")
    assert bridge.last(ACTION_TOPIC) == "idle"


async def test_arret_recu_pendant_le_traitement_de_la_synchro(env):
    _cli, bridge, sync, post_sync = env
    await post_sync(_payload())

    def _stop(topic):
        if topic.startswith("homeassistant/"):  # discovery en cours : avant l'envoi des états
            bridge.on_publish = None
            sync._pending_click_values[(THERMOSTAT, STATE)] = (time.monotonic(), "0")

    bridge.on_publish = _stop
    await post_sync(_payload(time.time()))
    assert bridge.on_publish is None
    assert bridge.last(ACTION_TOPIC) == "idle"


async def test_lecture_posterieure_a_l_evenement_corrige_l_etat(env):
    """Sens inverse : la synchro reste le rattrapage d'un événement manqué."""
    _cli, bridge, sync, post_sync = env
    await post_sync(_payload())
    await sync.handle_state_message(THERMOSTAT, STATE, "1")
    await post_sync(_payload(time.time(), **{f"c{STATE}": "0"}))
    assert bridge.last(ACTION_TOPIC) == "idle"


async def test_alarme_desarmee_pendant_la_lecture_php(env):
    _cli, bridge, sync, post_sync = env
    armed = {f"c{ALARM_ENABLE}": "1", f"c{ALARM_STATUS}": "0", f"c{ALARM_MODE}": "total"}
    await post_sync(_payload(**armed))
    before = bridge.last(ALARM_TOPIC)
    assert before is not None and before.startswith("armed")
    read_at = time.time() - 2
    await sync.handle_state_message(ALARM, ALARM_ENABLE, "0")
    assert bridge.last(ALARM_TOPIC) == "disarmed"
    await post_sync(_payload(read_at, **armed))
    assert bridge.last(ALARM_TOPIC) == "disarmed"


async def test_publier_lu_avant_l_arret_ne_republie_pas_heating(env):
    cli, bridge, sync, post_sync = env
    await post_sync(_payload())
    read_at = time.time() - 2
    await sync.handle_state_message(THERMOSTAT, STATE, "0")
    bridge.published.clear()
    resp = await cli.post("/action/execute", headers=HEADERS, json={
        "intention": "publier", "portee": "equipement", "selection": [THERMOSTAT],
        "current_values": {str(STATE): "1", str(MODE): "Mode A"},
        "current_values_read_at": read_at})
    assert resp.status == 200, await resp.text()
    assert bridge.last(ACTION_TOPIC) == "idle"


@pytest.mark.parametrize("value", [None, True, "1", float("nan"), float("inf"), [], time.time() + 3600])
def test_heure_de_lecture_inexploitable_garde_l_arrivee(value):
    received_at = time.monotonic()
    assert http_server._jeedom_read_at(value, received_at) == received_at


def test_heure_de_lecture_convertie():
    received_at = time.monotonic()
    assert http_server._jeedom_read_at(time.time() - 5, received_at) == pytest.approx(received_at - 5, abs=0.5)
