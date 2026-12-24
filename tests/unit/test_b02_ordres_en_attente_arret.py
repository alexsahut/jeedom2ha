"""B-02 — à l'arrêt du pont, les ordres en file sont abandonnés ; l'ordre déjà parti se termine.

`/action/mqtt_connect` arrête puis relance le pont dans le même démon : un ordre resté en file
ne doit pas partir après la reconnexion. Données fictives.
"""
import asyncio
import gc
import logging
import warnings
from unittest.mock import MagicMock, patch

import pytest

from resources.daemon.transport.mqtt_client import MqttBridge

LOGGER_NAME = "resources.daemon.transport.mqtt_client"


class _Orders:
    """Gestionnaire d'ordres : chaque ordre reste en cours tant que `release` n'est pas appelé."""

    def __init__(self):
        self.started = []
        self.finished = []
        self.cancelled = []
        self._gates = {}

    def _gate(self, payload):
        return self._gates.setdefault(payload, asyncio.Event())

    async def handle(self, topic, payload):
        self.started.append(payload)
        try:
            await self._gate(payload).wait()
        except asyncio.CancelledError:
            self.cancelled.append(payload)
            raise
        self.finished.append(payload)

    def release(self, *payloads):
        for payload in payloads:
            self._gate(payload).set()


async def _settle():
    for _ in range(10):
        await asyncio.sleep(0)


async def _start(bridge):
    client = MagicMock()
    client.subscribe.return_value = (0, 1)
    with patch("resources.daemon.transport.mqtt_client.mqtt.Client", return_value=client):
        await bridge.start({"host": "localhost", "port": 1883})
    bridge._on_connect(client, None, {}, 0)
    return client


def _receive(bridge, eq_id, payload):
    bridge._on_message(None, None, MagicMock(topic=f"jeedom2ha/{eq_id}/set", payload=payload.encode(), retain=False))


@pytest.fixture
async def running():
    bridge, orders = MqttBridge(), _Orders()
    bridge.set_command_handler(orders.handle)
    await _start(bridge)
    await _settle()
    return bridge, orders


async def test_ordre_en_file_abandonne_et_ordre_en_cours_termine(running, caplog):
    bridge, orders = running
    for payload in ("A", "B", "C"):
        _receive(bridge, 101, payload)
    await _settle()
    assert orders.started == ["A"]

    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        await bridge.stop()
    await _start(bridge)
    orders.release("A", "B", "C")
    await _settle()

    assert orders.started == ["A"]
    assert orders.finished == ["A"]
    assert orders.cancelled == []
    abandoned = [r.getMessage() for r in caplog.records if "abandoned" in r.getMessage()]
    assert len(abandoned) == 1
    assert "2" in abandoned[0]
    assert "jeedom2ha/" not in abandoned[0]  # nombre seulement, ni topic ni contenu


async def test_deux_equipements_independants(running):
    bridge, orders = running
    for eq_id, payload in ((101, "A1"), (101, "A2"), (202, "B1"), (202, "B2")):
        _receive(bridge, eq_id, payload)
    await _settle()
    assert orders.started == ["A1", "B1"]

    await bridge.stop()
    await _start(bridge)
    orders.release("A1", "A2", "B1", "B2")
    await _settle()

    assert orders.started == ["A1", "B1"]
    assert sorted(orders.finished) == ["A1", "B1"]


async def test_nouvel_ordre_apres_reconnexion_n_attend_pas_l_ancienne_file(running):
    bridge, orders = running
    _receive(bridge, 101, "A")
    _receive(bridge, 101, "B")
    await _settle()

    await bridge.stop()
    await _start(bridge)
    _receive(bridge, 101, "NEW")
    await _settle()
    assert orders.started == ["A", "NEW"]  # A est encore en cours

    orders.release("A", "B", "NEW")
    await _settle()
    assert orders.started == ["A", "NEW"]
    assert sorted(orders.finished) == ["A", "NEW"]


async def test_ordre_recu_avant_l_arret_mais_pas_encore_distribue(running, caplog):
    """Le message attend dans la boucle asyncio (stop() la bloque pendant l'envoi de « offline »)."""
    bridge, orders = running
    orders.release("LATE")
    _receive(bridge, 101, "LATE")
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        await bridge.stop()
        await _start(bridge)
        await _settle()

    assert orders.started == []
    assert any("abandoned" in r.getMessage() for r in caplog.records)


async def test_aucune_coroutine_jamais_attendue(running):
    bridge, orders = running
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        _receive(bridge, 101, "A")
        _receive(bridge, 101, "B")
        await _settle()
        _receive(bridge, 202, "C")
        await asyncio.sleep(0)  # tâche de C créée, pas encore démarrée
        await bridge.stop()
        orders.release("A", "B", "C")
        await _settle()
        gc.collect()

    assert orders.started == ["A"]
    assert [str(w.message) for w in caught if "never awaited" in str(w.message)] == []


async def test_coupure_du_broker_sans_stop_garde_la_file(running):
    bridge, orders = running
    _receive(bridge, 101, "A")
    _receive(bridge, 101, "B")
    await _settle()

    bridge._on_disconnect(None, None, 1)
    await _settle()
    assert bridge.state == "reconnecting"
    bridge._on_connect(MagicMock(subscribe=MagicMock(return_value=(0, 1))), None, {}, 0)
    orders.release("A", "B")
    await _settle()

    assert orders.started == ["A", "B"]
    assert orders.finished == ["A", "B"]


async def test_arret_sans_ordre_en_file_ne_journalise_rien(running, caplog):
    bridge, _orders = running
    with caplog.at_level(logging.INFO, logger=LOGGER_NAME):
        await bridge.stop()
    assert not any("abandoned" in r.getMessage() for r in caplog.records)
