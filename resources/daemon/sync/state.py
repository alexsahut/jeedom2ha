"""Jeedom -> HA runtime state synchronization (Story 12.1 vague 1, Story 12.2 vague 2).

Mirror of ``CommandSynchronizer`` for the reverse direction: an inbound Jeedom
info-command value is published on the MQTT ``state_topic`` already declared at
discovery, so published entities stop showing ``unknown`` in Home Assistant.

Streamed scope:
- vague 1 (Story 12.1): ``sensor`` + ``binary_sensor``.
- vague 2 (Story 12.2): adds the actionable ``switch`` (real on/off readback).
  ``button`` is intentionally excluded: it is command-only and declares no
  ``state_topic`` (discovery/publisher.py), so HA never shows it ``unknown`` and
  there is nothing to stream.

- vague 3 (Story 23.3): adds ``light`` (ON/OFF + brightness) and ``cover``
  (open/closed + position). One entity can be fed by several Jeedom commands
  (light: ``LIGHT_STATE`` + ``LIGHT_BRIGHTNESS``) and one command can feed several
  topics (numeric ``FLAP_STATE`` -> ``state`` + ``position``). Which command feeds
  which topic is defined once in ``sync.readback`` and shared with discovery
  (``optimistic``) and ``CommandSynchronizer``.

``is_active`` reports that a reliable actionable state is streamed, but the
type-scoped ``streams_actionable_type`` is what ``CommandSynchronizer`` must
honor: a streamed type flips to real-state confirmation only when the entity has
a real readback info command (reliability is evaluated per channel); otherwise it
keeps its optimistic / stateless path (no false readback — AC#6).
Story 24.15 adds ``climate``: setpoint, current temperature, mode, preset and action
channels (``sync.readback.climate_readback_commands``).
FR49 (CC-64) adds ``alarm_control_panel``: Statut, Actif, Immédiat and Mode feed the single
``…/alarm/state`` topic; any change of one of them recomputes the HA state with the last
known value of the others (``sync.readback.alarm_state``).
"""

from __future__ import annotations

import logging
import time
import asyncio
import json
import math
import os
import re
from typing import Any, Callable, Dict, List, Mapping, NamedTuple, Optional, Set, Tuple

from models.mapping import MappingResult, PublicationDecision
from sync.readback import (
    BRIGHTNESS_KEYS,
    CHANNEL_BRIGHTNESS,
    CHANNEL_POSITION,
    CHANNEL_STATE,
    STATE_KEYS,
    barrier_state,
    channel_topic,
    is_barrier_state_command,
    readback_commands,
    valve_state,
)
from sync.readback import lock_state  # Story 24.9
from sync.readback import (  # Story 24.15
    CLIMATE_READBACK_KEYS,
    climate_action,
    climate_hvac_mode,
    climate_number,
    climate_preset,
)
from sync.readback import ALARM_INFO_KEYS, alarm_state  # FR49 (CC-64)
from mapping.alarm_control_panel import alarm_mode_labels  # FR49 (CC-64)
from mapping.select import normalize_option_value  # story/select-mode
from mapping.climate import (  # Story 24.15
    CHANNEL_ACTION,
    CHANNEL_CURRENT_TEMPERATURE,
    CHANNEL_MODE,
    CHANNEL_PRESET,
    CHANNEL_SETPOINT,
    CLIMATE_STATE_CHANNELS,
    THERMOSTAT_MODE,
    THERMOSTAT_STATE,
)

_LOGGER = logging.getLogger(__name__)

_VAGUE1_TYPES = ("sensor", "binary_sensor")
# Vague 2 actionable domains streamed with real readback state. ``button`` is NOT
# here: it is stateless in HA (no state_topic). Later waves extend this set (FR49).
_VAGUE2_ACTIONABLE = ("switch",)
# Vague 3 (Story 23.3): light + cover real state (ON/OFF, brightness, open/closed, position).
_VAGUE3_ACTIONABLE = ("light", "cover")
_ACTIONABLE_STREAMED = _VAGUE2_ACTIONABLE + _VAGUE3_ACTIONABLE
_STREAMED_TYPES = _VAGUE1_TYPES + _ACTIONABLE_STREAMED
# Story 24.8: valve open/closed from the STATE of its trio (state entry of 23.3, D4).
_VALVE_ACTIONABLE = ("valve",)
_ACTIONABLE_STREAMED = _ACTIONABLE_STREAMED + _VALVE_ACTIONABLE
_STREAMED_TYPES = _STREAMED_TYPES + _VALVE_ACTIONABLE
# Story 24.9: lock locked/unlocked/jammed from its LOCK_STATE (polarity D1).
_LOCK_ACTIONABLE = ("lock",)
_ACTIONABLE_STREAMED = _ACTIONABLE_STREAMED + _LOCK_ACTIONABLE
_STREAMED_TYPES = _STREAMED_TYPES + _LOCK_ACTIONABLE
# Story 24.15: climate setpoint / temperature / mode / preset / action (D1, D2, D3).
_CLIMATE_ACTIONABLE = ("climate",)
_ACTIONABLE_STREAMED = _ACTIONABLE_STREAMED + _CLIMATE_ACTIONABLE
_STREAMED_TYPES = _STREAMED_TYPES + _CLIMATE_ACTIONABLE
# story/select-mode: select option from its state info (exact value, else ``None`` = unknown).
_SELECT_ACTIONABLE = ("select",)
_ACTIONABLE_STREAMED = _ACTIONABLE_STREAMED + _SELECT_ACTIONABLE
_STREAMED_TYPES = _STREAMED_TYPES + _SELECT_ACTIONABLE
# FR49 (CC-64): alarm_control_panel state from Statut / Actif / Immédiat / Mode.
_ALARM_ACTIONABLE = ("alarm_control_panel",)
# Revue Codex de 12.4 — payload that brings an MQTT alarm_control_panel back to ``unknown``:
# Home Assistant compares the state payload to ``PAYLOAD_NONE = "None"``
# (homeassistant/components/mqtt/const.py) and then sets the alarm state to None
# (homeassistant/components/mqtt/alarm_control_panel.py, ``_state_message_received``); an empty
# payload is ignored, so it cannot be used.
ALARM_UNKNOWN_PAYLOAD = "None"
# Story 12.5 (écart 2) — fenêtre fixe (secondes, depuis le premier événement) pendant laquelle les
# changements des infos d'une alarme sont regroupés avant UNE publication de l'état calculé : à
# l'armement, Actif passe à 1 ~40 ms avant que Mode change, et HA montrait l'ancien mode. 0 = publication
# immédiate (comportement de 12.4). Les autres types ne sont jamais retardés.
ALARM_STATE_COALESCE_S = 0.25
_ACTIONABLE_STREAMED = _ACTIONABLE_STREAMED + _ALARM_ACTIONABLE
_STREAMED_TYPES = _STREAMED_TYPES + _ALARM_ACTIONABLE
# B-03 — pause entre deux équipements de la passe d'états envoyée à la reconnexion du broker.
STATE_REPUBLISH_DELAY_S = 0.05
# Payload that resets a Home Assistant MQTT select to « unknown » (never an invented option).
SELECT_UNKNOWN_PAYLOAD = "None"

# Readback (info) command keys per actionable type — used to pick the state
# command, NOT the action commands (e.g. switch ENERGY_ON/ENERGY_OFF).
# switch carries two readback shapes: ENERGY_STATE (energy switch) and PRESENCE
# (Story 10.7 presence switch). Both must stream, and the set must stay in sync
# with CommandSynchronizer._has_reliable_state, otherwise a presence switch has
# its optimistic publish suppressed while no real state is ever streamed.
# Story 23.3: derived from ``sync.readback`` (single source shared with discovery and
# CommandSynchronizer); ``light`` also lists its brightness info command.
_READBACK_KEYS = {
    "switch": STATE_KEYS["switch"],
    "light": STATE_KEYS["light"] + BRIGHTNESS_KEYS,
    "cover": STATE_KEYS["cover"],
    "valve": STATE_KEYS["valve"],
    "lock": STATE_KEYS["lock"],
    "climate": CLIMATE_READBACK_KEYS,  # Story 24.15
    "alarm_control_panel": tuple(ALARM_INFO_KEYS.values()),  # FR49 (CC-64)
}

# Strict shape of the retained channel topics this module may empty (never anything else).
# Story 24.15: plus the climate channels (setpoint, current_temperature, mode, preset, action).
_CHANNEL_TOPIC_RE = re.compile(
    r"jeedom2ha/\d+/(?:state|brightness|position|setpoint|current_temperature|mode|preset|action)"
)

