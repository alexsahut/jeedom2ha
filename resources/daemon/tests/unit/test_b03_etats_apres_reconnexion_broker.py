"""B-03 — un état changé dans Jeedom pendant une coupure MQTT est republié à la reconnexion.

Identifiants et noms synthétiques. Contrat testé (``broker_reconnect`` seulement) :
- ordre : pont ``online`` -> dépublications différées -> états -> discovery des équipements ;
- un message retenu par topic d'état, lissé, valeur relue en mémoire au moment de l'envoi ;
- seule une valeur lue ou reçue de Jeedom part, jamais un ordre non confirmé ;
- une nouvelle reconnexion remplace la passe en cours.
"""
from __future__ import annotations

import asyncio
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from sync.command import CommandSynchronizer
from sync.state import StateSynchronizer
from transport.http_server import create_app
from transport.mqtt_client import BRIDGE_STATUS_TOPIC, MqttBridge

SECRET = "test-secret-b03"
HEADERS = {"X-Local-Secret": SECRET}

LIGHT, COVER, LOCK, GARAGE, SWITCH, SENSOR, CLIMATE, NO_STATE, MULTI = range(8101, 8110)
STATE_PASS_DELAY_S = 0.05  # espacement maximal entre deux équipements de la passe d'états

_REAL_SLEEP = asyncio.sleep


def _raw(eq_id, rank, generic_type, type_="action", sub_type="other", value=None):
    return {"id": eq_id * 10 + rank, "name": f"cmd {rank}", "generic_type": generic_type, "type": type_,
            "sub_type": sub_type, "current_value": value, "logical_id": None}


def _eq(eq_id, cmds):
    return {"id": eq_id, "name": f"Essai {eq_id}", "object_id": 1, "is_enable": True, "is_visible": True,
            "eq_type": "virtual", "is_excluded": False, "status": {"timeout": 0}, "cmds": cmds}


EQUIPMENTS = {
    LIGHT: _eq(LIGHT, [
        _raw(LIGHT, 1, "LIGHT_ON"), _raw(LIGHT, 2, "LIGHT_OFF"),
        _raw(LIGHT, 3, "LIGHT_STATE", "info", "binary", "0")]),
    COVER: _eq(COVER, [
        _raw(COVER, 1, "FLAP_UP"), _raw(COVER, 2, "FLAP_DOWN"),
        _raw(COVER, 3, "FLAP_STATE", "info", "numeric", "0"), _raw(COVER, 4, "FLAP_SLIDER", "action", "slider")]),
    LOCK: _eq(LOCK, [
        _raw(LOCK, 1, "LOCK_OPEN"), _raw(LOCK, 2, "LOCK_CLOSE"),
        _raw(LOCK, 3, "LOCK_STATE", "info", "binary", "1")]),
    GARAGE: _eq(GARAGE, [
        _raw(GARAGE, 1, "GB_OPEN"), _raw(GARAGE, 2, "GB_CLOSE"),
        _raw(GARAGE, 3, "GARAGE_STATE", "info", "numeric", "0")]),
    SWITCH: _eq(SWITCH, [
        _raw(SWITCH, 1, "ENERGY_ON"), _raw(SWITCH, 2, "ENERGY_OFF"),
        _raw(SWITCH, 3, "ENERGY_STATE", "info", "binary", "0")]),
    SENSOR: _eq(SENSOR, [_raw(SENSOR, 3, "TEMPERATURE", "info", "numeric", "19")]),
    CLIMATE: _eq(CLIMATE, [
        _raw(CLIMATE, 1, "THERMOSTAT_SET_SETPOINT", "action", "slider"),
        _raw(CLIMATE, 3, "THERMOSTAT_SETPOINT", "info", "numeric", "19"),
        _raw(CLIMATE, 4, "THERMOSTAT_TEMPERATURE", "info", "numeric", "18")]),
    NO_STATE: _eq(NO_STATE, [_raw(NO_STATE, 1, "ENERGY_ON"), _raw(NO_STATE, 2, "ENERGY_OFF")]),
    # Deux interrupteurs (Story 11.3) : une principale (n° 3) et une secondaire (n° 6).
    MULTI: _eq(MULTI, [
        {**_raw(MULTI, 3, "SWITCH_STATE", "info", "binary", "0"), "name": "Pompe"},
        {**_raw(MULTI, 1, "SWITCH_ON"), "name": "Pompe On"},
        {**_raw(MULTI, 2, "SWITCH_OFF"), "name": "Pompe Off"},
        {**_raw(MULTI, 6, "SWITCH_STATE", "info", "binary", "0"), "name": "Vanne"},
        {**_raw(MULTI, 4, "SWITCH_ON"), "name": "Vanne On"},
        {**_raw(MULTI, 5, "SWITCH_OFF"), "name": "Vanne Off"}]),
}

