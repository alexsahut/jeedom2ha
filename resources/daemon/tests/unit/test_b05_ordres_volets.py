"""B-05 — un volet n'annonce que les ordres qu'il sait exécuter, et exécute tous ceux qu'il annonce.

Défaut : un volet BSO seul ou à curseur seul annonce Ouvrir / Fermer, puis les refuse
(``missing_action_command``) ; sans ``FLAP_STOP``, ``payload_stop`` est omis et Home Assistant
affiche Stop par défaut, que le démon refuse aussi.

Règles : ``FLAP_UP`` + ``FLAP_DOWN`` d'abord, sinon la paire BSO complète, jamais mélangées ;
paire incomplète avec curseur : seul le bouton dont la commande existe ; curseur seul : ni Ouvrir
ni Fermer. Un ordre indisponible est annoncé à ``null`` (l'omettre rend le défaut de HA).

Identifiants et noms synthétiques uniquement (CC-48).
"""
from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import pytest

from discovery.publisher import DiscoveryPublisher
from mapping.registry import MapperRegistry
from models.ha_side import capabilities_from_payload
from models.mapping import PublicationDecision
from models.topology import JeedomCmd, JeedomEqLogic, JeedomObject, TopologySnapshot
from sync.command import CommandSynchronizer

EQ_ID = 7050

# Type générique -> (id de commande, type, sous-type).
_CMDS = {
    "FLAP_UP": (70501, "action", "other"),
    "FLAP_DOWN": (70502, "action", "other"),
    "FLAP_STOP": (70503, "action", "other"),
    "FLAP_SLIDER": (70504, "action", "slider"),
    "FLAP_STATE": (70505, "info", "numeric"),
    "FLAP_BSO_UP": (70506, "action", "other"),
    "FLAP_BSO_DOWN": (70507, "action", "other"),
    "FLAP_BSO_STATE": (70508, "info", "numeric"),
    "GB_OPEN": (70511, "action", "other"),
    "GB_CLOSE": (70512, "action", "other"),
    "GB_TOGGLE": (70513, "action", "other"),
    "BARRIER_STATE": (70514, "info", "numeric"),
    "GARAGE_STATE": (70515, "info", "numeric"),
}

# Champ de discovery -> valeur prise par HA (2026.9.4) quand le champ est absent.
_HA_DEFAULTS = {"payload_open": "OPEN", "payload_close": "CLOSE", "payload_stop": "STOP"}

# (types génériques présents, commande attendue pour Ouvrir, Fermer, Stop ; None = non annoncé)
_COMBINAISONS = [
    ("FLAP_UP FLAP_DOWN FLAP_STATE", "FLAP_UP", "FLAP_DOWN", None),
    ("FLAP_UP FLAP_DOWN FLAP_STOP FLAP_STATE", "FLAP_UP", "FLAP_DOWN", "FLAP_STOP"),
    ("FLAP_SLIDER", None, None, None),
    ("FLAP_SLIDER FLAP_STATE", None, None, None),
    ("FLAP_SLIDER FLAP_STOP", None, None, "FLAP_STOP"),
    ("FLAP_BSO_UP FLAP_BSO_DOWN", "FLAP_BSO_UP", "FLAP_BSO_DOWN", None),
    ("FLAP_BSO_UP FLAP_BSO_DOWN FLAP_BSO_STATE", "FLAP_BSO_UP", "FLAP_BSO_DOWN", None),
    ("FLAP_BSO_UP FLAP_BSO_DOWN FLAP_SLIDER", "FLAP_BSO_UP", "FLAP_BSO_DOWN", None),
    ("FLAP_BSO_UP FLAP_BSO_DOWN FLAP_STOP", "FLAP_BSO_UP", "FLAP_BSO_DOWN", "FLAP_STOP"),
    ("FLAP_UP FLAP_BSO_UP FLAP_BSO_DOWN", "FLAP_BSO_UP", "FLAP_BSO_DOWN", None),
    ("FLAP_UP FLAP_SLIDER", "FLAP_UP", None, None),
    ("FLAP_DOWN FLAP_SLIDER", None, "FLAP_DOWN", None),
    ("FLAP_BSO_UP FLAP_SLIDER", "FLAP_BSO_UP", None, None),
]
_TYPES = [case[0] for case in _COMBINAISONS]


def _map(types):
    cmds = [
        JeedomCmd(id=_CMDS[gt][0], name=f"Cmd {_CMDS[gt][0]}", generic_type=gt,
                  type=_CMDS[gt][1], sub_type=_CMDS[gt][2])
        for gt in types.split()
    ]
    eq = JeedomEqLogic(id=EQ_ID, name=f"Equipement {EQ_ID}", object_id=1,
                       eq_type_name="virtual", cmds=cmds)
    snapshot = TopologySnapshot(
        timestamp="2026-12-24T00:00:00+00:00",
        objects={1: JeedomObject(id=1, name="Exterieur")},
        eq_logics={EQ_ID: eq},
    )
    mapping = MapperRegistry().map(eq, snapshot)
    assert mapping.ha_entity_type == "cover"
    return mapping, DiscoveryPublisher(MagicMock()).build_discovery_payload(mapping, snapshot)