_RETAINED_CHANNELS_FILENAME = "jeedom2ha_retained_channels.json"
# Registry writes are coalesced: one disk write per window, not one per new topic
# (a first sync of N equipments would otherwise rewrite a growing file ~2N times).
_REGISTRY_SAVE_DELAY_S = 2.0

# Retained channel topics a type may have published; purged when the channel loses its
# readback (Story 23.3, Q7).
_PURGEABLE_CHANNELS = {
    "light": (CHANNEL_STATE, CHANNEL_BRIGHTNESS),
    "cover": (CHANNEL_STATE, CHANNEL_POSITION),
    "climate": CLIMATE_STATE_CHANNELS,  # Story 24.15 (AC8)
}

# Types whose value is translated to ON/OFF (vs raw passthrough for sensor).
_ONOFF_TYPES = ("binary_sensor", "switch")

# Jeedom binary info values that mean "on". Anything else is "off".
# Matches the HA MQTT binary_sensor/switch defaults (payload_on=ON / payload_off=OFF),
# which the discovery payload does not override (discovery/publisher.py).
_BINARY_TRUE = {"1", "true", "on", "open", "opened"}
# Explicit "off" values for a cover state: anything unrecognised publishes nothing
# (no value invented).
_BINARY_FALSE = {"0", "false", "off", "closed", "close"}
# Story 24.15 (D4 A) — thermostat lock values (1 = locked = ON); anything else: nothing.
_LOCK_SWITCH_ON = frozenset({"1", "true", "on"})
_LOCK_SWITCH_OFF = frozenset({"0", "false", "off"})


class _Binding(NamedTuple):
    """One ``Jeedom info command -> MQTT topic`` feed of a streamed candidate."""

    channel: str
    cmd: Any
    cmd_id: Optional[int]
    topic: str
    current_value: Any