# Changement pendant la coupure : équipement -> (nouvelle valeur Jeedom de la commande n° 3).
CHANGES = {LIGHT: "1", COVER: "99", LOCK: "0", GARAGE: "255", SWITCH: "1", SENSOR: "23", CLIMATE: "21"}


class _Bus:
    """Pont MQTT factice : journal des publications, échecs et connexion pilotables."""

    def __init__(self):
        self.sent = []
        self.failing = set()
        self.is_connected = True
        self.state = "connected"
        self.broker_info = "broker.example.invalid:1883"
        self.start = AsyncMock()
        self.stop = AsyncMock()

    def publish_message(self, topic, payload, qos=1, retain=False):
        self.sent.append((topic, payload, qos, retain))
        return topic not in self.failing

    async def collect_retained_topics(self, *_args, **_kwargs):
        return []


class _Clock:
    """Remplace ``asyncio.sleep`` : note les délais, exécute une action après le premier état envoyé."""

    def __init__(self, bus, state_topics):
        self.bus, self.state_topics = bus, state_topics
        self.delays_before_discovery = []
        self.action = None
        self.fired = False

    async def sleep(self, delay=0, *_args, **_kwargs):
        if not _discoveries(self.bus):
            self.delays_before_discovery.append(delay)
        if self.action is not None and not self.fired and _states(self.bus, self.state_topics):
            self.fired = True
            await self.action()
        await _REAL_SLEEP(0)


def _states(bus, topics):
    return [entry for entry in bus.sent if entry[0] in topics]


def _discoveries(bus):
    return [i for i, e in enumerate(bus.sent)
            if e[0].startswith("homeassistant/") and "jeedom2ha_8" in e[0]]


@pytest.fixture
def park(tmp_path, aiohttp_client):
    """Démon synchronisé sur les équipements demandés, journal vidé, rappels MQTT capturés."""

    async def _build(*eq_ids, scenarios=()):
        app = create_app(local_secret=SECRET)
        app["data_dir"] = str(tmp_path)
        bus = app["mqtt_bridge"] = _Bus()
        state_sync = app["state_synchronizer"] = StateSynchronizer(app=app, mqtt_bridge=bus)
        payload = {"timestamp": "2026-12-24T00:00:00Z", "objects": [{"id": 1, "name": "Zone"}],
                   "eq_logics": [EQUIPMENTS[i] for i in eq_ids], "scenarios": list(scenarios), "scenarios_complete": True,
                   "sync_config": {"confidence_policy": "sure_probable"}}
        with patch("transport.http_server.asyncio.sleep", new=AsyncMock()):
            cli = await aiohttp_client(app)
            resp = await cli.post("/action/sync", headers=HEADERS, json={
                "action": "sync", "payload": payload, "request_id": "b03", "timestamp": "2026-12-24T00:00:00Z"})
            assert resp.status == 200, await resp.text()
            resp = await cli.post("/action/mqtt_connect", headers=HEADERS, json={
                "payload": {"host": "broker.example.invalid", "port": 1883}})
            assert resp.status == 200
        for eq_id in eq_ids:
            assert app["publications"][eq_id].discovery_published is True, eq_id
        if GARAGE in eq_ids:
            assert app["publications"][GARAGE].mapping_result.ha_entity_type == "cover"
        callbacks = bus.start.call_args.kwargs
        topics = {e[0] for e in bus.sent if e[0].startswith("jeedom2ha/") and "availability" not in e[0]}
        bus.sent.clear()
        return SimpleNamespace(app=app, bus=bus, sync=state_sync, topics=topics, clock=_Clock(bus, topics),
                               reconnect=callbacks["on_reconnect_cb"], birth=callbacks["on_ha_birth_cb"])

    return _build


async def _event_while_down(p, eq_id, value):
    p.bus.is_connected = False
    assert await p.sync.handle_state_message(eq_id, eq_id * 10 + 3, value) is False
    p.bus.is_connected = True


async def _run(p, callback=None):
    with patch("transport.http_server.asyncio.sleep", new=p.clock.sleep):
        await (callback or p.reconnect)()


def _payloads(p, topic):
    return [e[1] for e in p.bus.sent if e[0] == topic]


# --- 1. le défaut ---------------------------------------------------------------------------------

