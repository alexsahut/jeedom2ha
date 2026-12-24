"""publisher.py — MQTT Discovery publisher for Home Assistant.

Story 2.2: Publishes light entity discovery payloads to the MQTT broker.
Story 2.3: Extended for cover entity discovery payloads.
Story 2.4: Extended for switch entity discovery payloads.
Story 9.1: Extended for sensor entity discovery payloads.
Story 9.2: Extended for binary_sensor entity discovery payloads.
Story 9.3: Extended for button entity discovery payloads.
Uses single-component discovery (homeassistant/{entity_type}/...).
"""
import json
import logging
import re
from typing import List, Optional, Set

from models.availability import (
    AVAILABILITY_OFFLINE,
    AVAILABILITY_ONLINE,
    BRIDGE_AVAILABILITY_TOPIC,
    availability_from_snapshot,
    build_discovery_availability_fields,
    build_scenario_availability_topic,
    scenario_entity_availability,
)
from models.mapping import MappingResult
from models.topology import TopologySnapshot
from sync.readback import (
    CHANNEL_BRIGHTNESS,
    CHANNEL_STATE,
    has_reliable_channel,
)
from sync.readback import barrier_mode  # Story 24.7 (M1)
from sync.alarm_code import alarm_code_configured  # FR49 (CC-64)
from mapping.alarm_control_panel import alarm_supported_features  # FR49 (CC-64)
from mapping.cover import cover_motion_commands  # B-05
from mapping.climate import (  # Story 24.15
    CHANNEL_ACTION,
    CHANNEL_CURRENT_TEMPERATURE,
    CHANNEL_MODE,
    CHANNEL_PRESET,
    CHANNEL_SETPOINT,
    COMMAND_CHANNEL_MODE,
    COMMAND_CHANNEL_PRESET,
    COMMAND_CHANNEL_TEMPERATURE,
    SETPOINT_STEP,
    climate_command_topic,
    climate_state_topic,
)

_LOGGER = logging.getLogger(__name__)

_SW_VERSION = "0.2.0"

# Story 22.4 — appareil du pont, cible du ``via_device`` de chaque appareil publié.
BRIDGE_DEVICE_ID = "jeedom2ha_bridge"
BRIDGE_DEVICE_NAME = "Jeedom (jeedom2ha)"
BRIDGE_DEVICE_MANUFACTURER = "jeedom2ha"
BRIDGE_DEVICE_MODEL = "Pont Jeedom → Home Assistant"
BRIDGE_STATUS_UNIQUE_ID = "jeedom2ha_bridge_status"
BRIDGE_STATUS_NAME = "État du pont"
# Valeur sentinelle de main._read_plugin_version quand la version est illisible.
_UNKNOWN_PLUGIN_VERSION = "inconnu"