class StateSynchronizer:
    """Publish inbound Jeedom info values on the discovery-declared state_topic."""

    def __init__(
        self,
        app: Mapping[str, Any],
        mqtt_bridge: Any,
        data_dir: Optional[str] = None,
    ) -> None:
        self._app = app
        self._mqtt_bridge = mqtt_bridge
        # Story 19.5 (AC8) — last (monotonic time, value) seen per (eq_id, cmd_id),
        # recorded for EVERY inbound event regardless of whether it was published or
        # rejected (state_target_not_found), so a click's fresh read never wins over
        # a more recent Jeedom event received while the click was in flight.
        self._pending_click_values: Dict[Tuple[int, int], Tuple[float, Any]] = {}
        # Story 24.19 (relecture de #425) — called on EVERY inbound event, right after it is
        # recorded, with ``(eq_id, cmd_id, monotonic time, value)``: lets a reader capture an
        # event at reception instead of only seeing the last value at its next read.
        self._event_listeners: List[Callable[[int, int, float, Any], None]] = []
        # Story 23.3 (Q7) — retained light/cover channel topics WE published, persisted in
        # ``data_dir`` so they survive a restart without any broker read. A stale one is
        # emptied only if it is in here; no subscription to our own state topics is needed.
        self._retained_channels_path = (
            os.path.join(data_dir, _RETAINED_CHANNELS_FILENAME) if data_dir else None
        )
        self._retained_channel_topics: Set[str] = self._load_retained_channels()
        self._registry_dirty = False
        self._registry_timer: Optional[asyncio.TimerHandle] = None
        # Revue Codex de 12.4 — last payload published per alarm state topic (this run). When the
        # computed state becomes unknown after a state was published, ``ALARM_UNKNOWN_PAYLOAD`` is
        # published (retained) so HA does not stay on a stale ``triggered`` / ``armed_*``.
        self._alarm_published: Dict[str, str] = {}
        # Revue Codex de 12.4 (3e passe) — SINGLE source of truth of the four alarm infos (Actif,
        # Statut, Immédiat, Mode): last known read per (eq_id, cmd_id) -> (monotonic read time,
        # value). Fed by EVERY read: Jeedom event, « Publier » click read, full sync topology
        # (``reconcile_fresh_read``). ``None`` is a value (unreadable info), never an absence.
        # Nothing removes an entry: a newer read replaces it (the sync topology included, for
        # entries older than its read time). Alarm only: the other types keep their behaviour.
        self._alarm_reads: Dict[Tuple[int, int], Tuple[float, Any]] = {}
        # Story 12.5 (écart 2) — publications d'état d'alarme en attente, par topic :
        # (minuteur, eq_id, cmd_id du dernier événement).
        self.alarm_coalesce_s: float = ALARM_STATE_COALESCE_S
        self._alarm_pending: Dict[str, Tuple[asyncio.TimerHandle, int, int]] = {}
        # Revue de 12.5 (M2) — posé par ``flush_pending_states`` (arrêt du démon) : ensuite, un état
        # d'alarme part tout de suite, aucun minuteur n'est plus programmé.
        self._stopping = False
        # B-03 — numéro de la dernière passe d'états lancée : une reconnexion remplace la précédente.
        self._republish_pass = 0

    @property
    def is_active(self) -> bool:
        """Whether reliable runtime state is streamed for at least one ACTIONABLE domain.

        Vague 2 (Story 12.2) streams ``switch`` real state, vague 3 (Story 23.3)
        ``light`` / ``cover``. ``CommandSynchronizer`` must still gate per type via
        ``streams_actionable_type`` and per channel via ``sync.readback`` (an entity
        without a real readback command keeps its optimistic path — AC#6, AC#10).
        """
        return bool(_ACTIONABLE_STREAMED)

    def streams_actionable_type(self, ha_type: Any) -> bool:
        """True only for actionable types this synchronizer actually streams.

        Authoritative scope for ``CommandSynchronizer._has_reliable_state``: a type
        not streamed here must NOT be treated as having reliable runtime state,
        otherwise its optimistic publish would be suppressed while no real state is
        ever produced (regression). Streamed: ``switch``, ``light``, ``cover``.
        """
        return ha_type in _ACTIONABLE_STREAMED

    async def handle_state_message(self, eq_id: Any, cmd_id: Any, value: Any) -> bool:
        """Resolve the state_topic for one (eq_id, cmd_id) and publish ``value``.

        Returns True when a value was published on a discovery-declared state_topic,
        False otherwise (unknown/unpublished entity, out-of-scope type, no usable
        value, or MQTT unavailable). Never reconstructs a topic by hand and never
        publishes for an entity that was not published in discovery (AC#5).

        Story 12.5 (revue M3) : pour une alarme dont l'événement est regroupé (fenêtre
        ``ALARM_STATE_COALESCE_S``), True est rendu par anticipation : la publication part à la
        fin de la fenêtre, où un échec est journalisé en WARNING (``mqtt_publish_failed``). Le
        relais PHP ne lit pas cette réponse.
        """
        try:
            eq_id_int = int(eq_id)
            cmd_id_int = int(cmd_id)
        except (TypeError, ValueError):
            self._log(logging.INFO, eq_id=eq_id, cmd_id=cmd_id,
                      reason_code="invalid_state_identifiers", action="reject_state")
            return False

        # Story 19.5 (AC8) — record BEFORE any other guard: an event rejected below
        # (mqtt unavailable, unresolved target) must still count as "more recent than
        # the click" for `publish_click_states`.
        received_at = time.monotonic()
        self._pending_click_values[(eq_id_int, cmd_id_int)] = (received_at, value)
        self._notify_event_listeners(eq_id_int, cmd_id_int, received_at, value)
        # Revue Codex de 12.4 — an alarm info event feeds the alarm store before any guard too.
        if cmd_id_int in self._alarm_info_ids_of(eq_id_int):
            self._record_alarm_read(eq_id_int, cmd_id_int, value, time.monotonic())

        if not self._mqtt_bridge or not getattr(self._mqtt_bridge, "is_connected", False):
            self._log(logging.INFO, eq_id=eq_id_int, cmd_id=cmd_id_int,
                      reason_code="mqtt_unavailable", action="reject_state")
            return False

        resolved = self._resolve_state_targets(eq_id_int, cmd_id_int)
        if not resolved:
            self._log(logging.INFO, eq_id=eq_id_int, cmd_id=cmd_id_int,
                      reason_code="state_target_not_found", action="reject_state")
            return False

        # Story 23.3 (Q5): one Jeedom command may feed several topics (numeric
        # FLAP_STATE -> state + position). Each topic gets its own translation.
        published = 0
        failed = 0
        for mapping, binding in resolved:
            if self._schedule_alarm_publication(mapping, binding, eq_id_int, cmd_id_int):
                # Story 12.5 — publiée à la fin de la fenêtre, depuis le magasin de l'alarme.
                published += 1
                continue
            payload = self._translate_value(mapping, value, binding.channel, binding.cmd)
            if payload is None and self._alarm_needs_unknown(mapping, binding.topic):
                # Revue Codex de 12.4 — unknown now, a state was published before (or nothing is
                # known of this run): bring HA back to ``unknown`` instead of a stale state.
                payload = ALARM_UNKNOWN_PAYLOAD
            if payload is None:
                self._log(logging.INFO, eq_id=eq_id_int, cmd_id=cmd_id_int,
                          reason_code="empty_state_value", action="skip_state",
                          state_topic=binding.topic)
                continue

            ok = self._mqtt_bridge.publish_message(binding.topic, payload, qos=1, retain=True)
            if not ok:
                failed += 1
                self._log(logging.WARNING, eq_id=eq_id_int, cmd_id=cmd_id_int,
                          reason_code="mqtt_publish_failed", action="publish_state",
                          state_topic=binding.topic)
                continue

            published += 1
            self._remember_retained(binding.topic)
            self._remember_alarm_payload(mapping, binding.topic, payload)
            self._log(logging.INFO, eq_id=eq_id_int, cmd_id=cmd_id_int,
                      reason_code="state_published", action="publish_state",
                      state_topic=binding.topic, ha_type=mapping.ha_entity_type)
        return published > 0 and failed == 0

    def _schedule_alarm_publication(self, mapping: Any, binding: "_Binding", eq_id: int, cmd_id: int) -> bool:
        """Story 12.5 (écart 2) — programme la publication regroupée d'un topic d'alarme.

        Vrai quand le topic est un topic d'alarme et qu'une fenêtre > 0 s'applique : la valeur de
        l'événement est déjà dans le magasin de l'alarme ; une seule publication par fenêtre fixe
        (un événement pendant la fenêtre ne la reporte pas). Faux sinon (publication immédiate).
        """
        if getattr(mapping, "ha_entity_type", None) not in _ALARM_ACTIONABLE:
            return False
        delay = float(self.alarm_coalesce_s or 0)
        if delay <= 0 or self._stopping:
            return False
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            return False
        topic = binding.topic
        pending = self._alarm_pending.get(topic)
        if pending is not None:
            self._alarm_pending[topic] = (pending[0], eq_id, cmd_id)
            return True
        handle = loop.call_later(delay, self._flush_alarm_publication, topic)
        self._alarm_pending[topic] = (handle, eq_id, cmd_id)
        return True

    def _flush_alarm_publication(self, topic: str) -> None:
        """Story 12.5 — publie l'état calculé d'un topic d'alarme (fin de fenêtre ou arrêt).

        Mêmes règles que la publication immédiate : cible relue dans le registre (équipement
        dépublié entre-temps : rien), broker indisponible : INFO ``mqtt_unavailable``, échec :
        WARNING ``mqtt_publish_failed``, retour à ``unknown`` comme en 12.4. Les quatre infos sont
        lues dans le magasin de l'alarme (dernières valeurs connues).
        """
        pending = self._alarm_pending.pop(topic, None)
        if pending is None:
            return
        handle, eq_id, cmd_id = pending
        handle.cancel()
        try:
            self._publish_coalesced_alarm(topic, eq_id, cmd_id)
        except Exception:
            # Revue de 12.5 — appelé par la boucle (minuteur) : un échec n'est jamais silencieux.
            self._log(logging.WARNING, eq_id=eq_id, cmd_id=cmd_id,
                      reason_code="mqtt_publish_failed", action="publish_state", state_topic=topic)

    def _publish_coalesced_alarm(self, topic: str, eq_id: int, cmd_id: int) -> None:
        if not self._mqtt_bridge or not getattr(self._mqtt_bridge, "is_connected", False):
            self._log(logging.INFO, eq_id=eq_id, cmd_id=cmd_id,
                      reason_code="mqtt_unavailable", action="reject_state")
            return
        targets = [
            (mapping, binding) for mapping, binding in self._resolve_state_targets(eq_id, cmd_id)
            if binding.topic == topic and getattr(mapping, "ha_entity_type", None) in _ALARM_ACTIONABLE
        ]
        if not targets:
            self._log(logging.INFO, eq_id=eq_id, cmd_id=cmd_id,
                      reason_code="state_target_not_found", action="reject_state")
            return
        mapping, binding = targets[0]
        payload = self._translate_alarm_value(mapping, None, None, None)
        if payload is None and self._alarm_needs_unknown(mapping, topic):
            payload = ALARM_UNKNOWN_PAYLOAD
        if payload is None:
            self._log(logging.INFO, eq_id=eq_id, cmd_id=cmd_id,
                      reason_code="empty_state_value", action="skip_state", state_topic=topic)
            return
        if not self._mqtt_bridge.publish_message(topic, payload, qos=1, retain=True):
            self._log(logging.WARNING, eq_id=eq_id, cmd_id=cmd_id,
                      reason_code="mqtt_publish_failed", action="publish_state", state_topic=topic)
            return
        self._remember_retained(topic)
        self._remember_alarm_payload(mapping, topic, payload)
        self._log(logging.INFO, eq_id=eq_id, cmd_id=cmd_id,
                  reason_code="state_published", action="publish_state",
                  state_topic=topic, ha_type=mapping.ha_entity_type)

    def flush_pending_states(self) -> None:
        """Story 12.5 — publie tout de suite les états en attente de regroupement (arrêt du démon ; alarme seulement).

        Pose aussi le drapeau d'arrêt (revue M2) : les événements qui arrivent encore publient sans attendre.
        """
        self._stopping = True
        for topic in list(self._alarm_pending):
            self._flush_alarm_publication(topic)

    def republish_last_alarm_state(self, topic: str) -> bool:
        """Story 12.5 — republie (retained) le dernier état publié sur ce topic d'alarme pendant ce run.

        Après un armement refusé : HA garde ou retrouve l'état réel déjà publié, rien n'est recalculé
        ni inventé. Rien de publié pendant ce run : rien n'est fait (faux). Un échec : WARNING.
        """
        payload = self._alarm_published.get(topic)
        if payload is None or not self._mqtt_bridge or not getattr(self._mqtt_bridge, "is_connected", False):
            return False
        if not self._mqtt_bridge.publish_message(topic, payload, qos=1, retain=True):
            self._log(logging.WARNING, eq_id="-", cmd_id="-", reason_code="mqtt_publish_failed",
                      action="republish_state", state_topic=topic)
            return False
        return True

    def _alarm_needs_unknown(self, mapping: Any, topic: str) -> bool:
        """Revue Codex de 12.4 — an alarm whose state became unknown must reset HA to ``unknown``.

        True when the last payload published on ``topic`` during this run is a real state, or
        when nothing was published on it yet during this run (after a restart, the broker may
        still hold a retained state from the previous run). False once ``unknown`` is published.
        """
        if getattr(mapping, "ha_entity_type", None) not in _ALARM_ACTIONABLE:
            return False
        return self._alarm_published.get(topic) != ALARM_UNKNOWN_PAYLOAD

    def _remember_alarm_payload(self, mapping: Any, topic: str, payload: str) -> None:
        if getattr(mapping, "ha_entity_type", None) in _ALARM_ACTIONABLE:
            self._alarm_published[topic] = payload

    def last_event_value(self, eq_id: Any, cmd_id: Any) -> Any:
        """Story 24.7 — last value received from Jeedom for ``(eq_id, cmd_id)``, or None.

        Read-only view of the events recorded by ``handle_state_message`` (every inbound
        event, published or not). Used by ``CommandSynchronizer`` to gate a gate/garage
        toggle on the last known state (D3); never published, never invented.
        """
        try:
            key = (int(eq_id), int(cmd_id))
        except (TypeError, ValueError):
            return None
        pending = self._pending_click_values.get(key)
        return None if pending is None else pending[1]

    def add_event_listener(self, listener: Callable[[int, int, float, Any], None]) -> None:
        """Story 24.19 — register ``listener(eq_id, cmd_id, monotonic time, value)`` (once)."""
        if listener not in self._event_listeners:
            self._event_listeners.append(listener)

    def _notify_event_listeners(self, eq_id: int, cmd_id: int, received_at: float, value: Any) -> None:
        for listener in list(self._event_listeners):
            try:
                listener(eq_id, cmd_id, received_at, value)
            except Exception:
                self._log(logging.WARNING, eq_id=eq_id, cmd_id=cmd_id,
                          reason_code="state_event_listener_failed", action="ignore_listener")

    def last_event(self, eq_id: Any, cmd_id: Any) -> Optional[Tuple[float, Any]]:
        """Story 24.7 — ``(monotonic time, value)`` of the last Jeedom event, or None."""
        try:
            key = (int(eq_id), int(cmd_id))
        except (TypeError, ValueError):
            return None
        return self._pending_click_values.get(key)

    def list_state_targets(self) -> list:
        """Enumerate the published streamed ``(eq_id, cmd_id)`` info commands.

        Streamed = sensor/binary_sensor (vague 1) + switch (vague 2). Authoritative
        source for the PHP listener registration (Story 12.1, R1): only entities
        whose discovery succeeded are returned, so PHP listens on exactly the
        published set (state ⊆ discovery). ``button`` is excluded automatically
        (no state_topic). Each entry carries eq_id, cmd_id, ha_type, state_topic.
        """
        publications = self._app.get("publications", {}) if hasattr(self._app, "get") else {}
        if not isinstance(publications, Mapping):
            return []

        targets: list = []
        seen: set = set()
        for decision in publications.values():
            mapping = getattr(decision, "mapping_result", None)
            if mapping is None:
                continue
            eq_id = getattr(mapping, "jeedom_eq_id", None)
            if eq_id is None:
                continue
            try:
                eq_id_int = int(eq_id)
            except (TypeError, ValueError):
                continue
            for candidate in self._iter_streamed_candidates(mapping):
                # I11: filtered on the candidate's OWN decision, never on the
                # principal's. A secondary published under a refused principal
                # must still stream (and a refused secondary under a published
                # principal must never inherit the principal's publication).
                # P1-bis fix (ClaudeBox review round 2, PR #174): the principal's
                # own decision comes straight from `decision`, never from a
                # possibly-stale mapping.publication_decision_ref (actions no
                # longer repoint it on the "publier" success path).
                cand_decision = (
                    decision
                    if candidate is mapping
                    else (getattr(candidate, "publication_decision_ref", None) or decision)
                )
                if not getattr(cand_decision, "should_publish", False):
                    continue
                if not getattr(cand_decision, "discovery_published", False):
                    continue
                # One entry per distinct Jeedom command (one PHP listener each); the
                # entry's topic is the command's first channel topic (Story 23.3).
                for binding in self._candidate_bindings(candidate, cand_decision, eq_id_int):
                    if binding.cmd_id is None:
                        continue
                    key = (eq_id_int, binding.cmd_id)
                    if key in seen:
                        continue
                    seen.add(key)
                    targets.append({
                        "eq_id": eq_id_int,
                        "cmd_id": binding.cmd_id,
                        "ha_type": candidate.ha_entity_type,
                        "state_topic": binding.topic,
                    })
        return targets

    async def publish_initial_states(
        self, decision: PublicationDecision, read_at: Optional[float] = None,
    ) -> int:
        """Publish the current Jeedom value (snapshot) for a just-published eqLogic.

        AC#2 — at (re)publication of a vague-1 entity, emit its current known value
        right away instead of waiting for the next change, when one is available.
        AC#5 — only entities whose discovery actually succeeded are fed (gated on each
        candidate's ``publication_decision_ref.discovery_published``). Must run AFTER
        discovery so HA does not drop the state. Returns the count published.

        ``read_at``: monotonic time at which Jeedom was read for this topology. An event
        received after it is more recent than the topology value and wins, at the time of
        sending (a full sync lasts seconds). Without it, a stop received during the sync was
        published ``idle`` and then overwritten by the older ``heating``, until the next change.
        """
        def _resolve(eq_id: Any, binding: _Binding) -> Any:
            if read_at is not None and binding.cmd_id is not None:
                event = self._pending_click_values.get((eq_id, binding.cmd_id))
                if event is not None and event[0] > read_at:
                    return event[1]
            return binding.current_value

        published, _failed = await self._publish_initial_states_loop(decision, _resolve)
        return published

    async def publish_click_states(
        self,
        decision: PublicationDecision,
        fresh_values: Mapping[int, Any],
        fresh_since: float,
    ) -> Tuple[int, int]:
        """Publish the state initial with the value read at "Publier" click time.

        Story 19.5. Mirrors ``publish_initial_states`` (same discovery gate, same
        `_translate_value`), but the value source differs:
        - AC8: an event received (published or rejected) for the same (eq_id, cmd_id)
          AFTER ``fresh_since`` wins over the click's value.
        - AC2: otherwise ``fresh_values[cmd_id]`` (the PHP-read click value); NEVER the
          last-sync topology value (`app["topology"]` is never read here).
        - Otherwise no state is published for that candidate (no error, AC2/résiduel AC6).
        Returns (published_count, failed_count) — a failed publish (AC10) is NOT logged
        here as `initial_state_published`, but as a WARNING by the caller-visible count.
        """
        def _resolve(eq_id: Any, binding: _Binding) -> Any:
            if binding.cmd_id is None:
                return None
            pending = self._pending_click_values.get((eq_id, binding.cmd_id))
            if pending is not None and pending[0] > fresh_since:
                return pending[1]
            return fresh_values.get(binding.cmd_id)

        # Story 24.15 (revue Codex) — the click read replaces older stored events (an
        # event stamped ``fresh_since`` never wins over the click value, see ``_resolve``).
        self.reconcile_fresh_read(decision, fresh_since, fresh_values)
        return await self._publish_initial_states_loop(
            decision, _resolve,
            failure_reason_code="initial_state_publish_failed",
            no_value_reason_code="initial_state_no_click_value",
        )

    async def publish_alarm_click_states(self, decision: PublicationDecision) -> Tuple[int, int]:
        """Revue Codex de 12.4 — « Publier » qui n'a lu que des infos d'alarme à null.

        Same counting and logging as ``publish_click_states`` (``initial_state_publish_failed``
        WARNING, failures returned to the caller), restricted to the alarm, values from the alarm
        store (fed by ``record_alarm_click_reads`` just before). Returns (published, failed).
        """
        return await self._publish_initial_states_loop(
            decision,
            lambda eq_id, binding: self._last_known_alarm_value(eq_id, binding.cmd),
            failure_reason_code="initial_state_publish_failed",
            only_types=_ALARM_ACTIONABLE,
        )

    async def republish_known_states(self) -> Tuple[int, int]:
        """B-03 — reconnexion au broker : renvoie (retenu) l'état connu de chaque entité publiée.

        Un état changé dans Jeedom pendant la coupure est rejeté par ``handle_state_message``
        (``mqtt_unavailable``) ; sans cette passe, HA garde l'ancien. Tous les types diffusés sauf
        l'alarme, republiée après sa discovery (Story 12.4). La valeur est la dernière reçue ou lue
        de Jeedom (événement, synchro, « Publier »), relue au moment de l'envoi ; jamais un ordre,
        et rien sans valeur connue. La passe s'arrête si le broker est de nouveau perdu ou si une
        reconnexion plus récente a lancé la sienne. Rend (publiés, échecs).
        """
        self._republish_pass += 1
        current_pass = self._republish_pass
        types = tuple(t for t in _STREAMED_TYPES if t not in _ALARM_ACTIONABLE)
        published = 0
        failed = 0
        for eq_id in list(self._app.get("publications") or {}):
            if current_pass != self._republish_pass or not getattr(self._mqtt_bridge, "is_connected", False):
                _LOGGER.info("[SYNC-STATE] Passe d'états interrompue (nouvelle reconnexion ou broker perdu)")
                break
            decision = (self._app.get("publications") or {}).get(eq_id)
            if decision is None:
                continue  # retiré pendant la passe
            try:
                sent, errors = await self._publish_initial_states_loop(
                    decision,
                    lambda eq, binding: self.last_event_value(eq, binding.cmd_id),
                    failure_reason_code="state_republish_failed",
                    only_types=types,
                )
            except Exception:
                _LOGGER.exception("[SYNC-STATE] eq_id=%s : republication de l'état échouée", eq_id)
                failed += 1
                continue
            published += sent
            failed += errors
            if sent or errors:
                await asyncio.sleep(STATE_REPUBLISH_DELAY_S)
        return published, failed

    async def republish_alarm_states_counted(self, decision: PublicationDecision) -> Tuple[int, int]:
        """Revue Codex de 12.4 — HA birth / broker reconnection: (published, failed).

        Each failed state publication is logged (WARNING ``alarm_state_republish_failed``) and
        counted for the caller, which logs the equipment in error like a failed discovery.
        """
        return await self._publish_initial_states_loop(
            decision,
            lambda eq_id, binding: self._last_known_alarm_value(eq_id, binding.cmd),
            failure_reason_code="alarm_state_republish_failed",
            only_types=_ALARM_ACTIONABLE,
        )

    async def republish_alarm_states(self, decision: PublicationDecision) -> int:
        """FR49 / CC-08 — republish the alarm state at HA birth and broker reconnection.

        Same gate as the initial publication (discovery actually published), restricted to
        ``alarm_control_panel`` candidates; values are the last Jeedom event of each info,
        else its value at the last sync (never invented). Returns the count published.
        """
        published, _failed = await self.republish_alarm_states_counted(decision)
        return published

    def reconcile_fresh_read(
        self,
        decision: PublicationDecision,
        read_at: float,
        values: Optional[Mapping[int, Any]] = None,
    ) -> None:
        """Story 24.15 (revue Codex) — a fresh read of Jeedom replaces older stored events.

        ``read_at`` is the monotonic time of the read (sync request or « Publier » click);
        ``values`` the values read (``cmd_id -> value``), by default the topology values of
        the mapping. For each command of the equipment, a stored event received BEFORE
        ``read_at`` is replaced by the fresh value (or dropped when there is none); an event
        received after the read is kept. Readers of the last known value (climate peer of
        the action, ``heat`` order, barrier direct orders) then get the most recent one.
        """
        mapping = getattr(decision, "mapping_result", None)
        eq_id = getattr(mapping, "jeedom_eq_id", None)
        if mapping is None or eq_id is None:
            return
        try:
            eq_id_int = int(eq_id)
        except (TypeError, ValueError):
            return
        # Revue Codex de 12.4 — the fresh read (sync topology or click) feeds the alarm store.
        self._record_alarm_fresh_read(mapping, eq_id_int, read_at, values)
        for candidate in [mapping, *(getattr(mapping, "additional_mappings", None) or [])]:
            for cmd in (getattr(candidate, "commands", None) or {}).values():
                cmd_id = self._coerce_cmd_id(cmd)
                if cmd_id is None:
                    continue
                if values is not None:
                    if cmd_id not in values:
                        continue
                    value = values.get(cmd_id)
                else:
                    value = getattr(cmd, "current_value", None)
                key = (eq_id_int, cmd_id)
                stored = self._pending_click_values.get(key)
                if stored is not None and stored[0] > read_at:
                    continue
                if value is None:
                    self._pending_click_values.pop(key, None)
                else:
                    self._pending_click_values[key] = (read_at, value)

    def record_alarm_click_reads(
        self,
        decision: PublicationDecision,
        read_at: float,
        values: Optional[Mapping[int, Any]],
        read_null: Any = (),
    ) -> None:
        """Revue Codex de 12.4 — the « Publier » click read of the alarm infos feeds the alarm store.

        Called for every clicked equipment, broker connected or not: ``values`` are the values
        read (``current_values``), ``read_null`` the alarm infos READ at null by the PHP relay
        (``current_values_null``). A command in neither was not read (read deadline reached):
        it keeps its previous read. Alarm only: nothing else is touched.
        """
        mapping = getattr(decision, "mapping_result", None)
        eq_id = getattr(mapping, "jeedom_eq_id", None)
        if mapping is None or eq_id is None:
            return
        try:
            eq_id_int = int(eq_id)
        except (TypeError, ValueError):
            return
        self._record_alarm_fresh_read(mapping, eq_id_int, read_at, values or {}, read_null)

    def _record_alarm_fresh_read(
        self,
        mapping: Any,
        eq_id_int: int,
        read_at: float,
        values: Optional[Mapping[int, Any]],
        read_null: Any = (),
    ) -> None:
        """Feed the alarm store from a fresh read: ``values is None`` = full sync topology.

        ``None`` read is stored as a value. A click that did not read a command leaves it.
        """
        null_ids = set()
        for raw in read_null or ():
            try:
                null_ids.add(int(raw))
            except (TypeError, ValueError):
                continue
        for alarm_cmd in self._alarm_info_cmds(mapping):
            alarm_cmd_id = self._coerce_cmd_id(alarm_cmd)
            if alarm_cmd_id is None:
                continue
            if values is None:
                self._record_alarm_read(eq_id_int, alarm_cmd_id, getattr(alarm_cmd, "current_value", None), read_at)
            elif alarm_cmd_id in values:
                self._record_alarm_read(eq_id_int, alarm_cmd_id, values.get(alarm_cmd_id), read_at)
            elif alarm_cmd_id in null_ids:
                self._record_alarm_read(eq_id_int, alarm_cmd_id, None, read_at)
            # An event received after this read (possibly before the equipment was published,
            # hence not yet recognised as an alarm info) stays the most recent read.
            pending = self._pending_click_values.get((eq_id_int, alarm_cmd_id))
            if pending is not None and pending[0] > read_at:
                self._record_alarm_read(eq_id_int, alarm_cmd_id, pending[1], pending[0])

    async def _publish_initial_states_loop(
        self,
        decision: PublicationDecision,
        value_resolver: Any,
        failure_reason_code: Optional[str] = None,
        no_value_reason_code: Optional[str] = None,
        only_types: Optional[Tuple[str, ...]] = None,
    ) -> Tuple[int, int]:
        """Shared candidate loop for `publish_initial_states` / `publish_click_states`.

        Counts publications AND failures (AC10); logging a failure WARNING only when
        ``failure_reason_code`` is given (the sync path, `publish_initial_states`,
        keeps its exact pre-19.5 behaviour: no failure logging, AC9). A candidate
        without a value is skipped; it is logged at DEBUG only when
        ``no_value_reason_code`` is given (résiduel AC6, click path only).
        """
        mapping = getattr(decision, "mapping_result", None)
        if mapping is None:
            return 0, 0
        if not self._mqtt_bridge or not getattr(self._mqtt_bridge, "is_connected", False):
            return 0, 0

        eq_id = getattr(mapping, "jeedom_eq_id", None)
        published = 0
        failed = 0
        for candidate in self._iter_streamed_candidates(mapping):
            if only_types is not None and getattr(candidate, "ha_entity_type", None) not in only_types:
                continue
            # P1-bis fix (ClaudeBox review round 2, PR #174): see list_state_targets.
            cand_decision = (
                decision
                if candidate is mapping
                else (getattr(candidate, "publication_decision_ref", None) or decision)
            )
            if not getattr(cand_decision, "discovery_published", False):
                continue
            state_topic = self._candidate_state_topic(candidate, cand_decision, eq_id)
            if not state_topic or not str(state_topic).startswith("jeedom2ha/"):
                continue
            # Story 23.3 (Q7): a light/cover channel that lost its readback must not
            # keep a stale retained real state next to the optimistic path.
            failed += self._purge_invalid_retained(candidate, str(state_topic), eq_id)
            # Story 24.15: two commands feed the climate ``action`` topic (state, mode):
            # one publication per topic, the first readable value wins.
            done_topics: Set[str] = set()
            # Revue Codex de 12.4 — alarm topics whose state is unknown at this (re)publication.
            unknown_alarm_topics: List[_Binding] = []
            is_alarm = getattr(candidate, "ha_entity_type", None) in _ALARM_ACTIONABLE
            # Revue Codex de 12.4 — a failed alarm state publication is never silent, the sync path
            # (no failure code: pre-19.5 behaviour of the other types) included.
            fail_code = failure_reason_code or ("alarm_state_publish_failed" if is_alarm else None)
            # Revue Codex de 12.4 — every (re)publication of an alarm (sync, « Publier », HA birth,
            # broker reconnection) reads its four infos from the alarm store, and only from it.
            resolver = (
                (lambda eq, b: self._last_known_alarm_value(eq, b.cmd)) if is_alarm else value_resolver
            )
            for binding in self._candidate_bindings(candidate, cand_decision, eq_id):
                if binding.topic in done_topics:
                    continue
                raw_value = resolver(eq_id, binding)
                if raw_value is None:
                    if no_value_reason_code:
                        self._log(logging.DEBUG, eq_id=eq_id, cmd_id=binding.cmd_id,
                                  reason_code=no_value_reason_code, action="skip_snapshot",
                                  state_topic=binding.topic)
                    if is_alarm:
                        unknown_alarm_topics.append(binding)
                    continue
                payload = self._translate_value(
                    candidate, raw_value, binding.channel, binding.cmd,
                    # Story 24.15: a peer command (climate action) is read from the same source.
                    peer=lambda peer_cmd, _r=resolver: _r(eq_id, self._peer_binding(peer_cmd)),
                )
                if payload is None:
                    if is_alarm:
                        unknown_alarm_topics.append(binding)
                    continue
                if self._mqtt_bridge.publish_message(binding.topic, payload, qos=1, retain=True):
                    published += 1
                    done_topics.add(binding.topic)
                    self._remember_retained(binding.topic)
                    self._remember_alarm_payload(candidate, binding.topic, payload)
                    self._log(logging.INFO, eq_id=eq_id, cmd_id=binding.cmd_id,
                              reason_code="initial_state_published", action="publish_snapshot",
                              state_topic=binding.topic, ha_type=candidate.ha_entity_type)
                else:
                    failed += 1
                    if is_alarm:
                        # Revue Codex de 12.4 — the four alarm infos feed ONE topic with ONE computed
                        # state: one attempt (and at most one failure) per topic and publication.
                        done_topics.add(binding.topic)
                    if fail_code:
                        self._log(logging.WARNING, eq_id=eq_id, cmd_id=binding.cmd_id,
                                  reason_code=fail_code, action="publish_snapshot",
                                  state_topic=binding.topic)
            # Revue Codex de 12.4 — an alarm with no honest state at (re)publication: HA is brought
            # back to ``unknown`` (a retained state of an earlier run or event may still be there).
            for binding in unknown_alarm_topics:
                if binding.topic in done_topics:
                    continue
                done_topics.add(binding.topic)
                if self._mqtt_bridge.publish_message(binding.topic, ALARM_UNKNOWN_PAYLOAD, qos=1, retain=True):
                    published += 1
                    self._remember_retained(binding.topic)
                    self._remember_alarm_payload(candidate, binding.topic, ALARM_UNKNOWN_PAYLOAD)
                    self._log(logging.INFO, eq_id=eq_id, cmd_id=binding.cmd_id,
                              reason_code="alarm_state_unknown_published", action="publish_snapshot",
                              state_topic=binding.topic, ha_type=candidate.ha_entity_type)
                else:
                    failed += 1
                    if fail_code:
                        self._log(logging.WARNING, eq_id=eq_id, cmd_id=binding.cmd_id,
                                  reason_code=fail_code, action="publish_snapshot",
                                  state_topic=binding.topic)
        return published, failed

    def _load_retained_channels(self) -> Set[str]:
        """Restore the retained channel topics published by a previous run (best effort)."""
        path = self._retained_channels_path
        if not path:
            return set()
        try:
            with open(path, encoding="utf-8") as handle:
                raw = json.load(handle)
        except FileNotFoundError:
            return set()
        except (OSError, ValueError):
            _LOGGER.warning("[SYNC-STATE] Retained channel registry unreadable, starting empty")
            return set()
        if not isinstance(raw, list):
            return set()
        return {t for t in raw if isinstance(t, str) and _CHANNEL_TOPIC_RE.fullmatch(t)}

    def _save_retained_channels(self) -> None:
        """Mark the registry dirty and write it once per window (immediately without a loop)."""
        if not self._retained_channels_path:
            return
        self._registry_dirty = True
        if self._registry_timer is not None:
            return
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            self.flush_retained_channels()
            return
        self._registry_timer = loop.call_later(_REGISTRY_SAVE_DELAY_S, self.flush_retained_channels)

    def flush_retained_channels(self) -> None:
        """Write the registry now if it changed (also called at daemon shutdown)."""
        if self._registry_timer is not None:
            self._registry_timer.cancel()
            self._registry_timer = None
        path = self._retained_channels_path
        if not path or not self._registry_dirty:
            return
        self._registry_dirty = False
        tmp_path = f"{path}.tmp"
        try:
            with open(tmp_path, "w", encoding="utf-8") as handle:
                json.dump(sorted(self._retained_channel_topics), handle)
            os.replace(tmp_path, path)
        except OSError:
            _LOGGER.warning("[SYNC-STATE] Retained channel registry not saved: %s", path)

    def _remember_retained(self, topic: str) -> None:
        """Track a retained channel topic we just published (real state -> purgeable)."""
        if _CHANNEL_TOPIC_RE.fullmatch(topic) and topic not in self._retained_channel_topics:
            self._retained_channel_topics.add(topic)
            self._save_retained_channels()

    def _purge_invalid_retained(
        self,
        candidate: MappingResult,
        state_topic: str,
        eq_id: Any,
    ) -> int:
        """Empty the retained topics of light/cover channels that have no real readback.

        Story 23.3 (Q7). Real states are published ``retain=True``, optimistic ones
        ``retain=False``: an entity that lost its readback command after publishing a
        real state would otherwise get that stale value back from the broker. Runs at
        (re)publication and rescan only (never on a state event), strictly on
        ``jeedom2ha/<eq>/state|brightness|position`` topics derived from the registry
        state topic, and only for topics known to be retained (our own
        publishes, persisted across restarts), so an entity that keeps its readback or never
        had one costs nothing.
        Returns the number of failed purge publications (counted as failed republication
        so the caller does not report success while a stale state stays at the broker).
        """
        channels = _PURGEABLE_CHANNELS.get(getattr(candidate, "ha_entity_type", None))
        if not channels or not state_topic.startswith("jeedom2ha/"):
            return 0
        failures = 0
        live = {name for name, _cmd in readback_commands(candidate.ha_entity_type, candidate)}
        for channel in channels:
            if channel in live:
                continue
            topic = channel_topic(state_topic, channel)
            if topic not in self._retained_channel_topics:
                continue
            if self._mqtt_bridge.publish_message(topic, "", qos=1, retain=True):
                self._retained_channel_topics.discard(topic)
                self._save_retained_channels()
                self._log(logging.INFO, eq_id=eq_id, cmd_id=None,
                          reason_code="stale_retained_state_purged", action="purge_state",
                          state_topic=topic)
            else:
                failures += 1
                self._log(logging.WARNING, eq_id=eq_id, cmd_id=None,
                          reason_code="stale_retained_state_purge_failed", action="purge_state",
                          state_topic=topic)
        return failures

    @staticmethod
    def _candidate_current_value(candidate: MappingResult) -> Any:
        """Read the current Jeedom value from the candidate's readback info command.

        Mono sensor/binary_sensor expose a single info command (the value). An
        actionable type (switch) is resolved ONLY via its readback key
        (``ENERGY_STATE``): a switch without readback (``on_off_only``) has no
        runtime state, so this returns None rather than reading an action command.
        """
        commands = getattr(candidate, "commands", None) or {}
        ha_type = getattr(candidate, "ha_entity_type", None)
        if ha_type in _READBACK_KEYS:
            for _channel, cmd in readback_commands(ha_type, candidate):
                return getattr(cmd, "current_value", None)
            return None
        for cmd in commands.values():
            if str(getattr(cmd, "type", "info")).lower() == "info":
                return getattr(cmd, "current_value", None)
        for cmd in commands.values():
            return getattr(cmd, "current_value", None)
        return None

    def _resolve_state_targets(
        self,
        eq_id: int,
        cmd_id: int,
    ) -> List[Tuple[MappingResult, "_Binding"]]:
        """Find the published streamed entity for (eq_id, cmd_id) and ALL its topics.

        Reads the topics from the publication registry (``app["publications"]``);
        never rebuilds them (state ⊆ discovery). Supports mono-entity / switch / light /
        cover (``jeedom2ha/{eq}/state`` + ``…/brightness`` / ``…/position``) and
        multi-sensor (``jeedom2ha/{eq}/{cmd}/state``). Story 23.3 (Q5): one command
        can feed several topics, hence a list (empty when nothing matches).
        """
        publications = self._app.get("publications", {}) if hasattr(self._app, "get") else {}
        if not isinstance(publications, Mapping):
            return []

        for decision in publications.values():
            mapping = getattr(decision, "mapping_result", None)
            if mapping is None or getattr(mapping, "jeedom_eq_id", None) != eq_id:
                continue

            for candidate in self._iter_streamed_candidates(mapping):
                # I11: the candidate targeted by cmd_id carries its own decision —
                # filter on it, never on the principal's should_publish (l.263-264
                # in the pre-fix version evaluated the principal before even
                # locating the candidate).
                # P1-bis fix (ClaudeBox review round 2, PR #174): see list_state_targets.
                cand_decision = (
                    decision
                    if candidate is mapping
                    else (getattr(candidate, "publication_decision_ref", None) or decision)
                )
                bindings = [
                    b for b in self._candidate_bindings(candidate, cand_decision, eq_id)
                    if b.cmd_id == cmd_id
                ]
                if not bindings:
                    continue
                if not getattr(cand_decision, "should_publish", False):
                    return []
                if not getattr(cand_decision, "discovery_published", False):
                    return []
                # story/barrier-state-sensor — exception assumée à « une commande = une entité » :
                # l'état d'une cover barrière alimente aussi son capteur compagnon « État ».
                return [(candidate, b) for b in bindings] + self._barrier_companion_targets(
                    mapping, candidate, decision, eq_id, cmd_id
                )

        return []

    def _barrier_companion_targets(
        self,
        mapping: MappingResult,
        cover: MappingResult,
        decision: PublicationDecision,
        eq_id: int,
        cmd_id: int,
    ) -> List[Tuple[MappingResult, "_Binding"]]:
        """story/barrier-state-sensor — the published « État » sensor of ``cover`` fed by ``cmd_id``."""
        targets: List[Tuple[MappingResult, "_Binding"]] = []
        for candidate in self._iter_streamed_candidates(mapping):
            details = getattr(candidate, "reason_details", None) or {}
            if candidate is cover or not details.get("barrier_companion_of"):
                continue
            if details.get("barrier_companion_of") != getattr(cover, "ha_unique_id", None):
                continue
            cand_decision = getattr(candidate, "publication_decision_ref", None) or decision
            if not getattr(cand_decision, "should_publish", False):
                continue
            if not getattr(cand_decision, "discovery_published", False):
                continue
            targets.extend(
                (candidate, b) for b in self._candidate_bindings(candidate, cand_decision, eq_id)
                if b.cmd_id == cmd_id
            )
        return targets

    def _candidate_bindings(
        self,
        candidate: MappingResult,
        decision: PublicationDecision,
        eq_id: Any,
    ) -> List["_Binding"]:
        """Enumerate the ``info command -> topic`` feeds of one streamed candidate.

        Actionable types (switch / light / cover) come from ``sync.readback`` (state
        first, then brightness / position); only topics under ``jeedom2ha/`` are kept.
        Sensors, binary sensors and command-scoped secondaries keep the legacy single
        feed (one info command -> one state topic).
        """
        state_topic = self._candidate_state_topic(candidate, decision, eq_id)
        if not state_topic or not str(state_topic).startswith("jeedom2ha/"):
            return []
        state_topic = str(state_topic)
        ha_type = getattr(candidate, "ha_entity_type", None)
        reason_details = getattr(candidate, "reason_details", None) or {}
        if ha_type in _READBACK_KEYS and reason_details.get("cmd_id") is None:
            bindings: List[_Binding] = []
            for channel, cmd in readback_commands(ha_type, candidate):
                cmd_id = self._coerce_cmd_id(cmd)
                if cmd_id is None:
                    continue
                bindings.append(_Binding(
                    channel, cmd, cmd_id,
                    channel_topic(state_topic, channel),
                    getattr(cmd, "current_value", None),
                ))
            return bindings
        return [_Binding(
            CHANNEL_STATE, None, self._candidate_cmd_id(candidate), state_topic,
            self._candidate_current_value(candidate),
        )]

    @staticmethod
    def _iter_streamed_candidates(mapping: MappingResult):
        """Yield the primary mapping plus its secondaries, streamed types only.

        Streamed = vague 1 (sensor/binary_sensor) + actionable switch / light / cover.
        ``button`` and not-yet-streamed actionable domains are skipped.
        """
        for candidate in [mapping, *(getattr(mapping, "additional_mappings", None) or [])]:
            if getattr(candidate, "ha_entity_type", None) in _STREAMED_TYPES:
                yield candidate

    @staticmethod
    def _coerce_cmd_id(cmd: Any) -> Optional[int]:
        cmd_id = getattr(cmd, "id", None)
        if cmd_id is None:
            return None
        try:
            return int(cmd_id)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _candidate_cmd_id(cls, candidate: MappingResult) -> Optional[int]:
        """Resolve the Jeedom info (readback) cmd id a candidate entity is fed from.

        Order of resolution:
        1. Multi-sensor secondaries carry ``reason_details["cmd_id"]`` (sensor.py).
        2. Actionable types expose several commands: resolve ONLY via the READBACK
           info command (e.g. switch ``ENERGY_STATE``; for light/cover the first
           channel, see ``_candidate_bindings`` for all). A switch without readback
           (``on_off_only``) returns None — it must NOT become a state target on an
           action command (ENERGY_ON/OFF carry no runtime state — AC#1).
        3. Otherwise the first ``info``-typed command (mono sensor/binary_sensor).
        4. Fallback: the first command carrying an id.
        """
        reason_details = getattr(candidate, "reason_details", None) or {}
        raw = reason_details.get("cmd_id")
        if raw is not None:
            try:
                return int(raw)
            except (TypeError, ValueError):
                return None

        commands = getattr(candidate, "commands", None) or {}
        ha_type = getattr(candidate, "ha_entity_type", None)
        if ha_type in _READBACK_KEYS:
            # First channel (state) command; the full list is ``_candidate_bindings``.
            for _channel, cmd in readback_commands(ha_type, candidate):
                return cls._coerce_cmd_id(cmd)
            return None

        for cmd in commands.values():
            if str(getattr(cmd, "type", "info")).lower() != "info":
                continue
            cmd_id = cls._coerce_cmd_id(cmd)
            if cmd_id is not None:
                return cmd_id

        for cmd in commands.values():
            cmd_id = cls._coerce_cmd_id(cmd)
            if cmd_id is not None:
                return cmd_id
        return None

    @staticmethod
    def _candidate_state_topic(
        candidate: MappingResult,
        decision: PublicationDecision,
        eq_id: int,
    ) -> Optional[str]:
        reason_details = getattr(candidate, "reason_details", None) or {}
        topic = reason_details.get("state_topic")
        if topic:
            return topic
        decision_topic = getattr(decision, "state_topic", None)
        if decision_topic:
            return decision_topic
        return f"jeedom2ha/{eq_id}/state"

    def _translate_value(
        self,
        mapping: MappingResult,
        value: Any,
        channel: str = CHANNEL_STATE,
        cmd: Any = None,
        peer: Any = None,
    ) -> Optional[str]:
        """Translate a Jeedom info value to the MQTT payload of one channel.

        sensor                 -> the raw value as a string (no invention, no rounding).
        binary_sensor / switch -> ON/OFF honoring the discovery payload defaults
                                  (payload_on=ON / payload_off=OFF — AC#4/AC#6).
        light                  -> ``state``: ON/OFF (numeric readback: > 0 is ON);
                                  ``brightness``: integer 0-100.
        cover                  -> ``state``: open/closed (numeric readback: closed at 0,
                                  open otherwise — Q3); ``position``: integer 0-100.
        Returns None when there is no usable value (leave HA as-is, never fabricate).
        """
        if mapping.ha_entity_type == "alarm_control_panel":
            # FR49 (CC-64): the state depends on four infos; the others are read through
            # ``peer`` (same source as the value being published).
            return self._translate_alarm_value(mapping, value, cmd, peer)
        if value is None:
            return None
        text = str(value).strip()
        if text == "":
            return None

        ha_type = mapping.ha_entity_type
        if ha_type == "select":
            # story/select-mode — the exact Jeedom value is an option (case and spaces kept); a
            # ``listValue`` label maps to its value; anything else is unknown, never an option.
            return self._translate_select_value(mapping, value)
        if ha_type == "climate":
            # Story 24.15 (D1, D2, D3).
            # Raw value: a mode name is compared exactly (spaces included); blank and
            # numeric checks strip on their own.
            return self._translate_climate_value(mapping, value, channel, cmd, peer)

        if channel in (CHANNEL_BRIGHTNESS, CHANNEL_POSITION):
            level = self._parse_percent(text)
            return None if level is None else str(level)

        if ha_type == "valve":
            # Story 24.8 (D4): 0/1 -> closed/open, ``invertBinary`` of the STATE honored;
            # any other value publishes nothing. A valve binding carries no ``cmd`` (it is
            # command-scoped), so the STATE is read from the mapping.
            state_cmd = cmd
            if state_cmd is None:
                for _channel, readback_cmd in readback_commands("valve", mapping):
                    state_cmd = readback_cmd
                    break
            return valve_state(text, invert_binary=bool(getattr(state_cmd, "invert_binary", False)))

        if ha_type == "lock":
            # Story 24.9 (D1): LOCK_STATE -> LOCKED / UNLOCKED / JAMMED with the polarity
            # fixed by the mapper (Homebridge); any other value publishes nothing.
            polarity = (mapping.reason_details or {}).get("lock_polarity")
            return lock_state(text, polarity)

        if ha_type == "sensor" and (mapping.reason_details or {}).get("barrier_companion_of"):
            # story/barrier-state-sensor: the barrier « État » sensor shows the cover's 5 states
            # with the same table (``barrier_state``); any other value publishes nothing.
            return barrier_state(text)

        if ha_type == "cover" and is_barrier_state_command(cmd):
            # Story 24.7 (D1): gate / garage barrier value -> closed/closing/stopped/
            # opening/open; any other value publishes nothing.
            return barrier_state(text)

        if ha_type == "cover":
            if str(getattr(cmd, "sub_type", "")).lower() == "numeric":
                level = self._parse_percent(text)
                if level is None:
                    return None
                return "closed" if level == 0 else "open"
            lowered = text.lower()
            if lowered in _BINARY_TRUE:
                return "open"
            if lowered in _BINARY_FALSE:
                return "closed"
            return None

        if ha_type == "light" and str(getattr(cmd, "sub_type", "")).lower() == "numeric":
            # A numeric LIGHT_STATE is a dimmer level: above 0 = ON (never the
            # binary table, where "50" would read OFF). Not a brightness source (Q4).
            try:
                level = float(text.replace(",", "."))
            except ValueError:
                return None
            if not math.isfinite(level):
                return None
            return "ON" if level > 0 else "OFF"

        if ha_type == "switch" and (mapping.reason_details or {}).get("thermostat_lock"):
            # Story 24.15 (D4 A): 1 = verrouillé = ON ; toute autre valeur : rien publié.
            lowered = text.lower()
            if lowered in _LOCK_SWITCH_ON:
                return "ON"
            if lowered in _LOCK_SWITCH_OFF:
                return "OFF"
            return None

        if ha_type in _ONOFF_TYPES or ha_type == "light":
            return "ON" if text.lower() in _BINARY_TRUE else "OFF"
        return text

    @staticmethod
    def _translate_select_value(mapping: MappingResult, value: Any) -> str:
        reason_details = mapping.reason_details or {}
        options = list(reason_details.get("options") or [])
        raw = str(value)
        if raw in options:
            return raw
        # Liste Jeedom (listValue) : l'info renvoie la valeur, ramenée à son libellé (nombres normalisés).
        value_to_option = reason_details.get("value_to_option") or {}
        option = value_to_option.get(normalize_option_value(raw))
        if option in options:
            return option
        return SELECT_UNKNOWN_PAYLOAD

    def _translate_climate_value(
        self,
        mapping: MappingResult,
        text: Any,
        channel: str,
        cmd: Any,
        peer: Any,
    ) -> Optional[str]:
        """Story 24.15 — one climate channel; None when nothing honest can be published.

        ``action`` depends on two commands (D2: the stop wins over the heating state): the
        value of the other one is read through ``peer`` (same source as the event or the
        snapshot being published), by default the last Jeedom event, else the topology value.
        """
        caps = getattr(mapping, "capabilities", None)
        details = mapping.reason_details or {}
        off_name = details.get("off_mode_name") if getattr(caps, "has_off", False) else None
        if channel in (CHANNEL_SETPOINT, CHANNEL_CURRENT_TEMPERATURE):
            return climate_number(text)
        if channel == CHANNEL_MODE:
            return climate_hvac_mode(text, off_name)
        if channel == CHANNEL_PRESET:
            return climate_preset(text, details.get("preset_modes"))
        if channel != CHANNEL_ACTION:
            return None
        commands = mapping.commands or {}
        mode_cmd = commands.get(THERMOSTAT_MODE) if getattr(caps, "has_mode", False) else None
        state_cmd = commands.get(THERMOSTAT_STATE)
        read_peer = peer if callable(peer) else (
            lambda peer_cmd: self._last_known_value(mapping.jeedom_eq_id, peer_cmd)
        )
        if mode_cmd is not None and self._coerce_cmd_id(cmd) == self._coerce_cmd_id(mode_cmd):
            mode_value = text
            state_value = read_peer(state_cmd) if state_cmd is not None else None
        else:
            state_value = text
            mode_value = read_peer(mode_cmd) if mode_cmd is not None else None
        return climate_action(state_value, mode_value, off_name)

    def _translate_alarm_value(self, mapping: MappingResult, value: Any, cmd: Any, peer: Any) -> Optional[str]:
        """FR49 (CC-64) — recompute the alarm state from its four infos (``alarm_state``).

        A ``None`` event value is an unreadable info: it enters the computation like any other
        value (``alarm_state`` never invents; Actif unreadable gives None, i.e. ``unknown``).
        """
        commands = mapping.commands or {}
        read_peer = peer if callable(peer) else (
            lambda peer_cmd: self._last_known_alarm_value(mapping.jeedom_eq_id, peer_cmd)
        )
        event_cmd_id = self._coerce_cmd_id(cmd)
        values: Dict[str, Any] = {}
        for role, key in ALARM_INFO_KEYS.items():
            info_cmd = commands.get(key)
            if info_cmd is None:
                values[role] = None
            elif event_cmd_id is not None and self._coerce_cmd_id(info_cmd) == event_cmd_id:
                values[role] = value
            else:
                values[role] = read_peer(info_cmd)
        return alarm_state(
            values["status"], values["enable"], values["immediate"], values["mode"],
            alarm_mode_labels(mapping),
        )

    def _last_known_alarm_value(self, eq_id: Any, cmd: Any) -> Any:
        """Revue Codex de 12.4 — last known value of one of the four alarm infos.

        Unlike ``_last_known_value``, an event whose value is explicitly ``None`` (unreadable
        info) is kept as ``None``: it never falls back to the older topology ``current_value``,
        so a later event of another info (or a republication) stays ``unknown`` instead of
        resurrecting a stale value. Only "no event at all" falls back to the topology.
        """
        cmd_id = self._coerce_cmd_id(cmd)
        try:
            key = (int(eq_id), cmd_id)
        except (TypeError, ValueError):
            key = None
        if key is not None and cmd_id is not None and key in self._alarm_reads:
            return self._alarm_reads[key][1]
        # Never read by any path yet (no sync, no event, no click): the mapping's topology value.
        return getattr(cmd, "current_value", None)

    def _record_alarm_read(self, eq_id: int, cmd_id: int, value: Any, read_at: float) -> None:
        """Store one alarm info read; an older read never replaces a newer one."""
        key = (eq_id, cmd_id)
        stored = self._alarm_reads.get(key)
        if stored is not None and stored[0] > read_at:
            return
        self._alarm_reads[key] = (read_at, value)

    @staticmethod
    def _alarm_info_cmds(mapping: Any) -> List[Any]:
        """The four alarm info commands (Actif, Statut, Immédiat, Mode) of an equipment."""
        cmds: List[Any] = []
        if mapping is None:
            return cmds
        for candidate in [mapping, *(getattr(mapping, "additional_mappings", None) or [])]:
            if getattr(candidate, "ha_entity_type", None) not in _ALARM_ACTIONABLE:
                continue
            commands = getattr(candidate, "commands", None) or {}
            for key in ALARM_INFO_KEYS.values():
                if commands.get(key) is not None:
                    cmds.append(commands[key])
        return cmds

    def _alarm_info_ids_of(self, eq_id: int) -> Set[int]:
        """Alarm info command ids of ``eq_id`` in the publication registry (empty if none)."""
        publications = self._app.get("publications", {}) if hasattr(self._app, "get") else {}
        if not isinstance(publications, Mapping):
            return set()
        ids: Set[int] = set()
        for decision in publications.values():
            mapping = getattr(decision, "mapping_result", None)
            if mapping is None or getattr(mapping, "jeedom_eq_id", None) != eq_id:
                continue
            for cmd in self._alarm_info_cmds(mapping):
                cmd_id = self._coerce_cmd_id(cmd)
                if cmd_id is not None:
                    ids.add(cmd_id)
        return ids

    def _last_known_value(self, eq_id: Any, cmd: Any) -> Any:
        """Story 24.15 — last Jeedom event of ``cmd``, else its topology value (never invented)."""
        value = self.last_event_value(eq_id, getattr(cmd, "id", None))
        return value if value is not None else getattr(cmd, "current_value", None)

    def _peer_binding(self, cmd: Any) -> "_Binding":
        """Story 24.15 — a binding-shaped view of a peer command, for the value resolvers."""
        return _Binding(CHANNEL_STATE, cmd, self._coerce_cmd_id(cmd), "",
                        getattr(cmd, "current_value", None))

    @staticmethod
    def _parse_percent(text: str) -> Optional[int]:
        """Parse a 0-100 level; out of range / non numeric -> None (nothing published).

        Fractions are rounded half up (``50.5`` -> ``51``) since the discovery scale
        is the integer ``brightness_scale = 100`` / ``position_open = 100``.
        """
        try:
            number = float(text.replace(",", "."))
        except ValueError:
            return None
        if not math.isfinite(number) or number < 0 or number > 100:
            return None
        return int(math.floor(number + 0.5))

    def _log(self, level: int, eq_id: Any, cmd_id: Any, reason_code: str,
             action: str, **extra: Any) -> None:
        details = " ".join(f"{key}={value}" for key, value in extra.items())
        suffix = f" {details}" if details else ""
        _LOGGER.log(
            level,
            "[SYNC-STATE] eq_id=%s cmd_id=%s reason_code=%s action=%s%s",
            eq_id, cmd_id, reason_code, action, suffix,
        )