@pytest.mark.parametrize("eq_id", list(CHANGES))
async def test_a_change_missed_during_the_outage_is_sent_once_per_topic_and_retained(park, eq_id):
    p = await park(eq_id)
    # Référence : ce que le même événement publie broker connecté.
    assert await p.sync.handle_state_message(eq_id, eq_id * 10 + 3, CHANGES[eq_id]) is True
    expected = {e[0]: e[1] for e in p.bus.sent}
    assert expected
    p.bus.sent.clear()
    await _event_while_down(p, eq_id, CHANGES[eq_id])
    assert p.bus.sent == []
    await _run(p)
    for topic, payload in expected.items():
        assert [e for e in p.bus.sent if e[0] == topic] == [(topic, payload, 1, True)]


@pytest.mark.parametrize("scenarios", [(), ({"id": 8190, "name": "Essai", "is_active": True},)],
                         ids=["sans_scenario", "avec_bouton_de_scenario"])
async def test_a_park_of_secondaries_under_a_refused_primary_gets_its_missed_states(park, scenarios):
    """Revue Codex — principale refusée, secondaire publiée (Story 19.2) : aucune principale à republier."""
    p = await park(MULTI, scenarios=scenarios)
    primary = p.app["publications"][MULTI]
    (secondary,) = primary.mapping_result.additional_mappings
    assert secondary.publication_decision_ref.discovery_published is True
    primary.should_publish = primary.discovery_published = False
    topic = secondary.publication_decision_ref.state_topic
    p.bus.is_connected = False
    assert await p.sync.handle_state_message(MULTI, MULTI * 10 + 6, "1") is False
    p.bus.is_connected = True
    # Une dépublication en attente, pour vérifier l'ordre quand des boutons de scénario sont republiés.
    p.app["pending_discovery_unpublish"][8199] = "switch"
    await _run(p)
    assert [e for e in p.bus.sent if e[0] in p.topics] == [(topic, "ON", 1, True)]  # une passe, sans la principale
    if scenarios:
        order = [e[0] for e in p.bus.sent]
        removed = [i for i, e in enumerate(p.bus.sent) if "jeedom2ha_8199" in e[0] and e[1] == ""]
        button = [i for i, t in enumerate(order) if t.startswith("homeassistant/button/") and "8190" in t]
        assert removed and button
        assert max(removed) < order.index(topic) < min(button)


async def test_unchanged_states_are_sent_too_for_a_broker_without_persistence(park):
    p = await park(LIGHT, SWITCH)
    await _run(p)
    assert _payloads(p, f"jeedom2ha/{LIGHT}/state") == ["OFF"]
    assert _payloads(p, f"jeedom2ha/{SWITCH}/state") == ["OFF"]


# --- 2. jamais un état périmé ---------------------------------------------------------------------

async def test_only_the_last_of_several_missed_values_is_sent(park):
    p = await park(LIGHT)
    for value in ("1", "0", "1"):
        await _event_while_down(p, LIGHT, value)
    await _run(p)
    assert _payloads(p, f"jeedom2ha/{LIGHT}/state") == ["ON"]


async def test_an_event_received_during_the_pass_wins(park):
    p = await park(LIGHT, SWITCH)

    async def _late_event():
        await p.sync.handle_state_message(SWITCH, SWITCH * 10 + 3, "1")

    p.clock.action = _late_event
    await _run(p)
    assert p.clock.fired, "aucune passe d'états"
    assert _payloads(p, f"jeedom2ha/{SWITCH}/state")[-1] == "ON"
    assert "OFF" not in _payloads(p, f"jeedom2ha/{SWITCH}/state")


@pytest.mark.parametrize("confirmed,expected", [("0", ["OFF"]), (None, [])])
async def test_an_order_never_confirmed_by_jeedom_is_not_sent_as_a_state(park, confirmed, expected):
    """Ordre ON envoyé, aucune confirmation, coupure, reconnexion : dernière valeur Jeedom, ou rien."""
    p = await park(LIGHT, SWITCH)
    if confirmed is None:
        # Aucune valeur connue de Jeedom pour la lampe ; l'interrupteur sert de témoin.
        p.sync._pending_click_values.pop((LIGHT, LIGHT * 10 + 3), None)
    commands = CommandSynchronizer(p.app, p.bus, "http://jeedom.example.invalid/api", "cle-factice")
    with patch.object(CommandSynchronizer, "_execute_exec_cmd", new=AsyncMock(return_value=True)) as execute:
        await commands.handle_command_message(f"jeedom2ha/{LIGHT}/set", "ON")
    execute.assert_awaited_once()
    p.bus.is_connected = False
    p.bus.is_connected = True
    p.bus.sent.clear()
    await _run(p)
    assert _payloads(p, f"jeedom2ha/{SWITCH}/state") == ["OFF"]
    assert _payloads(p, f"jeedom2ha/{LIGHT}/state") == expected