class DiscoveryPublisher:
    """Publishes MQTT Discovery payloads for Home Assistant.

    Uses the MqttBridge for MQTT operations.
    """

    def __init__(self, mqtt_bridge, topic_prefix: str = "homeassistant"):
        """Initialize DiscoveryPublisher.

        Args:
            mqtt_bridge: MqttBridge instance (from transport/mqtt_client.py).
            topic_prefix: MQTT discovery prefix (default: "homeassistant").
        """
        self._mqtt_bridge = mqtt_bridge
        self._topic_prefix = topic_prefix

    async def publish_light(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a light discovery config to MQTT.

        Args:
            mapping: MappingResult with capabilities and confidence.
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="light")
        payload = self._build_light_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing light config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish light config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_cover(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a cover discovery config to MQTT.

        Args:
            mapping: MappingResult with CoverCapabilities and confidence.
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="cover")
        payload = self._build_cover_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing cover config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish cover config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_switch(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a switch discovery config to MQTT.

        Args:
            mapping: MappingResult with SwitchCapabilities and confidence.
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        reason_details = mapping.reason_details or {}
        _nid = reason_details.get("node_id")
        node_id = _nid if isinstance(_nid, str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="switch", node_id=node_id)
        payload = self._build_switch_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing switch config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish switch config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_sensor(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a sensor discovery config to MQTT.

        Args:
            mapping: MappingResult with SensorCapabilities and reason_details (device_class, unit_of_measurement).
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        reason_details = mapping.reason_details or {}
        node_id = reason_details.get("node_id") if isinstance(reason_details.get("node_id"), str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="sensor", node_id=node_id)
        payload = self._build_sensor_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing sensor config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish sensor config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_binary_sensor(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a binary_sensor discovery config to MQTT.

        Args:
            mapping: MappingResult with SensorCapabilities and reason_details (device_class).
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        reason_details = mapping.reason_details or {}
        _nid = reason_details.get("node_id")
        node_id = _nid if isinstance(_nid, str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="binary_sensor", node_id=node_id)
        payload = self._build_binary_sensor_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing binary_sensor config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish binary_sensor config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_button(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a button discovery config to MQTT.

        Args:
            mapping: MappingResult with SwitchCapabilities and reason_details (command_topic).
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        reason_details = mapping.reason_details or {}
        node_id = reason_details.get("node_id") if isinstance(reason_details.get("node_id"), str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="button", node_id=node_id)
        payload = self._build_button_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing button config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish button config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_climate(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a climate discovery config to MQTT.

        Args:
            mapping: MappingResult with ClimateCapabilities and reason_details.
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="climate")
        payload = self._build_climate_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing climate config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish climate config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_alarm_control_panel(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish an alarm_control_panel discovery config to MQTT.

        Args:
            mapping: MappingResult with AlarmCapabilities and reason_details.
            snapshot: TopologySnapshot to extract device info.

        Returns:
            True if publish succeeded, False otherwise.
        """
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="alarm_control_panel")
        payload = self._build_alarm_control_panel_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing alarm_control_panel config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish alarm_control_panel config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_valve(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a valve discovery config to MQTT (Story 24.8).

        One topic per valve (node-scoped by its STATE command): an equipment may carry
        several valves (zones, D2) next to its other entities.
        """
        reason_details = mapping.reason_details or {}
        _nid = reason_details.get("node_id")
        node_id = _nid if isinstance(_nid, str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="valve", node_id=node_id)
        payload = self._build_valve_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing valve config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish valve config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_lock(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a lock discovery config to MQTT (Story 24.9).

        Node-scoped topic (by its ``LOCK_STATE`` command), like a valve: the lock replaces
        the previous entities that used its commands, the others keep their topics.
        """
        reason_details = mapping.reason_details or {}
        _nid = reason_details.get("node_id")
        node_id = _nid if isinstance(_nid, str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="lock", node_id=node_id)
        payload = self._build_lock_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing lock config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish lock config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def publish_select(self, mapping: MappingResult, snapshot: TopologySnapshot) -> bool:
        """Publish a select discovery config to MQTT (story/select-mode).

        Node-scoped topic (by its state info command), like a secondary sensor: the select is
        ADDED next to the entities of the equipment, it never takes over one of their topics.
        """
        reason_details = mapping.reason_details or {}
        _nid = reason_details.get("node_id")
        node_id = _nid if isinstance(_nid, str) else None
        topic = self._build_topic(mapping.jeedom_eq_id, entity_type="select", node_id=node_id)
        payload = self._build_select_payload(mapping, snapshot)
        payload_json = json.dumps(payload, ensure_ascii=False)

        _LOGGER.info(
            "[DISCOVERY] Publishing select config: topic=%s eq_id=%d name='%s' confidence=%s",
            topic, mapping.jeedom_eq_id, mapping.ha_name, mapping.confidence,
        )
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)

        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error(
                "[DISCOVERY] Failed to publish select config for eq_id=%d (bridge unavailable)",
                mapping.jeedom_eq_id,
            )
        return ok

    async def unpublish(self, ha_unique_id: str) -> bool:
        """Remove a discovery config by publishing empty payload with retain.

        Args:
            ha_unique_id: The unique ID to derive the topic from.
                          Formats: jeedom2ha_eq_{id} (eqLogic) or jeedom2ha_scenario_{id} (scenario).

        Returns:
            True if unpublish succeeded, False otherwise.
        """
        # Scenario unique_ids use their full id as node_id (e.g. jeedom2ha_scenario_20).
        if ha_unique_id.startswith("jeedom2ha_scenario_"):
            topic = self._build_topic(0, entity_type="button", node_id=ha_unique_id)
            _LOGGER.info("[DISCOVERY] Unpublishing scenario: topic=%s", topic)
            ok = self._mqtt_bridge.publish_message(topic, "", qos=1, retain=True)
            # Story 24.14 (D1 A) — vider aussi la disponibilité retenue du scénario (aucun orphelin).
            ok = self._clear_scenario_availability(ha_unique_id) and ok
            if not ok:
                _LOGGER.error("[DISCOVERY] Failed to unpublish scenario %s (bridge unavailable)", ha_unique_id)
            return ok

        # Legacy eqLogic path: extract integer eq_id from jeedom2ha_eq_{id} or jeedom2ha_{id}.
        try:
            eq_id = int(ha_unique_id.split("_")[-1])
        except (ValueError, IndexError):
            _LOGGER.error("[DISCOVERY] Cannot parse eq_id from unique_id: %s", ha_unique_id)
            return False

        return await self.unpublish_by_eq_id(eq_id)

    async def unpublish_by_eq_id(
        self,
        eq_id: int,
        entity_type: str = "light",
        node_ids: Optional[list] = None,
    ) -> bool:
        """Remove discovery config(s) for an eqLogic (robust, avoids parsing string ID).

        Story 11.1.bis — dépublication exhaustive multi-sensor : si ``node_ids`` est
        fourni (non vide), efface un topic node-scoped par node_id
        (``homeassistant/<type>/<node_id>/config``) — primaire + secondaires. Sinon,
        comportement mono-entité historique inchangé (un seul topic eq-level effacé).

        Honnêteté : tous les topics sont tentés ; un seul échec fait renvoyer False
        (pas de faux succès, pas d'arrêt prématuré qui laisserait des fantômes).

        Story 11.2 — un élément de ``node_ids`` peut être un tuple/liste
        ``(entity_type, node_id)`` (cas multi-domaine hétérogène) ; il porte alors son
        propre domaine et ignore l'``entity_type`` global de l'appel. Les éléments
        chaîne conservent le comportement homogène historique.
        """
        if node_ids:
            topics = []
            for entry in node_ids:
                if isinstance(entry, (tuple, list)) and len(entry) == 2:
                    entry_type, entry_nid = entry
                    topics.append(
                        self._build_topic(eq_id, entity_type=str(entry_type), node_id=str(entry_nid))
                    )
                else:
                    topics.append(self._build_topic(eq_id, entity_type=entity_type, node_id=entry))
        else:
            topics = [self._build_topic(eq_id, entity_type=entity_type)]

        all_ok = True
        for topic in topics:
            _LOGGER.info("[DISCOVERY] Unpublishing: topic=%s", topic)
            ok = self._mqtt_bridge.publish_message(topic, "", qos=1, retain=True)
            if not ok:
                all_ok = False
                _LOGGER.error("[DISCOVERY] Failed to unpublish %s (bridge unavailable)", topic)
        return all_ok

    async def purge_orphan_scenario_buttons(
        self, active_scenario_ids: Set[int], already_unpublished: Optional[Set[int]] = None
    ) -> List[int]:
        """Empty retained scenario button configs that are not active (Story 21.1, Q2b C).

        The broker is the source of truth: read the retained button topics and keep only
        those matching the strict pattern ``<prefix>/button/jeedom2ha_scenario_<int>/config``;
        empty those whose id is not an active scenario of the snapshot. Nothing outside that
        pattern is ever touched, and only what was actually read is emptied.
        Returns the sorted ids emptied (empty when the collection is unavailable, empty or fails).

        Story 24.14 (D1 A): the caller passes every readable scenario id (active or not) as
        ``active_scenario_ids``, so only the buttons of scenarios deleted from Jeedom are
        emptied, together with their retained availability topic.
        """
        # Revue P2 (4e passe) — vrai seulement si la collecte a pu se faire et que chaque vidage a
        # réussi ; lu par la synchro, qui ne valide alors pas l'empreinte (nouvel essai au pas suivant).
        self.scenario_purge_complete = True
        collect = getattr(self._mqtt_bridge, "collect_retained_topics", None)
        if collect is None:
            return []
        try:
            # MQTT forbids a partial-level wildcard (`jeedom2ha_scenario_+`): read every
            # button config and keep only the strict scenario pattern below.
            retained = await collect(f"{self._topic_prefix}/button/+/config")
        except Exception:
            _LOGGER.exception("[SCENARIO] Retained topics collection failed, no purge")
            self.scenario_purge_complete = False
            return []
        if not isinstance(retained, list):
            _LOGGER.info("[SCENARIO] Retained topics collection unavailable, no purge")
            self.scenario_purge_complete = False
            return []
        pattern = re.compile(
            rf"{re.escape(self._topic_prefix)}/button/(jeedom2ha_scenario_([0-9]+))/config"
        )
        skip = already_unpublished or set()
        candidates = []
        for topic in retained:
            match = pattern.fullmatch(topic) if isinstance(topic, str) else None
            if match:
                candidates.append((match.group(1), int(match.group(2))))
        _LOGGER.info(
            "[SCENARIO] Retained button topics collected: %d (%d scenario button(s))",
            len(retained), len(candidates),
        )
        purged: List[int] = []
        for node_id, scenario_id in candidates:
            if scenario_id in active_scenario_ids or scenario_id in skip:
                continue
            if await self.unpublish(node_id):
                purged.append(scenario_id)
            else:
                self.scenario_purge_complete = False
        return sorted(set(purged))

    def _clear_scenario_availability(self, ha_unique_id: str) -> bool:
        """Story 24.14 (D1 A) — vide le topic retenu de disponibilité d'un scénario retiré."""
        try:
            scenario_id = int(ha_unique_id[len("jeedom2ha_scenario_"):])
        except ValueError:
            return True  # aucun topic de disponibilité dérivable : rien à vider
        topic = build_scenario_availability_topic(scenario_id)
        return bool(self._mqtt_bridge.publish_message(topic, "", qos=1, retain=True))

    def scenario_availability_topic(self, scenario_id: int) -> str:
        """Story 24.14 (D1 A) — topic retenu de disponibilité du bouton d'un scénario."""
        return build_scenario_availability_topic(scenario_id)

    def bridge_topic(self) -> str:
        """Story 22.4 — topic de découverte de l'entité « État du pont »."""
        return f"{self._topic_prefix}/binary_sensor/{BRIDGE_DEVICE_ID}/config"

    @staticmethod
    def build_bridge_payload(plugin_version: Optional[str] = None) -> dict:
        """Story 22.4 — charge de découverte du pont (fonction pure).

        Publie l'appareil ``jeedom2ha_bridge`` que référence le ``via_device`` de chaque
        appareil, avec un ``binary_sensor`` de connectivité lu sur le topic de
        disponibilité du pont. Pas d'``availability_topic`` : l'entité reste lisible
        (« Déconnecté ») quand le pont est hors ligne. Aucune valeur de broker (CC-48).
        ``sw_version`` est omis si la version du plugin est inconnue.
        """
        device = {
            "identifiers": [BRIDGE_DEVICE_ID],
            "name": BRIDGE_DEVICE_NAME,
            "manufacturer": BRIDGE_DEVICE_MANUFACTURER,
            "model": BRIDGE_DEVICE_MODEL,
        }
        version = str(plugin_version or "").strip()
        if version and version != _UNKNOWN_PLUGIN_VERSION:
            device["sw_version"] = version

        payload = {
            "name": BRIDGE_STATUS_NAME,
            "unique_id": BRIDGE_STATUS_UNIQUE_ID,
            "object_id": BRIDGE_STATUS_UNIQUE_ID,
            "state_topic": BRIDGE_AVAILABILITY_TOPIC,
            "payload_on": AVAILABILITY_ONLINE,
            "payload_off": AVAILABILITY_OFFLINE,
            "device_class": "connectivity",
            "platform": "mqtt",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        DiscoveryPublisher._add_default_entity_id(payload, "binary_sensor")
        return payload

    async def publish_bridge(self, plugin_version: Optional[str] = None) -> bool:
        """Story 22.4 — publie (retenu) la découverte de l'appareil du pont.

        Le pont n'est pas un équipement : il n'entre ni dans ``publications`` ni dans
        les compteurs, et aucune dépublication par équipement ou par pièce ne vise son topic.
        """
        topic = self.bridge_topic()
        payload_json = json.dumps(self.build_bridge_payload(plugin_version), ensure_ascii=False)
        _LOGGER.info("[DISCOVERY] Publishing bridge device config: topic=%s", topic)
        _LOGGER.debug("[DISCOVERY] Payload: %s", payload_json)
        ok = self._mqtt_bridge.publish_message(topic, payload_json, qos=1, retain=True)
        if not ok:
            _LOGGER.error("[DISCOVERY] Failed to publish bridge device config (bridge unavailable)")
        return ok

    def build_discovery_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> Optional[dict]:
        """Story 24.2 — payload de découverte d'un mapping, sans publication (fonction pure).

        Même constructeur que `publish_*` : l'export de décision lit `unique_id` et
        `default_entity_id` dans le payload réel (AC6), jamais dans une seconde formule.
        None si le type HA n'a pas de constructeur.
        """
        builder = getattr(self, f"_build_{mapping.ha_entity_type}_payload", None)
        if builder is None:
            return None
        return builder(mapping, snapshot)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_topic(self, eq_id: int, entity_type: str = "light", node_id: Optional[str] = None) -> str:
        """Build the MQTT discovery topic for an entity."""
        path_part = node_id if node_id else f"jeedom2ha_{eq_id}"
        return f"{self._topic_prefix}/{entity_type}/{path_part}/config"

    @staticmethod
    def _add_default_entity_id(payload: dict, domain: str) -> None:
        """Story 22.1 (Q7 B) — ``entity_id`` technique stable des entités créées/recréées.

        ``default_entity_id`` = ``<domaine>.<object_id>`` avec exactement l'``object_id``
        déjà présent dans le payload (HA 2026.9.4 n'applique plus ``object_id``). Doit
        être complet (domaine compris). HA ne l'utilise qu'à la création de l'entité.
        """
        payload["default_entity_id"] = f"{domain}.{payload['object_id']}"

    def _build_device_block(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the common device block for discovery payloads."""
        eq_id = mapping.jeedom_eq_id
        reason_details = mapping.reason_details or {}
        source_kind = reason_details.get("source_kind", "eqlogic")
        # Story 21.1 (C8) — un scénario n'est pas un équipement : l'id de scénario ne doit
        # jamais résoudre un eqLogic homonyme (fabricant/modèle neutres).
        eq = None if source_kind == "scenario" else snapshot.eq_logics.get(eq_id)
        eq_type_name = eq.eq_type_name if eq else ""
        manufacturer = f"Jeedom ({eq_type_name})" if eq_type_name else "Jeedom"

        # Scenario buttons use ha_unique_id as device identifier to avoid collision
        # with eqLogics that may share the same integer id (Story 10.1).
        device_id = mapping.ha_unique_id if source_kind == "scenario" else f"jeedom2ha_{eq_id}"

        # Story 22.1 (Q1 A) — un seul nom d'appareil par équipement : le nom Jeedom,
        # identique pour toutes ses entités. Un scénario garde le nom du scénario.
        device_name = eq.name if eq is not None and eq.name else mapping.ha_name

        device = {
            "identifiers": [device_id],
            "name": device_name,
            "manufacturer": manufacturer,
            "model": eq_type_name or "Unknown",
            "via_device": "jeedom2ha_bridge",
        }

        if mapping.suggested_area:
            device["suggested_area"] = mapping.suggested_area

        return device

    @staticmethod
    def _normalize_name(name: object) -> str:
        """Normalise un nom pour la comparaison (espaces repliés, casse ignorée)."""
        return " ".join(str(name or "").split()).casefold()

    @classmethod
    def _entity_name_for_payload(cls, mapping: MappingResult, device: dict):
        """Story 22.3 — nom d'entité publié, ``None`` s'il double le nom de l'appareil.

        HA concatène nom d'appareil et nom d'entité (« X X »). Quand ils sont égaux
        (après normalisation des espaces et de la casse), ``"name": null`` est la
        convention de HA pour que l'entité prenne seulement le nom de l'appareil.
        """
        entity_name = mapping.ha_name
        if cls._normalize_name(entity_name) == cls._normalize_name(device.get("name")):
            return None
        return entity_name

    def _build_availability_fields(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build availability payload fields (bridge-only or bridge+local)."""
        if (mapping.reason_details or {}).get("source_kind") == "scenario":
            # Story 21.1 (C8) — jamais la disponibilité d'un eqLogic homonyme.
            # Story 24.14 (D1 A) — pont + disponibilité propre au scénario (topic `scenario_<id>`),
            # `availability_mode: all` : le bouton d'un scénario inactif est grisé, jamais retiré.
            return build_discovery_availability_fields(scenario_entity_availability(mapping.jeedom_eq_id, True))
        entity_availability = availability_from_snapshot(mapping.jeedom_eq_id, snapshot)
        return build_discovery_availability_fields(entity_availability)

    def _build_light_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a light entity.

        Includes brightness fields only if has_brightness=True.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": f"jeedom2ha_{eq_id}",
            "state_topic": f"jeedom2ha/{eq_id}/state",
            "command_topic": f"jeedom2ha/{eq_id}/set",
            "payload_on": "ON",
            "payload_off": "OFF",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "light")
        payload.update(self._build_availability_fields(mapping, snapshot))
        # Story 23.3 (Q1 b) — ``optimistic: false`` only when a real ON/OFF state is
        # streamed (LIGHT_STATE info); otherwise the assumed state is explicit.
        payload["optimistic"] = not has_reliable_channel("light", mapping, CHANNEL_STATE)

        # Add brightness fields if capability detected.
        # getattr: a type override (D11) may keep non-Light detected capabilities.
        if getattr(mapping.capabilities, "has_brightness", False):
            # Story 23.3 (R1-2) — declared only when a real info command feeds it
            # (LIGHT_BRIGHTNESS, or a numeric LIGHT_STATE); with a binary state only, HA
            # keeps the brightness optimistic instead of waiting for a value nothing sends.
            if has_reliable_channel("light", mapping, CHANNEL_BRIGHTNESS):
                payload["brightness_state_topic"] = f"jeedom2ha/{eq_id}/brightness"
            payload["brightness_command_topic"] = f"jeedom2ha/{eq_id}/brightness/set"
            payload["brightness_scale"] = 100
            payload["supported_color_modes"] = ["brightness"]
            payload["color_mode"] = True

        return payload

    def _build_cover_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a cover entity.

        Includes conditional fields based on capabilities:
        - open / close / stop → payload when its Jeedom command exists, else ``null`` (B-05)
        - position → position_topic, set_position_topic, position_open/closed
        - BSO → device_class = "blind" instead of "shutter"
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        caps = mapping.capabilities

        # Default device_class: shutter (volet roulant) or blind (BSO).
        # getattr: a type override (D11) may keep non-Cover detected capabilities.
        device_class = "blind" if getattr(caps, "is_bso", False) else "shutter"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": f"jeedom2ha_{eq_id}",
            "command_topic": f"jeedom2ha/{eq_id}/set",
            "payload_open": "OPEN",
            "payload_close": "CLOSE",
            "state_topic": f"jeedom2ha/{eq_id}/state",
            "state_open": "open",
            "state_closed": "closed",
            "device_class": device_class,
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "cover")
        payload.update(self._build_availability_fields(mapping, snapshot))
        # Story 23.3 (Q1 b) — ``optimistic: false`` only when a real open/closed state
        # is streamed (FLAP_STATE / FLAP_BSO_STATE info); otherwise it is explicit.
        payload["optimistic"] = not has_reliable_channel("cover", mapping, CHANNEL_STATE)

        # Story 24.7 — portail / garage : classe gate/garage (HA 2026.9.4), états
        # intermédiaires de la convention barrière, et pas d'arrêt (aucun GB_STOP) :
        # ``payload_stop: null`` retire STOP des fonctions (défaut HA : "STOP").
        barrier_class = (mapping.reason_details or {}).get("cover_device_class")
        if barrier_mode(mapping) is not None and barrier_class in ("gate", "garage"):
            payload["device_class"] = barrier_class
            payload["state_opening"] = "opening"
            payload["state_closing"] = "closing"
            payload["state_stopped"] = "stopped"
            if not getattr(caps, "has_stop", False):
                payload["payload_stop"] = None

        # Conditional: Stop
        if getattr(caps, "has_stop", False):
            payload["payload_stop"] = "STOP"

        # B-05 — un bouton de volet n'est annoncé que si son ordre est traduit
        # (sync/command.py) ; ``null`` le retire, un champ omis rend le défaut de HA.
        if any(str(key).startswith("FLAP_") for key in (mapping.commands or {})):
            for order, cmd in cover_motion_commands(mapping.commands).items():
                payload[f"payload_{order.lower()}"] = order if cmd is not None else None

        # Conditional: Position
        if getattr(caps, "has_position", False):
            payload["position_topic"] = f"jeedom2ha/{eq_id}/position"
            payload["set_position_topic"] = f"jeedom2ha/{eq_id}/position/set"
            payload["position_open"] = 100
            payload["position_closed"] = 0

        return payload

    def _build_switch_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a switch entity.

        Includes device_class="outlet" only if capabilities.device_class == "outlet".
        The device_class field is ABSENT (not null) when None — per HA MQTT switch schema.
        No icon field is ever added.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        caps = mapping.capabilities
        reason_details = mapping.reason_details or {}
        object_id = reason_details.get("object_id") or f"jeedom2ha_{eq_id}"
        command_topic = reason_details.get("command_topic") or f"jeedom2ha/{eq_id}/set"
        state_topic = reason_details.get("state_topic") or f"jeedom2ha/{eq_id}/state"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "command_topic": command_topic,
            "payload_on": "ON",
            "payload_off": "OFF",
            "state_topic": state_topic,
            "state_on": "ON",
            "state_off": "OFF",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "switch")
        payload.update(self._build_availability_fields(mapping, snapshot))

        # Story 24.15 (D4 A) — « Verrouillage » d'un thermostat : entité de configuration.
        if reason_details.get("entity_category") == "config":
            payload["entity_category"] = "config"

        # Conditional: device_class — add ONLY if confirmed outlet, NEVER add null or "switch".
        # getattr: a type override (D11) may keep non-Switch detected capabilities.
        if getattr(caps, "device_class", None) == "outlet":
            payload["device_class"] = "outlet"

        return payload

    def _build_valve_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a valve entity (Story 24.8, D4/D5).

        No position (``reports_position: false``): OPEN/CLOSE orders translated by
        ``sync/command.py`` to the trio's ON/OFF actions, open/closed state from its STATE
        info. ``device_class: water`` for IRRIG_* / FAUCET_*, absent for VALVE_*.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        caps = mapping.capabilities
        reason_details = mapping.reason_details or {}
        object_id = reason_details.get("object_id") or f"jeedom2ha_{eq_id}"
        command_topic = reason_details.get("command_topic") or f"jeedom2ha/{eq_id}/set"
        state_topic = reason_details.get("state_topic") or f"jeedom2ha/{eq_id}/state"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "command_topic": command_topic,
            "payload_open": "OPEN",
            "payload_close": "CLOSE",
            "state_topic": state_topic,
            "state_open": "open",
            "state_closed": "closed",
            "reports_position": False,
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "valve")
        payload.update(self._build_availability_fields(mapping, snapshot))
        # Story 23.3 rule (AC3) — ``optimistic: false`` only when the STATE info is streamed.
        payload["optimistic"] = not has_reliable_channel("valve", mapping, CHANNEL_STATE)

        device_class = getattr(caps, "device_class", None)
        if device_class == "water":
            payload["device_class"] = "water"

        return payload

    def _build_lock_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a lock entity (Story 24.9, D2/D4).

        ``LOCK`` / ``UNLOCK`` translated by ``sync/command.py`` to ``LOCK_CLOSE`` /
        ``LOCK_OPEN``; ``LOCKED`` / ``UNLOCKED`` / ``JAMMED`` from the ``LOCK_STATE`` info
        (polarity D1, ``sync.readback.lock_state``). ``optimistic: false`` (a lock always
        has its real state), no ``code_format`` and no ``payload_open`` (no « open the
        door » order). Nothing here touches the Assist exposure (D4).
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        object_id = reason_details.get("object_id") or f"jeedom2ha_{eq_id}"
        command_topic = reason_details.get("command_topic") or f"jeedom2ha/{eq_id}/set"
        state_topic = reason_details.get("state_topic") or f"jeedom2ha/{eq_id}/state"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "command_topic": command_topic,
            "payload_lock": "LOCK",
            "payload_unlock": "UNLOCK",
            "state_topic": state_topic,
            "state_locked": "LOCKED",
            "state_unlocked": "UNLOCKED",
            "state_jammed": "JAMMED",
            "optimistic": False,
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "lock")
        payload.update(self._build_availability_fields(mapping, snapshot))
        return payload

    def _build_select_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a select entity (story/select-mode).

        ``options`` are the exact values written by the Jeedom actions (case kept). The state
        comes from the info command (``sync/state.py``: a value outside the options publishes
        ``None``, i.e. unknown); an option received on ``command_topic`` runs its own action
        (``sync/command.py``). ``optimistic: false``: never an invented state.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        object_id = reason_details.get("object_id") or f"jeedom2ha_{eq_id}"
        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "command_topic": reason_details.get("command_topic") or f"jeedom2ha/{eq_id}/set",
            "state_topic": reason_details.get("state_topic") or f"jeedom2ha/{eq_id}/state",
            "options": list(reason_details.get("options") or getattr(mapping.capabilities, "options", [])),
            "optimistic": False,
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "select")
        payload.update(self._build_availability_fields(mapping, snapshot))
        return payload

    def _build_sensor_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a sensor entity.

        Story 11.1 — supporte un object_id/state_topic distincts par commande
        (multi-sensor) via reason_details. À défaut, comportement mono-sensor
        historique au niveau eqLogic.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        device_class = reason_details.get("device_class")
        unit_of_measurement = reason_details.get("unit_of_measurement")
        state_class = reason_details.get("state_class")
        object_id = reason_details.get("object_id") or f"jeedom2ha_{eq_id}"
        state_topic = reason_details.get("state_topic") or f"jeedom2ha/{eq_id}/state"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "state_topic": state_topic,
            "platform": "mqtt",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "sensor")
        payload.update(self._build_availability_fields(mapping, snapshot))

        if device_class is not None:
            payload["device_class"] = device_class
        if unit_of_measurement is not None:
            payload["unit_of_measurement"] = unit_of_measurement
        if state_class is not None:
            payload["state_class"] = state_class
        if device_class == "enum" and reason_details.get("options"):
            # story/barrier-state-sensor — capteur « État » d'une barrière : ses 5 états (lecture seule).
            payload["options"] = list(reason_details["options"])

        return payload

    def _build_binary_sensor_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a binary_sensor entity.

        Story 11.2 — supporte un object_id/state_topic distincts par commande
        (multi-domaine) via reason_details. À défaut, comportement mono-binaire
        historique au niveau eqLogic.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        device_class = reason_details.get("device_class")
        object_id = reason_details.get("object_id") or f"jeedom2ha_{eq_id}"
        state_topic = reason_details.get("state_topic") or f"jeedom2ha/{eq_id}/state"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "state_topic": state_topic,
            "platform": "mqtt",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "binary_sensor")
        payload.update(self._build_availability_fields(mapping, snapshot))

        if device_class is not None:
            payload["device_class"] = device_class

        return payload

    def _build_climate_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a climate (thermostat) entity.

        Story 24.15 — every topic comes from ``mapping.climate`` (``jeedom2ha/<eq>/<canal>``
        for states, ``jeedom2ha/<eq>/<canal>/set`` for orders) and is declared only when the
        mapper found the Jeedom command that feeds or executes it (AC3: no invented state).
        ``optimistic: false``: a state only comes from Jeedom. Modes ``heat`` / ``off`` (D1 A),
        named modes as ``preset_modes``, bounds of the setpoint order (D3).
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        caps = mapping.capabilities
        has_mode = bool(getattr(caps, "has_mode", False))
        has_off = bool(getattr(caps, "has_off", False)) and has_mode
        preset_modes = list(reason_details.get("preset_modes") or [])
        has_presets = bool(getattr(caps, "has_presets", False)) and has_mode and bool(preset_modes)

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": f"jeedom2ha_{eq_id}",
            "temperature_command_topic": climate_command_topic(eq_id, COMMAND_CHANNEL_TEMPERATURE),
            "modes": ["heat", "off"] if has_off else ["heat"],
            "temp_step": SETPOINT_STEP,
            "precision": 0.1,
            "optimistic": False,
            "platform": "mqtt",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "climate")
        payload.update(self._build_availability_fields(mapping, snapshot))

        if getattr(caps, "has_setpoint_state", False):
            payload["temperature_state_topic"] = climate_state_topic(eq_id, CHANNEL_SETPOINT)
        if getattr(caps, "has_current_temperature", False):
            payload["current_temperature_topic"] = climate_state_topic(eq_id, CHANNEL_CURRENT_TEMPERATURE)
        if has_mode:
            payload["mode_state_topic"] = climate_state_topic(eq_id, CHANNEL_MODE)
        if has_off:
            payload["mode_command_topic"] = climate_command_topic(eq_id, COMMAND_CHANNEL_MODE)
        if has_presets:
            payload["preset_modes"] = preset_modes
            payload["preset_mode_state_topic"] = climate_state_topic(eq_id, CHANNEL_PRESET)
            payload["preset_mode_command_topic"] = climate_command_topic(eq_id, COMMAND_CHANNEL_PRESET)
        if getattr(caps, "has_action", False):
            payload["action_topic"] = climate_state_topic(eq_id, CHANNEL_ACTION)
        min_temp, max_temp = reason_details.get("min_temp"), reason_details.get("max_temp")
        if isinstance(min_temp, (int, float)) and isinstance(max_temp, (int, float)) and min_temp < max_temp:
            payload["min_temp"] = min_temp
            payload["max_temp"] = max_temp
        if reason_details.get("temperature_unit") in ("C", "F"):
            payload["temperature_unit"] = reason_details["temperature_unit"]

        return payload

    def _build_alarm_control_panel_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for an alarm_control_panel entity.

        FR49 (CC-64): the state topic carries the HA state itself (``disarmed``, ``armed_home``,
        ``armed_away``, ``armed_night``, ``pending``, ``triggered``), computed by the daemon
        (``sync.readback.alarm_state``) — no ``value_template``. ``supported_features`` only
        announces the armings that really exist. With a disarm code configured, only its
        presence is published (``REMOTE_CODE``): the code itself never leaves the daemon.
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        features = reason_details.get("supported_features")
        if not isinstance(features, list):
            features = alarm_supported_features(mapping.commands or {})

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": f"jeedom2ha_{eq_id}",
            "state_topic": f"jeedom2ha/{eq_id}/alarm/state",
            "command_topic": f"jeedom2ha/{eq_id}/alarm/set",
            "payload_disarm": "DISARM",
            "payload_arm_home": "ARM_HOME",
            "payload_arm_away": "ARM_AWAY",
            "payload_arm_night": "ARM_NIGHT",
            "supported_features": list(features),
            "platform": "mqtt",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        if alarm_code_configured():
            payload["code"] = "REMOTE_CODE"
            payload["code_disarm_required"] = True
            payload["code_arm_required"] = False
            payload["command_template"] = '{{ {"action": action, "code": code} | tojson }}'
        self._add_default_entity_id(payload, "alarm_control_panel")
        payload.update(self._build_availability_fields(mapping, snapshot))

        return payload

    def _build_button_payload(self, mapping: MappingResult, snapshot: TopologySnapshot) -> dict:
        """Build the MQTT Discovery JSON payload for a button entity.

        No state_topic: button is command-only (no persistent state in HA).
        command_topic uses /cmd (not /set) to distinguish from switch/light actuators.
        Supports node_id override in reason_details for scenario buttons (Story 10.1).
        """
        eq_id = mapping.jeedom_eq_id
        device = self._build_device_block(mapping, snapshot)
        reason_details = mapping.reason_details or {}
        command_topic = reason_details.get("command_topic", f"jeedom2ha/{eq_id}/cmd")
        object_id = reason_details.get("node_id") or f"jeedom2ha_{eq_id}"

        payload = {
            "name": self._entity_name_for_payload(mapping, device),
            "unique_id": mapping.ha_unique_id,
            "object_id": object_id,
            "command_topic": command_topic,
            "platform": "mqtt",
            "device": device,
            "origin": {
                "name": "jeedom2ha",
                "sw_version": _SW_VERSION,
            },
        }
        self._add_default_entity_id(payload, "button")
        payload.update(self._build_availability_fields(mapping, snapshot))

        return payload