def _annonces(payload):
    """Ordres que HA propose : un champ absent vaut le défaut de HA, ``null`` retire le bouton."""
    return {key: payload.get(key, default) for key, default in _HA_DEFAULTS.items()}


async def _ordre(mapping, order, topic="set"):
    """Envoie un ordre HA par le chemin complet ; renvoie l'appel Jeedom (id, options) ou None."""
    decision = PublicationDecision(
        should_publish=True, reason="sure", mapping_result=mapping,
        state_topic=f"jeedom2ha/{EQ_ID}/state", active_or_alive=True, discovery_published=True,
    )
    mapping.publication_decision_ref = decision
    bridge = MagicMock()
    bridge.is_connected = True
    bridge.publish_message.return_value = True
    sync = CommandSynchronizer(app={"publications": {mapping.ha_unique_id: decision}},
                               mqtt_bridge=bridge,
                               jeedom_api_endpoint="http://127.0.0.1/core/api/jeeApi.php",
                               jeedom_core_apikey="core-apikey")
    sync._execute_exec_cmd = AsyncMock(return_value=True)
    accepted = await sync.handle_command_message(f"jeedom2ha/{EQ_ID}/{topic}", order)
    if not accepted:
        sync._execute_exec_cmd.assert_not_awaited()
        return None
    sync._execute_exec_cmd.assert_awaited_once()
    return sync._execute_exec_cmd.await_args.args


# --- la règle : bouton annoncé = ordre traduit, dans les deux sens --------------------

@pytest.mark.parametrize("types", _TYPES)
async def test_bouton_annonce_equivaut_a_ordre_traduit(types):
    mapping, payload = _map(types)
    annonces = _annonces(payload)
    annonce = {key: value is not None for key, value in annonces.items()}
    traduit = {key: await _ordre(mapping, annonces[key] or default) is not None
               for key, default in _HA_DEFAULTS.items()}
    assert annonce == traduit


@pytest.mark.parametrize("types,ouvrir,fermer,stop", _COMBINAISONS, ids=_TYPES)
async def test_chaque_ordre_appelle_la_bonne_commande(types, ouvrir, fermer, stop):
    mapping, payload = _map(types)
    attendus = {"payload_open": ouvrir, "payload_close": fermer, "payload_stop": stop}
    assert _annonces(payload) == {
        key: _HA_DEFAULTS[key] if gt else None for key, gt in attendus.items()}
    appels = {key: await _ordre(mapping, _HA_DEFAULTS[key]) for key in attendus}
    assert appels == {key: (_CMDS[gt][0], {}) if gt else None for key, gt in attendus.items()}


# --- non-régression (verts avant et après la correction) -----------------------------

@pytest.mark.parametrize("types", [t for t in _TYPES if "FLAP_SLIDER" in t.split()])
@pytest.mark.parametrize("position", ["0", "50", "100"])
async def test_la_position_du_curseur_reste_inchangee(types, position):
    mapping, payload = _map(types)
    assert payload["set_position_topic"] == f"jeedom2ha/{EQ_ID}/position/set"
    assert payload["position_topic"] == f"jeedom2ha/{EQ_ID}/position"
    assert (payload["position_open"], payload["position_closed"]) == (100, 0)
    assert await _ordre(mapping, position, topic="position/set") == (
        _CMDS["FLAP_SLIDER"][0], {"slider": position})


@pytest.mark.parametrize("types,device_class", [
    ("GB_OPEN GB_CLOSE BARRIER_STATE", "gate"),
    ("GB_TOGGLE BARRIER_STATE", "gate"),
    ("GB_TOGGLE GARAGE_STATE", "garage"),
])
def test_portails_et_garages_gardent_leurs_boutons(types, device_class):
    _mapping, payload = _map(types)
    assert payload["device_class"] == device_class
    assert _annonces(payload) == {
        "payload_open": "OPEN", "payload_close": "CLOSE", "payload_stop": None}


# --- écran (models/ha_side.py) : jamais un bouton que Home Assistant n'a plus --------

@pytest.mark.parametrize("types,ouvrir,fermer,stop", _COMBINAISONS, ids=_TYPES)
def test_l_ecran_ne_dit_que_les_boutons_annonces(types, ouvrir, fermer, stop):
    _mapping, payload = _map(types)
    capacites = capabilities_from_payload("cover", payload)
    # « Ouvrir / fermer » est une seule capacité : elle demande les deux boutons.
    assert ("open_close" in capacites) == (ouvrir is not None and fermer is not None)
    assert ("stop" in capacites) == (stop is not None)
    assert ("position" in capacites) == ("FLAP_SLIDER" in types.split())


def test_l_ecran_garde_ouvrir_fermer_d_un_portail():
    _mapping, payload = _map("GB_TOGGLE BARRIER_STATE")
    assert "open_close" in capabilities_from_payload("cover", payload)