async def test_an_entity_without_state_feedback_gets_no_state(park):
    p = await park(LIGHT, NO_STATE)
    await _run(p)
    assert _payloads(p, f"jeedom2ha/{LIGHT}/state") == ["OFF"]
    assert _payloads(p, f"jeedom2ha/{NO_STATE}/state") == []


async def test_an_equipment_removed_during_the_pass_gets_no_state(park):
    p = await park(LIGHT, SWITCH)

    async def _remove():
        p.app["publications"].pop(SWITCH)

    p.clock.action = _remove
    await _run(p)
    assert p.clock.fired, "aucune passe d'états"
    assert _payloads(p, f"jeedom2ha/{SWITCH}/state") == []


# --- 3. disponibilité / états / discovery ---------------------------------------------------------

async def test_order_is_online_then_states_then_discovery_within_a_short_bounded_time(park):
    """``online`` part dès la connexion ; les états suivent avant toute discovery d'équipement."""
    p = await park(*CHANGES)
    client = MagicMock()
    client.subscribe.return_value = (0, 1)
    client.publish.side_effect = lambda t, m, qos=0, retain=False: p.bus.publish_message(t, m, qos, retain)
    MqttBridge()._on_connect(client, None, None, 0)
    await _run(p)
    order = [e[0] for e in p.bus.sent]
    assert (BRIDGE_STATUS_TOPIC, "online", 1, True) == p.bus.sent[0]
    states = [i for i, topic in enumerate(order) if topic in p.topics]
    assert {order[i] for i in states} == p.topics
    assert max(states) < min(_discoveries(p.bus))
    # Lissé, mais « online » ne dure pas avec d'anciens états.
    assert p.clock.delays_before_discovery
    assert all(0 < delay <= STATE_PASS_DELAY_S for delay in p.clock.delays_before_discovery)
    assert len(p.clock.delays_before_discovery) <= len(CHANGES)
    # La disponibilité locale (retenue) n'est pas remise « online » avant les états.
    assert not [t for t in order[:max(states)] if t.endswith("/availability")]


# --- 4. pas de tempête, coupures répétées, échecs -------------------------------------------------

async def test_a_new_reconnection_replaces_the_running_pass(park):
    p = await park(LIGHT, SWITCH, LOCK)
    after_second = []

    async def _second():
        p.bus.sent.clear()
        await p.reconnect()
        after_second.append(len(_states(p.bus, p.topics)))

    p.clock.action = _second
    await _run(p)
    assert p.clock.fired, "aucune passe d'états"
    assert after_second == [len(p.topics)]                       # la seconde passe est complète
    assert len(_states(p.bus, p.topics)) == len(p.topics)        # la première ne reprend pas


async def test_a_new_outage_stops_the_pass_and_the_next_reconnection_sends_everything(park):
    p = await park(LIGHT, SWITCH, LOCK)

    async def _cut():
        p.bus.sent.clear()
        p.bus.is_connected = False

    p.clock.action = _cut
    await _run(p)
    assert p.clock.fired, "aucune passe d'états"
    assert _states(p.bus, p.topics) == []
    p.bus.is_connected = True
    await _run(p)
    assert sorted(e[0] for e in _states(p.bus, p.topics)) == sorted(p.topics)


async def test_a_failed_state_is_logged_and_does_not_block_the_others(park, caplog):
    p = await park(LIGHT, SWITCH)
    p.bus.failing.add(f"jeedom2ha/{LIGHT}/state")
    with caplog.at_level(logging.WARNING):
        await _run(p)
    assert _payloads(p, f"jeedom2ha/{SWITCH}/state") == ["OFF"]
    assert any(f"jeedom2ha/{LIGHT}/state" in r.getMessage() for r in caplog.records)
    assert _discoveries(p.bus)


# --- 5. inchangé ----------------------------------------------------------------------------------

async def test_ha_birth_does_not_resend_the_states(park):
    p = await park(LIGHT, SWITCH)
    await _run(p, p.birth)
    assert _discoveries(p.bus)
    assert _states(p.bus, p.topics) == []


async def test_ha_birth_does_not_resend_the_states_of_a_park_of_secondaries(park):
    p = await park(MULTI)
    primary = p.app["publications"][MULTI]
    primary.should_publish = primary.discovery_published = False
    await _run(p, p.birth)
    assert _states(p.bus, p.topics) == []
