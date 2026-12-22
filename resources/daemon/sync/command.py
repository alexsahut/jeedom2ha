"""HA -> Jeedom command synchronization (Story 3.2)."""

from __future__ import annotations

import asyncio
import json
import logging
import math
import re
import sys
import time
from dataclasses import dataclass
from dataclasses import replace  # Story 24.16
from typing import Any, Dict, Mapping, Optional, Tuple

import aiohttp

from models.availability import AVAILABILITY_OFFLINE
from models.mapping import MappingResult, PublicationDecision
from sync.readback import CHANNEL_STATE, has_reliable_channel
from sync.readback import barrier_mode, barrier_state, is_barrier_state_command  # Story 24.7
from sync.readback import climate_hvac_mode, climate_number  # Story 24.15
from mapping.alarm_control_panel import (  # FR49 (CC-64)
    ARM_PAYLOADS as ALARM_ARM_PAYLOADS,
    PAYLOAD_DISARM as ALARM_PAYLOAD_DISARM,
    alarm_arm_targets,
    alarm_disarm_command,
    alarm_enable_command,  # Story 12.5
    alarm_mode_labels,  # Story 12.5
    ALARM_PLUGIN,  # Story 12.5 (revue m1)
    is_mode_command,  # Story 12.5
)
from sync.readback import _alarm_flag, normalize_alarm_mode_label  # Story 12.5

# Story 12.5 (revue m1) — logicalId de l'info « Statut » du plugin alarm (comme ``immediatState``).
ALARM_STATUS_LOGICAL_ID = "state"
from sync import alarm_code as _alarm_code  # FR49 (CC-64) — limite d'essais (ALARM_LOCKOUT)
from sync.alarm_code import alarm_code_configured, alarm_code_matches, alarm_code_unreadable  # FR49 (CC-64)
from mapping.climate import (  # Story 24.15
    CHANNEL_MODE as CLIMATE_CHANNEL_MODE,
    CHANNEL_SETPOINT as CLIMATE_CHANNEL_SETPOINT,
    COMMAND_CHANNEL_MODE,
    COMMAND_CHANNEL_PRESET,
    COMMAND_CHANNEL_TEMPERATURE,
    HA_PRESET_NONE,
    SETPOINT_STEP,
    THERMOSTAT_MODE,
    THERMOSTAT_SET_LOCK,
    THERMOSTAT_SET_MODE,
    THERMOSTAT_SET_MODE_OFF,
    THERMOSTAT_SET_SETPOINT,
    THERMOSTAT_SET_UNLOCK,
    THERMOSTAT_SETPOINT,
    climate_command_topic,
)

_LOGGER = logging.getLogger(__name__)

_SET_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/set$")
_NODE_SET_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/(?P<cmd_id>\d+)/set$")
# story/select-mode — topic de commande d'un select (espace de noms propre : jamais celui d'un capteur).
_SELECT_SET_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/select_(?P<cmd_id>\d+)/set$")
_BRIGHTNESS_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/brightness/set$")
_POSITION_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/position/set$")
# Story 24.15 — climate orders: setpoint, mode (heat / off), preset.
_CLIMATE_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/(?P<channel>temperature|mode|preset)/set$")
# Story 24.15 — command families of a climate (confirmation by the streamed state only).
_CLIMATE_FAMILIES = ("climate_setpoint", "climate_mode", "climate_preset")
# FR49 (CC-64) — alarm orders: jeedom2ha/{eq_id}/alarm/set (topic declared by the discovery).
_ALARM_SET_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/alarm/set$")
# FR49 (CC-64) — refusals of the disarm code: WARNING, never the code itself.
_ALARM_CODE_REFUSALS = (
    "alarm_code_missing", "alarm_code_invalid", "alarm_code_unreadable", "alarm_code_locked",
)
_SCENARIO_CMD_TOPIC_RE = re.compile(r"^jeedom2ha/scenario_(?P<scenario_id>\d+)/cmd$")
# Story 24.12 — equipment button (ButtonMapper / FallbackMapper): jeedom2ha/{eq_id}/cmd.
_BUTTON_CMD_TOPIC_RE = re.compile(r"^jeedom2ha/(?P<eq_id>\d+)/cmd$")
# Story 24.12 — the only accepted press payload: HA's default ``payload_press``. The
# discovery publishes no ``payload_press`` (publisher ``_build_button_payload``), so HA
# always sends exactly this value; nothing else is ever read from the mapping.
_BUTTON_PAYLOAD_PRESS = "PRESS"
# Story 24.12 — a press carries no value: only an action of this sub-type can be pressed.
_BUTTON_PRESSABLE_SUB_TYPES = ("other",)
# Story 24.12 (D-sensibles) — families whose orders need a guard a button does not have
# (24.7 barrier lock / fresh read, 24.8 valve close, lock, alarm, siren): a press on such
# a command is refused, never executed (``button_sensitive_family_refused``).
BUTTON_SENSITIVE_GENERIC_TYPE_PREFIXES = (
    "GB_", "LOCK_", "ALARM_", "SIREN_", "IRRIG_", "FAUCET_", "VALVE_", "BARRIER_", "GARAGE_",
)
# Story 24.12 (D-sensibles) — markers left in ``reason_details`` by the cover (24.7) and
# valve (24.8) mappers: an override « Type HA -> button » keeps them, and is refused.
BUTTON_SENSITIVE_REASON_DETAILS_KEYS = ("barrier_mode", "valve_family")

# Story 24.7 — gate / garage cover (``barrier_mode`` set by CoverMapper, M1).
# States from which an order may be sent, per mode and direction.
# Story 24.19 (D1, revises D3 bis of 24.7) — toggle: same rule as Homebridge. The plugin only
# refuses when the barrier is ALREADY at the requested position, or already heading there (a
# toggle would stop or reverse it). Stopped (253) and a value outside the table (``None``) are
# sent: the Jeedom logic (scenario or virtual) decides the movement, never the plugin.
_BARRIER_TOGGLE_ALLOWED = {
    "OPEN": ("closed", "closing", "stopped", None),
    "CLOSE": ("open", "opening", "stopped", None),
}
# D3 bis — direct GB_OPEN / GB_CLOSE: refused towards the position already reached or
# already being reached, and when the state is unknown.
_BARRIER_DIRECT_ALLOWED = {
    "OPEN": ("closed", "closing", "stopped"),
    "CLOSE": ("open", "opening", "stopped"),
}
# B1 — after a toggle was sent (or its RPC timed out / failed), any new toggle of the same
# equipment is refused until a state event differing from the value read at send time
# arrives, or this delay expires (seconds).
BARRIER_TOGGLE_IN_FLIGHT_TIMEOUT_S = 60.0
# Story 24.19 (D4) — poll interval (seconds) of the in-memory look-out that logs a direction
# observed against the request. It reads memory only: no Jeedom call, no order, never a retoggle.
BARRIER_DIRECTION_WATCH_INTERVAL_S = 0.5


# Story 24.13 — safe detail of a failed Jeedom RPC, appended to the existing WARNING
# [SYNC-CMD] line as ``error_detail=...`` (``reason_code`` itself is unchanged). Only the
# JSON-RPC ``error`` code and message, the HTTP status or the exception type are kept:
# never the request body, never a traceback, secrets masked, one line, bounded length.
RPC_ERROR_DETAIL_MAX_LEN = 200
_RPC_ERROR_DETAIL_REASON_CODES = ("jeedom_rpc_error", "jeedom_rpc_timeout")
_RPC_ERROR_DETAIL_ACTIONS = ("execute_command", "execute_scenario_command")
_RPC_ERROR_SECRET_RE = re.compile(
    r"(?i)(apikey|api_key|token|password)[\"']?\s*[=:]\s*"
    r"(?:\"(?:[^\"\\]|\\.)*\"?|'(?:[^'\\]|\\.)*'?|[^\s&,;\"'}\]]*)"
)
_RPC_ERROR_WHITESPACE_RE = re.compile(r"\s+")


def _sanitize_rpc_error_detail(raw: Any, secrets: Tuple[str, ...] = ()) -> str:
    """Story 24.13 — one masked, single-line, truncated detail for the log."""
    text = str(raw)
    for secret in secrets:
        if secret:
            text = text.replace(secret, "***")
    text = _RPC_ERROR_SECRET_RE.sub(lambda m: f"{m.group(1)}=***", text)
    text = _RPC_ERROR_WHITESPACE_RE.sub(" ", text).strip()
    if len(text) > RPC_ERROR_DETAIL_MAX_LEN:
        text = text[: RPC_ERROR_DETAIL_MAX_LEN - 3].rstrip() + "..."
    return text


def _rpc_error_payload_detail(error: Any) -> str:
    """Story 24.13 — ``code=... message=...`` from a JSON-RPC ``error`` member."""
    if isinstance(error, Mapping):
        parts = []
        if error.get("code") is not None:
            parts.append(f"code={error.get('code')}")
        if error.get("message") is not None:
            parts.append(f"message={error.get('message')}")
        return " ".join(parts) or "rpc_error"
    return f"message={error}"


def _rpc_exception_detail() -> str:
    """Story 24.13 — type of the exception being handled (no message, no traceback)."""
    exc = sys.exc_info()[1]
    return f"exception={type(exc).__name__}" if exc is not None else "exception=unknown"


def _barrier_refusal_reason(requested: str, state: Optional[str]) -> str:
    if state is None:
        return "barrier_state_unknown"
    if state in ("opening", "closing"):
        return "barrier_in_motion"
    if state == "stopped":
        return "barrier_stopped_direction_unknown"
    return "barrier_already_open" if requested == "OPEN" else "barrier_already_closed"


# I-1 — the only events that prove the toggle had its expected effect, per direction.
_BARRIER_EXPECTED_EFFECT = {
    "OPEN": ("opening", "open"),
    "CLOSE": ("closing", "closed"),
}
# Story 24.19 (D4) — observed states running against the request (log only).
_BARRIER_CONTRARY = {
    "OPEN": ("closing", "closed"),
    "CLOSE": ("opening", "open"),
}


@dataclass
class _BarrierToggleInFlight:
    """B1 — one toggle of an equipment, from its guard until the expected state change.

    ``sent_at is None`` while the guard is still running (I-3 marker armed before any
    await, so a concurrent order of the same equipment is refused, whatever the transport).
    Kept in memory only: a daemon restart forgets it.
    """

    requested: str
    state_cmd_id: Optional[int] = None
    sent_state: Optional[str] = None
    sent_at: Optional[float] = None
    expires_at: Optional[float] = None
    # Story 24.19 (D2) — sent from 253 or from a value outside the table: any later change of
    # state (either direction) releases the lock, not only the expected effect.
    uncertain: bool = False
    # Relecture de #425 — captured AT RECEPTION (``_on_barrier_state_event``), so a movement
    # followed by another event (e.g. 254 then 253) is not forgotten by the next order:
    # a releasing event arrived after the send, and the first table event after the send.
    released: bool = False
    first_event: Optional[Tuple[str, Any]] = None


@dataclass(frozen=True)
class ParsedTopic:
    """Canonical parsed command topic."""

    eq_id: int
    channel: str
    cmd_id: Optional[int] = None


@dataclass(frozen=True)
class CommandTranslation:
    """Resolved Jeedom command payload for one HA command message."""

    cmd_id: int
    options: Dict[str, str]
    command_family: str
    optimistic_state_payload: Optional[str] = None
    # Story 12.5 — état HA visé par un armement dont la cible est une commande de mode
    # (``SetModePresent`` / ``SetModeAbsent`` / ``SetModeNuit``) ; None pour tout autre ordre.
    alarm_target_state: Optional[str] = None


class CommandSynchronizer:
    """Process MQTT command topics and execute Jeedom cmd::execCmd with runtime gating."""

    def __init__(
        self,
        app: Mapping[str, Any],
        mqtt_bridge: Any,
        jeedom_api_endpoint: str,
        jeedom_core_apikey: str = "",
        request_timeout: float = 2.0,
    ) -> None:
        self._app = app
        self._mqtt_bridge = mqtt_bridge
        self._jeedom_api_endpoint = jeedom_api_endpoint
        self._jeedom_core_api_key = jeedom_core_apikey
        self._request_timeout = max(0.5, float(request_timeout))
        self._session: Optional[aiohttp.ClientSession] = None
        self._last_exec_error_reason: str = ""
        self._last_exec_error_detail: str = ""  # Story 24.13

    async def stop(self) -> None:
        """Cancel the barrier look-outs (Story 24.19), then close the underlying HTTP session."""
        watchers = list(self._barrier_watchers().values())
        self._barrier_watchers().clear()
        for task in watchers:
            task.cancel()
        if watchers:
            await asyncio.gather(*watchers, return_exceptions=True)
        if self._session and not self._session.closed:
            await self._session.close()
        self._session = None

    async def handle_command_message(self, topic: str, payload: str) -> bool:
        """Handle one MQTT command message."""
        # Scenario button path (Story 10.1): jeedom2ha/scenario_{id}/cmd
        match = _SCENARIO_CMD_TOPIC_RE.match(topic)
        if match:
            return await self._handle_scenario_command(int(match.group("scenario_id")), topic)

        parsed, parse_reason = self._parse_topic(topic)
        if parsed is None:
            self._log_cmd(
                logging.INFO,
                eq_id="-",
                topic=topic,
                reason_code=parse_reason or "invalid_command_topic",
                action="reject_command",
            )
            return False

        if not self._mqtt_bridge or not getattr(self._mqtt_bridge, "is_connected", False):
            self._log_cmd(
                logging.INFO,
                eq_id=parsed.eq_id,
                topic=topic,
                reason_code="mqtt_unavailable",
                action="reject_command",
            )
            return False

        decision, mapping, resolve_reason = self._resolve_runtime_target(parsed.eq_id, topic)
        if decision is None or mapping is None:
            self._log_cmd(
                logging.INFO,
                eq_id=parsed.eq_id,
                topic=topic,
                reason_code=resolve_reason or "runtime_target_not_found",
                action="reject_command",
            )
            return False

        translation, translation_reason = self._translate_command(mapping, parsed, payload)
        if translation is None and translation_reason in _ALARM_CODE_REFUSALS:
            # FR49 — disarm code refused: WARNING, the code itself is never logged.
            self._log_cmd(
                logging.WARNING,
                eq_id=parsed.eq_id,
                topic=topic,
                reason_code=translation_reason,
                action="reject_command",
            )
            return False
        if translation is None:
            self._log_cmd(
                logging.INFO,
                eq_id=parsed.eq_id,
                topic=topic,
                reason_code=translation_reason or "invalid_command_payload",
                action="reject_command",
            )
            return False

        if translation.command_family == "barrier_toggle":
            # Story 24.7 — B1 (in-flight lock) + I3 (fresh read) right before sending.
            refusal = await self._guard_barrier_toggle(mapping, parsed.eq_id, payload.strip().upper())
            if refusal is not None:
                self._log_cmd(
                    logging.INFO,
                    eq_id=parsed.eq_id,
                    topic=topic,
                    reason_code=refusal,
                    action="reject_command",
                )
                return False

        if translation.command_family == "alarm_arm":
            # Story 12.5 (décision du porteur du projet) — jamais d'armement d'une alarme
            # déclenchée ou en délai d'entrée : le plugin alarm remet le déclenchement à zéro à
            # un changement de mode, « Armer » l'annulerait donc sans code.
            refusal = await self._alarm_arm_refusal(mapping)
            if refusal is not None:
                self._log_cmd(
                    logging.WARNING,
                    eq_id=parsed.eq_id,
                    topic=topic,
                    reason_code=refusal,
                    action="reject_command",
                )
                self._republish_alarm_state(mapping)
                return False

        if translation.alarm_target_state is not None:
            # Story 12.5 — armement dans le mode déjà courant : lecture fraîche juste avant l'envoi.
            translation = await self._resolve_alarm_same_mode(mapping, parsed.eq_id, topic, translation)
            if translation is None:
                return True

        executed = await self._execute_exec_cmd(translation.cmd_id, translation.options)
        if not executed:
            reason = self._last_exec_error_reason or "jeedom_rpc_error"
            self._log_cmd(
                logging.WARNING,
                eq_id=parsed.eq_id,
                topic=topic,
                reason_code=reason,
                action="execute_command",
            )
            return False

        self._log_cmd(
            logging.INFO,
            eq_id=parsed.eq_id,
            topic=topic,
            reason_code="command_executed",
            action="execute_command",
            cmd_id=translation.cmd_id,
        )

        policy = self._select_confirmation_policy(mapping, decision, translation)
        self._log_cmd(
            logging.INFO,
            eq_id=parsed.eq_id,
            topic=topic,
            reason_code=policy,
            action="select_confirmation_policy",
        )

        if policy == "optimistic_controlled" and translation.optimistic_state_payload:
            self._publish_optimistic_state(parsed.eq_id, topic, decision, translation.optimistic_state_payload)

        return True

    def _parse_topic(self, topic: str) -> Tuple[Optional[ParsedTopic], Optional[str]]:
        if not topic.startswith("jeedom2ha/"):
            return None, "topic_outside_jeedom2ha_namespace"

        match = _SET_TOPIC_RE.match(topic)
        if match:
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel="set"), None

        match = _NODE_SET_TOPIC_RE.match(topic)
        if match:
            return ParsedTopic(
                eq_id=int(match.group("eq_id")),
                channel="set",
                cmd_id=int(match.group("cmd_id")),
            ), None

        match = _SELECT_SET_TOPIC_RE.match(topic)
        if match:
            # story/select-mode — routé seulement si un select publié de l'équipement le déclare.
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel="set"), None

        match = _ALARM_SET_TOPIC_RE.match(topic)
        if match:
            # FR49 — routed only if a published alarm of this equipment declares it.
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel="alarm"), None

        match = _BRIGHTNESS_TOPIC_RE.match(topic)
        if match:
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel="brightness"), None

        match = _POSITION_TOPIC_RE.match(topic)
        if match:
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel="position"), None

        match = _CLIMATE_TOPIC_RE.match(topic)
        if match:
            # Story 24.15 — routed only if a published climate of this equipment declares it.
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel=match.group("channel")), None

        match = _BUTTON_CMD_TOPIC_RE.match(topic)
        if match:
            # Story 24.12 — routed only if a published button of this equipment exposes it.
            return ParsedTopic(eq_id=int(match.group("eq_id")), channel="press"), None

        return None, "invalid_command_topic"

    def _resolve_runtime_target(
        self,
        eq_id: int,
        topic: str,
    ) -> Tuple[Optional[PublicationDecision], Optional[MappingResult], Optional[str]]:
        publications = self._app.get("publications", {}) if hasattr(self._app, "get") else {}
        if not isinstance(publications, Mapping):
            return None, None, "missing_publication_registry"

        found_eq = False
        found_publishable = False
        found_alive = False

        for decision in publications.values():
            mapping = getattr(decision, "mapping_result", None)
            if mapping is None:
                continue
            if getattr(mapping, "jeedom_eq_id", None) != eq_id:
                continue

            found_eq = True

            # P3 fix (ClaudeBox review, 3a408db) — the reason codes below must
            # reflect the CANDIDATE that actually exposes the requested topic,
            # never unconditionally the principal: a refused principal with a
            # published-but-not-alive targeted secondary must report
            # "entity_not_alive", not "entity_not_published". We only fall
            # back to the principal's own decision when no candidate at all
            # exposes this topic (matched_topic stays False below).
            matched_topic = False

            for candidate in [mapping, *(getattr(mapping, "additional_mappings", None) or [])]:
                # P1-bis fix (ClaudeBox review round 2, PR #174) — the principal's
                # own decision comes straight from `decision` (app["publications"]),
                # never from mapping.publication_decision_ref: actions no longer
                # repoint the principal's ref on the "publier" success path, so a
                # stale ref there must not shadow the fresh runtime decision.
                candidate_decision = (
                    decision
                    if candidate is mapping
                    else (getattr(candidate, "publication_decision_ref", None) or decision)
                )
                expected_topics = self._expected_command_topics(candidate)
                if topic not in expected_topics.values():
                    continue

                matched_topic = True
                if getattr(candidate_decision, "should_publish", False):
                    found_publishable = True
                    if bool(getattr(candidate_decision, "active_or_alive", False)):
                        found_alive = True

                # I11: routing is decided on the candidate's OWN decision, never
                # on the principal's — a secondary published under a refused
                # principal must still be routed, and a refused secondary under a
                # published principal must never inherit the principal's routing.
                if not getattr(candidate_decision, "should_publish", False):
                    continue
                if not bool(getattr(candidate_decision, "active_or_alive", False)):
                    continue

                if (
                    bool(getattr(candidate_decision, "local_availability_supported", False))
                    and str(getattr(candidate_decision, "local_availability_state", "")).lower() == AVAILABILITY_OFFLINE
                ):
                    return None, None, "entity_unavailable"

                return candidate_decision, candidate, None

            if not matched_topic and getattr(decision, "should_publish", False):
                found_publishable = True
                if bool(getattr(decision, "active_or_alive", False)):
                    found_alive = True

        if not found_eq:
            return None, None, "unknown_runtime_entity"
        if not found_publishable:
            return None, None, "entity_not_published"
        if not found_alive:
            return None, None, "entity_not_alive"
        return None, None, "topic_not_published_by_discovery"

    def _expected_command_topics(self, mapping: MappingResult) -> Dict[str, str]:
        eq_id = mapping.jeedom_eq_id
        topics: Dict[str, str] = {}

        if mapping.ha_entity_type in ("light", "switch", "cover"):
            reason_details = mapping.reason_details or {}
            command_topic = reason_details.get("command_topic")
            topics["set"] = (
                command_topic
                if isinstance(command_topic, str) and command_topic
                else f"jeedom2ha/{eq_id}/set"
            )

        if mapping.ha_entity_type == "light" and bool(getattr(mapping.capabilities, "has_brightness", False)):
            topics["brightness"] = f"jeedom2ha/{eq_id}/brightness/set"

        if mapping.ha_entity_type == "cover" and bool(getattr(mapping.capabilities, "has_position", False)):
            topics["position"] = f"jeedom2ha/{eq_id}/position/set"

        if mapping.ha_entity_type == "valve":
            # Story 24.8 — one command topic per valve (node-scoped by its STATE command).
            command_topic = (mapping.reason_details or {}).get("command_topic")
            if isinstance(command_topic, str) and command_topic:
                topics["set"] = command_topic

        if mapping.ha_entity_type == "lock":
            # Story 24.9 — one command topic per lock (node-scoped by its LOCK_STATE).
            command_topic = (mapping.reason_details or {}).get("command_topic")
            if isinstance(command_topic, str) and command_topic:
                topics["set"] = command_topic

        if mapping.ha_entity_type == "alarm_control_panel":
            # FR49 — the exact topic the discovery publishes (``…/alarm/set``).
            command_topic = (mapping.reason_details or {}).get("command_topic")
            if isinstance(command_topic, str) and command_topic:
                topics["alarm"] = command_topic

        if mapping.ha_entity_type == "select":
            # story/select-mode — one command topic per select (node-scoped by its state info).
            command_topic = (mapping.reason_details or {}).get("command_topic")
            if isinstance(command_topic, str) and command_topic:
                topics["set"] = command_topic

        if mapping.ha_entity_type == "climate":
            # Story 24.15 — exactly the order topics the discovery declares (publisher
            # ``_build_climate_payload``): setpoint always, mode with a stop order, presets.
            caps = mapping.capabilities
            topics[COMMAND_CHANNEL_TEMPERATURE] = climate_command_topic(eq_id, COMMAND_CHANNEL_TEMPERATURE)
            if getattr(caps, "has_mode", False) and getattr(caps, "has_off", False):
                topics[COMMAND_CHANNEL_MODE] = climate_command_topic(eq_id, COMMAND_CHANNEL_MODE)
            if getattr(caps, "has_mode", False) and getattr(caps, "has_presets", False):
                topics[COMMAND_CHANNEL_PRESET] = climate_command_topic(eq_id, COMMAND_CHANNEL_PRESET)

        if mapping.ha_entity_type == "button":
            # Story 24.12 — the exact topic the discovery publishes (publisher
            # ``_build_button_payload``): ``command_topic`` of the mapping, else the
            # equipment ``/cmd`` topic. A node-scoped secondary keeps its own topic.
            command_topic = (mapping.reason_details or {}).get("command_topic", f"jeedom2ha/{eq_id}/cmd")
            if isinstance(command_topic, str) and command_topic:
                topics["press"] = command_topic

        return topics

    def _translate_command(
        self,
        mapping: MappingResult,
        parsed: ParsedTopic,
        raw_payload: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        commands = mapping.commands or {}
        payload = str(raw_payload).strip()
        payload_upper = payload.upper()

        if mapping.ha_entity_type == "button":
            # Story 24.12 — whatever the topic shape (/cmd or node-scoped /set): the topic
            # was already matched against this button's own discovery topic.
            # P3 — exact comparison on the raw payload (no strip, no case folding).
            return self._translate_button_command(mapping, str(raw_payload))

        if mapping.ha_entity_type == "select":
            # story/select-mode — the topic was already matched against this select's discovery.
            return self._translate_select_command(mapping, str(raw_payload))

        if mapping.ha_entity_type == "climate":
            # Story 24.15 — the topic was already matched against this climate's discovery.
            return self._translate_climate_command(mapping, parsed, str(raw_payload))

        if mapping.ha_entity_type == "alarm_control_panel":
            # FR49 — the topic was already matched against this alarm's discovery.
            return self._translate_alarm_command(mapping, str(raw_payload))

        if parsed.channel == "set":
            if mapping.ha_entity_type == "switch" and (mapping.reason_details or {}).get("thermostat_lock"):
                # Story 24.15 (D4 A) — « Verrouillage » : ON -> verrouiller, OFF -> déverrouiller.
                return self._translate_thermostat_lock_command(mapping, payload_upper)

            if mapping.ha_entity_type in ("light", "switch"):
                if payload_upper not in ("ON", "OFF"):
                    return None, "invalid_command_payload"
                if payload_upper == "ON":
                    cmd = (commands.get("LIGHT_ON") or commands.get("ENERGY_ON")
                           or commands.get("SWITCH_ON") or commands.get("FAN_ON")
                           or commands.get("SET_ON"))
                else:
                    cmd = (commands.get("LIGHT_OFF") or commands.get("ENERGY_OFF")
                           or commands.get("SWITCH_OFF") or commands.get("FAN_OFF")
                           or commands.get("SET_OFF"))
                if cmd is None:
                    return None, "missing_action_command"
                try:
                    cmd_id = int(cmd.id)
                except (TypeError, ValueError):
                    return None, "missing_action_command"
                return CommandTranslation(
                    cmd_id=cmd_id,
                    options={},
                    command_family="on_off",
                    optimistic_state_payload=payload_upper,
                ), None

            if mapping.ha_entity_type == "valve":
                return self._translate_valve_command(mapping, payload_upper)

            if mapping.ha_entity_type == "lock":
                # Exact payloads only (case-sensitive): no case folding on a lock.
                return self._translate_lock_command(mapping, payload)

            if barrier_mode(mapping) is not None:
                # Story 24.7 — portail / garage (D3 bis).
                return self._translate_barrier_command(mapping, parsed, payload_upper)

            if mapping.ha_entity_type == "cover":
                command_by_payload = {
                    "OPEN": "FLAP_UP",
                    "CLOSE": "FLAP_DOWN",
                    "STOP": "FLAP_STOP",
                }
                command_key = command_by_payload.get(payload_upper)
                if not command_key:
                    return None, "invalid_command_payload"
                cmd = commands.get(command_key)
                if cmd is None:
                    return None, "missing_action_command"
                try:
                    cmd_id = int(cmd.id)
                except (TypeError, ValueError):
                    return None, "missing_action_command"
                return CommandTranslation(cmd_id=cmd_id, options={}, command_family="cover_motion"), None

            return None, "invalid_command_payload"

        if parsed.channel == "brightness":
            slider = self._normalize_slider_payload(payload)
            if slider is None:
                return None, "invalid_command_payload"
            cmd = commands.get("LIGHT_SLIDER")
            if cmd is None:
                return None, "missing_action_command"
            try:
                cmd_id = int(cmd.id)
            except (TypeError, ValueError):
                return None, "missing_action_command"
            return CommandTranslation(
                cmd_id=cmd_id,
                options={"slider": str(slider)},
                command_family="slider",
            ), None

        if parsed.channel == "position":
            slider = self._normalize_slider_payload(payload)
            if slider is None:
                return None, "invalid_command_payload"
            cmd = commands.get("FLAP_SLIDER")
            if cmd is None:
                return None, "missing_action_command"
            try:
                cmd_id = int(cmd.id)
            except (TypeError, ValueError):
                return None, "missing_action_command"
            return CommandTranslation(
                cmd_id=cmd_id,
                options={"slider": str(slider)},
                command_family="slider",
            ), None

        return None, "invalid_command_topic"

    @staticmethod
    def _own_action(mapping: MappingResult, key: str, generic_type: str) -> Optional[int]:
        """Story 24.15 — id of the mapping's own action ``key`` of ``generic_type``, else None."""
        cmd = (mapping.commands or {}).get(key)
        if cmd is None or str(getattr(cmd, "type", "")).lower() != "action":
            return None
        if getattr(cmd, "generic_type", None) != generic_type:
            return None
        try:
            return int(cmd.id)
        except (TypeError, ValueError):
            return None

    @classmethod
    def _translate_thermostat_lock_command(
        cls,
        mapping: MappingResult,
        payload_upper: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """Story 24.15 (D4 A) — ON -> THERMOSTAT_SET_LOCK, OFF -> THERMOSTAT_SET_UNLOCK."""
        generic_type = {"ON": THERMOSTAT_SET_LOCK, "OFF": THERMOSTAT_SET_UNLOCK}.get(payload_upper)
        if generic_type is None:
            return None, "invalid_command_payload"
        cmd_id = cls._own_action(mapping, generic_type, generic_type)
        if cmd_id is None:
            return None, "missing_action_command"
        return CommandTranslation(cmd_id=cmd_id, options={}, command_family="on_off"), None

    @staticmethod
    def _climate_setpoint_slider(mapping: MappingResult, value: Any) -> Tuple[Optional[str], Optional[str]]:
        """Story 24.15 (D3) — setpoint value rounded to the 0.5 step, refused out of bounds.

        ``.`` or ``,`` decimal; not a finite number -> ``invalid_command_payload``; outside
        the bounds of the setpoint order (when both are known) -> ``setpoint_out_of_range``
        (never clipped: a value nobody asked for is never sent).
        """
        text = climate_number(value)
        if text is None:
            return None, "invalid_command_payload"
        rounded = math.floor(float(text) / SETPOINT_STEP + 0.5) * SETPOINT_STEP
        details = mapping.reason_details or {}
        low, high = details.get("min_temp"), details.get("max_temp")
        if isinstance(low, (int, float)) and isinstance(high, (int, float)) and low < high:
            if rounded < low or rounded > high:
                return None, "setpoint_out_of_range"
        return (str(int(rounded)) if float(rounded).is_integer() else str(rounded)), None

    def _translate_climate_command(
        self,
        mapping: MappingResult,
        parsed: ParsedTopic,
        raw_payload: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """Story 24.15 — setpoint (D3), mode ``heat`` / ``off`` (D1), preset (D1).

        Only the climate's own Jeedom commands are ever used; no order without its command
        (``missing_action_command``); payloads are exact (HA sends exactly what the discovery
        declares), anything else is refused.
        """
        caps = mapping.capabilities
        details = mapping.reason_details or {}
        payload = raw_payload.strip()

        if parsed.channel == COMMAND_CHANNEL_TEMPERATURE:
            slider, reason = self._climate_setpoint_slider(mapping, payload)
            if slider is None:
                return None, reason
            cmd_id = self._own_action(mapping, THERMOSTAT_SET_SETPOINT, THERMOSTAT_SET_SETPOINT)
            if cmd_id is None:
                return None, "missing_action_command"
            return CommandTranslation(
                cmd_id=cmd_id, options={"slider": slider}, command_family="climate_setpoint",
            ), None

        if parsed.channel == COMMAND_CHANNEL_MODE:
            if payload == "off":
                cmd_id = (
                    self._own_action(mapping, THERMOSTAT_SET_MODE_OFF, THERMOSTAT_SET_MODE)
                    if getattr(caps, "has_off", False) else None
                )
                if cmd_id is None:
                    return None, "missing_action_command"
                return CommandTranslation(cmd_id=cmd_id, options={}, command_family="climate_mode"), None
            if payload != "heat":
                return None, "invalid_command_payload"
            # D1 — « heat » from the stop: the current setpoint is sent again (the plugin goes
            # back to a manual setpoint, Homebridge parity); already heating: no order (it
            # would replace the current named mode by « no mode »).
            mode_cmd = (mapping.commands or {}).get(THERMOSTAT_MODE)
            off_name = details.get("off_mode_name") if getattr(caps, "has_off", False) else None
            # Last Jeedom event, else the topology value (same reader as the barrier, 24.7).
            current = climate_hvac_mode(self._last_known_barrier_value(parsed.eq_id, mode_cmd), off_name) \
                if mode_cmd is not None else None
            if current is None:
                return None, "mode_state_unknown"
            if current == "heat":
                return None, "mode_already_heat"
            setpoint_info = (mapping.commands or {}).get(THERMOSTAT_SETPOINT)
            if setpoint_info is None:
                return None, "setpoint_state_unknown"
            slider, reason = self._climate_setpoint_slider(
                mapping, self._last_known_barrier_value(parsed.eq_id, setpoint_info),
            )
            if slider is None:
                return None, reason if reason == "setpoint_out_of_range" else "setpoint_state_unknown"
            cmd_id = self._own_action(mapping, THERMOSTAT_SET_SETPOINT, THERMOSTAT_SET_SETPOINT)
            if cmd_id is None:
                return None, "missing_action_command"
            return CommandTranslation(
                cmd_id=cmd_id, options={"slider": slider}, command_family="climate_mode",
            ), None

        if parsed.channel == COMMAND_CHANNEL_PRESET:
            # Exact name (case-sensitive, no stripping): the preset is the command's name.
            if raw_payload == HA_PRESET_NONE:
                return None, "preset_none_refused"
            preset_commands = details.get("preset_commands") or {}
            if not getattr(caps, "has_presets", False) or raw_payload not in preset_commands:
                return None, "unknown_preset"
            wanted = preset_commands[raw_payload]
            for key, cmd in (mapping.commands or {}).items():
                if getattr(cmd, "id", None) == wanted and key == f"{THERMOSTAT_SET_MODE}_{wanted}":
                    cmd_id = self._own_action(mapping, key, THERMOSTAT_SET_MODE)
                    if cmd_id is not None:
                        return CommandTranslation(
                            cmd_id=cmd_id, options={}, command_family="climate_preset",
                        ), None
            return None, "missing_action_command"

        return None, "invalid_command_topic"

    @staticmethod
    def _translate_valve_command(
        mapping: MappingResult,
        payload_upper: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """Story 24.8 (D4) — valve OPEN / CLOSE -> the ON / OFF action of its own trio.

        The family comes from the mapping (``reason_details["valve_family"]``); only the
        trio's own commands are ever used, so no order is sent without its Jeedom command
        (AC4). No STOP and no position: anything else is refused.
        """
        family = (mapping.reason_details or {}).get("valve_family")
        suffix = {"OPEN": "ON", "CLOSE": "OFF"}.get(payload_upper)
        if suffix is None:
            return None, "invalid_command_payload"
        cmd = (mapping.commands or {}).get(f"{family}_{suffix}") if isinstance(family, str) else None
        if cmd is None or str(getattr(cmd, "type", "")).lower() != "action":
            return None, "missing_action_command"
        try:
            cmd_id = int(cmd.id)
        except (TypeError, ValueError):
            return None, "missing_action_command"
        return CommandTranslation(cmd_id=cmd_id, options={}, command_family="valve_open_close"), None

    @staticmethod
    def _translate_select_command(
        mapping: MappingResult, payload: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """story/select-mode — an option runs the action that writes it (exact payload, no folding).

        An action of sub-type ``select`` (``listValue``) receives the option as ``select``; any
        other payload, or an option whose action is not one of this select's commands, is refused.
        """
        option_commands = (mapping.reason_details or {}).get("option_commands") or {}
        entry = option_commands.get(payload)
        if not isinstance(entry, dict):
            return None, "invalid_command_payload"
        cmd_id = entry.get("cmd_id")
        own_ids = set()
        for cmd in (mapping.commands or {}).values():
            try:
                own_ids.add(int(cmd.id))
            except (TypeError, ValueError, AttributeError):
                continue
        if not isinstance(cmd_id, int) or isinstance(cmd_id, bool) or cmd_id not in own_ids:
            return None, "missing_action_command"
        select_value = entry.get("select")
        options = {"select": select_value} if isinstance(select_value, str) else {}
        return CommandTranslation(cmd_id=cmd_id, options=options, command_family="select_option"), None

    @staticmethod
    def _parse_alarm_payload(payload: str) -> Tuple[Optional[str], Optional[str]]:
        """FR49 — ``(action, code)`` of an alarm order.

        With a disarm code configured, the discovery's ``command_template`` sends
        ``{"action": …, "code": …}``; a bare action (``ARM_AWAY``) carries no code. Nothing
        here is ever logged: the code only feeds the constant-time comparison.
        """
        text = payload.strip()
        if text.startswith("{"):
            try:
                data = json.loads(text)
            except ValueError:
                return None, None
            if not isinstance(data, dict) or not isinstance(data.get("action"), str):
                return None, None
            code = data.get("code")
            return data["action"].strip(), code if isinstance(code, str) else None
        return text, None

    @staticmethod
    def _translate_alarm_command(
        mapping: MappingResult,
        payload: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """FR49 (CC-64) — ``ARM_HOME`` / ``ARM_AWAY`` / ``ARM_NIGHT`` / ``DISARM``.

        - armements : la commande de mode désignée par ``SetModePresent`` / ``SetModeAbsent`` /
          ``SetModeNuit`` (retenue par le mapper : action ALARM_SET_MODE de l'équipement) ; sans
          aucune, ALARM_ARMED / ALARM_ENABLE arme en ``armed_away`` ; un armement non annoncé
          dans ``supported_features`` est refusé ;
        - ``DISARM`` : ALARM_RELEASED, ou ALARM_DISABLE pour un virtuel ; avec un code configuré,
          le code reçu doit lui être égal (``hmac.compare_digest``), sinon refus ;
        - jamais d'état supposé : Home Assistant attend l'état relu.
        """
        action, code = CommandSynchronizer._parse_alarm_payload(payload)
        if action is None:
            return None, "invalid_command_payload"
        commands = mapping.commands or {}
        target_state: Optional[str] = None
        if action == ALARM_PAYLOAD_DISARM:
            if alarm_code_configured():
                # Revue de 12.4 : un code enregistré mais illisible refuse tout désarmement ;
                # après 5 codes faux, l'équipement est verrouillé 5 minutes.
                if alarm_code_unreadable():
                    return None, "alarm_code_unreadable"
                lockout = _alarm_code.ALARM_LOCKOUT
                eq_key = getattr(mapping, "jeedom_eq_id", None)
                if lockout.is_locked(eq_key):
                    return None, "alarm_code_locked"
                if code is None or code == "":
                    return None, "alarm_code_missing"
                if not alarm_code_matches(code):
                    lockout.record_failure(eq_key)
                    return None, "alarm_code_invalid"
                lockout.record_success(eq_key)
            cmd = alarm_disarm_command(commands)
            family = "alarm_disarm"
        elif action in ALARM_ARM_PAYLOADS:
            cmd = alarm_arm_targets(commands).get(ALARM_ARM_PAYLOADS[action])
            family = "alarm_arm"
            if is_mode_command(cmd):
                # Story 12.5 — cible de mode : la lecture fraîche décidera (``_resolve_alarm_same_mode``).
                target_state = ALARM_ARM_PAYLOADS[action]
        else:
            return None, "invalid_command_payload"
        if cmd is None:
            return None, "missing_action_command"
        own_ids = set()
        for own in commands.values():
            try:
                own_ids.add(int(own.id))
            except (TypeError, ValueError, AttributeError):
                continue
        try:
            cmd_id = int(cmd.id)
        except (TypeError, ValueError):
            return None, "missing_action_command"
        if cmd_id not in own_ids:
            return None, "missing_action_command"
        return CommandTranslation(
            cmd_id=cmd_id, options={}, command_family=family, alarm_target_state=target_state,
        ), None

    async def _fresh_alarm_read(self, cmd_id: int) -> Tuple[bool, Any]:
        """Story 12.5 — lecture fraîche d'une info d'alarme ; toute exception = lecture en échec."""
        try:
            return await self._read_info_value(cmd_id)
        except asyncio.CancelledError:
            raise
        except Exception:
            return False, None

    async def _alarm_arm_refusal(self, mapping: MappingResult) -> Optional[str]:
        """Story 12.5 — motif de refus d'un armement, ou None quand il peut partir.

        Lecture fraîche de Statut (``ALARM_STATE``) et d'Immédiat (logicalId ``immediatState``), en
        parallèle (revue m3 : délai maximal = un délai de requête du démon, 2 s par défaut, au lieu
        de deux) ; résultats évalués dans l'ordre Statut puis Immédiat, donc identiques à une
        lecture l'une après l'autre :
        - Statut = 1 : ``alarm_arm_refused_triggered`` (prioritaire) ; Immédiat = 1 :
          ``alarm_arm_refused_pending`` ;
        - valeur vide (info jamais écrite, par exemple un virtuel) : ``alarm_arm_refused_state_empty``
          (revue I-a : le refus se répète tant que l'info n'a pas de valeur) ;
        - lecture en échec, valeur null ou illisible : ``alarm_arm_refused_state_unreadable``. Le
          refus est le choix sûr : armer une alarme dont on ne sait pas si elle est déclenchée
          pourrait annuler un déclenchement sans code ; l'utilisateur peut réessayer ;
        - plugin alarm sans info Statut identifiable (ni generic type ``ALARM_STATE``, ni logicalId
          ``state``) : ``alarm_arm_refused_no_status_info`` (revue m1 : un generic type retiré ne
          contourne pas ce contrôle).
        Une info absente d'une alarme hors plugin alarm (virtuel sans Statut ni Immédiat) n'est pas
        lue : rien à vérifier, ce n'est pas une lecture en échec. Il reste une fenêtre inévitable
        entre cette lecture et l'envoi de l'ordre (revue m2) : un déclenchement survenu entre les
        deux n'est pas vu.
        """
        commands = mapping.commands or {}
        status_id = self._coerce_int(getattr(commands.get("ALARM_STATE"), "id", None))
        immediate_id = self._coerce_int(getattr(commands.get("ALARM_IMMEDIATE_STATE"), "id", None))
        if self._is_alarm_plugin(mapping):
            if status_id is None:
                status_id = self._alarm_plugin_status_id(mapping)
            if status_id is None:
                return "alarm_arm_refused_no_status_info"
        checks = [
            (cmd_id, reason)
            for cmd_id, reason in (
                (status_id, "alarm_arm_refused_triggered"),
                (immediate_id, "alarm_arm_refused_pending"),
            )
            if cmd_id is not None
        ]
        if not checks:
            return None
        reads = await asyncio.gather(*(self._fresh_alarm_read(cmd_id) for cmd_id, _reason in checks))
        for (_cmd_id, reason), (ok, raw) in zip(checks, reads):
            if ok and raw is not None and not isinstance(raw, bool) and str(raw).strip() == "":
                return "alarm_arm_refused_state_empty"
            flag = _alarm_flag(raw) if ok else None
            if flag is None:
                return "alarm_arm_refused_state_unreadable"
            if flag is True:
                return reason
        return None

    def _topology_eq(self, mapping: MappingResult) -> Any:
        topology = self._app.get("topology") if hasattr(self._app, "get") else None
        eq_logics = getattr(topology, "eq_logics", None)
        if not isinstance(eq_logics, Mapping):
            return None
        return eq_logics.get(getattr(mapping, "jeedom_eq_id", None))

    def _is_alarm_plugin(self, mapping: MappingResult) -> bool:
        """Revue m1 — équipement du plugin alarm : type lu dans la topologie, ou info Immédiat retenue
        (le mapper ne la retient que pour ce plugin)."""
        eq = self._topology_eq(mapping)
        if eq is not None and str(getattr(eq, "eq_type_name", "") or "") == ALARM_PLUGIN:
            return True
        return "ALARM_IMMEDIATE_STATE" in (mapping.commands or {})

    def _alarm_plugin_status_id(self, mapping: MappingResult) -> Optional[int]:
        """Revue m1 — Statut du plugin alarm retrouvé par son logicalId ``state`` (info binaire)."""
        eq = self._topology_eq(mapping)
        for cmd in getattr(eq, "cmds", None) or []:
            if (
                getattr(cmd, "logical_id", None) == ALARM_STATUS_LOGICAL_ID
                and str(getattr(cmd, "type", "") or "").lower() == "info"
                and "binary" in str(getattr(cmd, "sub_type", "") or "").lower()
            ):
                return self._coerce_int(getattr(cmd, "id", None))
        return None

    def _republish_alarm_state(self, mapping: MappingResult) -> None:
        """Story 12.5 — après un armement refusé, HA relit l'état réel déjà publié (retained)."""
        state_sync = self._app.get("state_synchronizer") if hasattr(self._app, "get") else None
        republish = getattr(state_sync, "republish_last_alarm_state", None)
        topic = (mapping.reason_details or {}).get("state_topic")
        if callable(republish) and isinstance(topic, str) and topic:
            try:
                republish(topic)
            except Exception:
                _LOGGER.warning("[SYNC-CMD] eq_id=%s reason_code=alarm_state_republish_failed",
                                getattr(mapping, "jeedom_eq_id", "-"))

    async def _resolve_alarm_same_mode(
        self,
        mapping: MappingResult,
        eq_id: int,
        topic: str,
        translation: CommandTranslation,
    ) -> Optional[CommandTranslation]:
        """Story 12.5 — armement dont le mode visé est peut-être déjà le mode courant.

        Le cœur Jeedom ignore une action dont l'info liée est déjà dans l'état visé
        (``alreadyInState``) : la commande de mode, liée à l'info Mode, ne fait rien quand ce mode
        est déjà le mode courant, et l'alarme désarmée le reste. Lecture fraîche (``cmd::execCmd``
        sur l'info, sans effet) de Mode, puis d'Actif seulement si le mode correspond. « Mode
        correspond » = la valeur relue, le libellé de la clé SetMode* et le nom de la commande de
        mode visée sont égaux une fois normalisés (revue I1 : sinon, comportement de 12.4) :

        - Mode = mode visé et Actif = 0 : commande d'activation (ALARM_ARMED / ALARM_ENABLE),
          qui arme dans le mode courant ; sans elle, commande de mode + WARNING ;
        - Mode = mode visé et Actif = 1 : déjà armée dans ce mode, rien n'est envoyé (None) ;
        - tout autre cas (autre mode, valeur illisible, null, vide, lecture en échec, libellé
          absent) : la traduction est rendue telle quelle (comportement de 12.4).

        Jamais de décision sur une valeur mémorisée : une valeur ancienne pourrait activer l'alarme
        dans un autre mode que celui demandé. Aucun libellé ni valeur lue n'est journalisé.
        """
        commands = mapping.commands or {}
        wanted = normalize_alarm_mode_label(alarm_mode_labels(mapping).get(translation.alarm_target_state))
        # Revue de 12.5 (I1) — le libellé de la clé SetMode* doit aussi être le nom de la commande de
        # mode visée : une configuration Homebridge incohérente garde le comportement de 12.4.
        target_cmd = next(
            (c for c in commands.values() if self._coerce_int(getattr(c, "id", None)) == translation.cmd_id),
            None,
        )
        target_name = normalize_alarm_mode_label(getattr(target_cmd, "name", None))
        mode_cmd_id = self._coerce_int(getattr(commands.get("ALARM_MODE"), "id", None))
        enable_cmd_id = self._coerce_int(getattr(commands.get("ALARM_ENABLE_STATE"), "id", None))
        if wanted is not None and target_name != wanted:
            # Revue m4 — repli I1 : libellé de la clé et nom de la commande visée ne concordent pas.
            self._log_cmd(
                logging.INFO,
                eq_id=eq_id,
                topic=topic,
                reason_code="alarm_same_mode_config_mismatch",
                action="translate_command",
            )
            return translation
        if wanted is None or mode_cmd_id is None or enable_cmd_id is None:
            return translation

        ok, mode_value = await self._fresh_alarm_read(mode_cmd_id)
        if not ok or normalize_alarm_mode_label(mode_value) != wanted:
            return translation
        ok, enable_value = await self._fresh_alarm_read(enable_cmd_id)
        active = _alarm_flag(enable_value) if ok else None
        if active is True:
            self._log_cmd(
                logging.INFO,
                eq_id=eq_id,
                topic=topic,
                reason_code="alarm_already_armed_in_mode",
                action="skip_command",
            )
            return None
        if active is not False:
            return translation
        enable_cmd = alarm_enable_command(commands)
        own_ids = {self._coerce_int(getattr(own, "id", None)) for own in commands.values()}
        enable_id = self._coerce_int(getattr(enable_cmd, "id", None))
        if enable_id is None or enable_id not in own_ids:
            self._log_cmd(
                logging.WARNING,
                eq_id=eq_id,
                topic=topic,
                reason_code="alarm_same_mode_without_enable_command",
                action="execute_command",
                detail="mode_deja_courant_ordre_peut_etre_ignore_par_jeedom",
            )
            return translation
        self._log_cmd(
            logging.INFO,
            eq_id=eq_id,
            topic=topic,
            reason_code="alarm_same_mode_enable",
            action="translate_command",
            cmd_id=enable_id,
        )
        return replace(translation, cmd_id=enable_id, alarm_target_state=None)

    @staticmethod
    def _translate_lock_command(
        mapping: MappingResult,
        payload: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """Story 24.9 (D2, AC4) — lock ``LOCK`` / ``UNLOCK`` -> ``LOCK_CLOSE`` / ``LOCK_OPEN``.

        Only the exact discovery payloads are accepted (``payload_lock`` / ``payload_unlock``,
        case-sensitive); ``OPEN`` (no ``payload_open`` published) and anything else are
        refused. Only the lock's own action commands are used: no ``LOCK_OPEN`` command, no
        unlock order is ever sent (``missing_action_command``).
        """
        key = {"LOCK": "LOCK_CLOSE", "UNLOCK": "LOCK_OPEN"}.get(payload)
        if key is None:
            return None, "invalid_command_payload"
        cmd = (mapping.commands or {}).get(key)
        if (
            cmd is None
            or str(getattr(cmd, "type", "")).lower() != "action"
            or getattr(cmd, "generic_type", None) != key
        ):
            return None, "missing_action_command"
        try:
            cmd_id = int(cmd.id)
        except (TypeError, ValueError):
            return None, "missing_action_command"
        return CommandTranslation(cmd_id=cmd_id, options={}, command_family="lock_lock_unlock"), None

    @staticmethod
    def _translate_button_command(
        mapping: MappingResult,
        payload: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """Story 24.12 — a press on an equipment button runs ITS Jeedom action, once.

        - only ``PRESS`` triggers, compared exactly on the raw payload (no strip, no case
          folding); the discovery publishes no ``payload_press`` (P3);
        - D-sensibles: a mapping carrying ``barrier_mode`` / ``valve_family`` (override of a
          24.7 cover or 24.8 valve) or any command whose generic type starts with one
          of ``BUTTON_SENSITIVE_GENERIC_TYPE_PREFIXES`` is refused; the prefix scan covers
          EVERY command of the mapping (info and action, any sub-type), before the
          candidate filter (R2, P4)
          (``button_sensitive_family_refused``, WARNING), never executed;
        - only the button's own commands are considered, and among them only ``action``
          commands of sub-type ``other`` (a press has no value to give a slider, a
          message, a colour or a list); an ``info`` command is never executed;
        - exactly one such action is required: none -> ``missing_action_command``,
          several (e.g. a switch forced to button: ON and OFF) -> ``ambiguous_button_action``,
          never guessed.
        """
        if payload != _BUTTON_PAYLOAD_PRESS:
            return None, "invalid_command_payload"

        eq_id = getattr(mapping, "jeedom_eq_id", None)
        reason_details = mapping.reason_details or {}
        for key in BUTTON_SENSITIVE_REASON_DETAILS_KEYS:
            if reason_details.get(key) is not None:
                _LOGGER.warning(
                    "[SYNC-CMD] eq_id=%s reason_code=button_sensitive_family_refused "
                    "action=reject_command cmd_id=- generic_type=- marker=%s",
                    eq_id, key,
                )
                return None, "button_sensitive_family_refused"

        # R2 (P4) — every command of the mapping is scanned (info and action, any
        # sub-type) BEFORE the candidate filter: an untyped action next to a LOCK_STATE /
        # IRRIG_STATE info belongs to a sensitive device and is refused as well.
        for cmd in sorted((mapping.commands or {}).values(), key=lambda c: str(getattr(c, "id", ""))):
            generic_type = str(getattr(cmd, "generic_type", "") or "")
            if generic_type.upper().startswith(BUTTON_SENSITIVE_GENERIC_TYPE_PREFIXES):
                _LOGGER.warning(
                    "[SYNC-CMD] eq_id=%s reason_code=button_sensitive_family_refused "
                    "action=reject_command cmd_id=%s generic_type=%s",
                    eq_id, getattr(cmd, "id", "-"), generic_type,
                )
                return None, "button_sensitive_family_refused"

        candidates: Dict[int, str] = {}
        for cmd in (mapping.commands or {}).values():
            if str(getattr(cmd, "type", "") or "").lower() != "action":
                continue
            if str(getattr(cmd, "sub_type", "") or "").lower() not in _BUTTON_PRESSABLE_SUB_TYPES:
                continue
            try:
                candidates[int(cmd.id)] = str(getattr(cmd, "generic_type", "") or "")
            except (TypeError, ValueError):
                continue
        if not candidates:
            return None, "missing_action_command"
        if len(candidates) > 1:
            return None, "ambiguous_button_action"
        return CommandTranslation(
            cmd_id=next(iter(candidates)), options={}, command_family="button_press",
        ), None

    def _translate_barrier_command(
        self,
        mapping: MappingResult,
        parsed: ParsedTopic,
        payload_upper: str,
    ) -> Tuple[Optional[CommandTranslation], Optional[str]]:
        """Story 24.7 (D3 bis) — OPEN / CLOSE of a gate or garage ``cover``.

        - ``toggle_on_state`` (``GB_TOGGLE`` present; ``GB_OPEN`` / ``GB_CLOSE`` ignored): the
          translation only names the toggle; the guard runs in ``_guard_barrier_toggle``
          right before sending, on a FRESH Jeedom read (I3), behind the in-flight lock (B1).
        - ``direct`` (``GB_OPEN`` + ``GB_CLOSE``, no toggle): guarded by the last known state
          (OPEN refused from open / opening, CLOSE from closed / closing, unknown refused).
        No stop (no ``GB_STOP`` command, discovery publishes ``payload_stop: null``).
        """
        commands = mapping.commands or {}
        if payload_upper not in ("OPEN", "CLOSE"):
            if payload_upper == "STOP":
                return None, "missing_action_command"
            return None, "invalid_command_payload"

        state_cmd = next((c for c in commands.values() if is_barrier_state_command(c)), None)
        if state_cmd is None:
            return None, "barrier_without_state"

        mode = barrier_mode(mapping)
        if mode == "toggle_on_state":
            cmd = commands.get("GB_TOGGLE")
            if cmd is None:
                return None, "missing_action_command"
            family = "barrier_toggle"
        else:
            cmd = commands.get("GB_OPEN") if payload_upper == "OPEN" else commands.get("GB_CLOSE")
            if cmd is None:
                return None, "missing_action_command"
            raw_value = self._last_known_barrier_value(parsed.eq_id, state_cmd)
            state = barrier_state(raw_value)
            if state not in _BARRIER_DIRECT_ALLOWED[payload_upper]:
                reason = _barrier_refusal_reason(payload_upper, state)
                self._log_barrier_refusal(parsed.eq_id, reason, payload_upper, state, raw_value)
                return None, reason
            family = "cover_motion"

        try:
            cmd_id = int(cmd.id)
        except (TypeError, ValueError):
            return None, "missing_action_command"
        return CommandTranslation(cmd_id=cmd_id, options={}, command_family=family), None

    def _log_barrier_refusal(
        self, eq_id: int, reason: str, requested: str, state: Optional[str], raw_value: Any,
    ) -> None:
        self._log_cmd(
            logging.WARNING,
            eq_id=eq_id,
            topic=f"jeedom2ha/{eq_id}/set",
            reason_code=reason,
            action="refuse_barrier_order",
            requested=requested,
            last_state=state or "unknown",
            raw_value=raw_value,
        )

    def _barrier_state_cmd(self, mapping: MappingResult) -> Any:
        return next(
            (c for c in (mapping.commands or {}).values() if is_barrier_state_command(c)), None
        )

    def _barrier_lock_refusal(self, eq_id: int) -> Optional[str]:
        """B1 / I-1 / I-2 / 24.19 D2 — refusal reason while a previous toggle of ``eq_id`` holds the lock.

        - guard still running (``sent_at`` None): ``barrier_toggle_in_flight``;
        - sent from a safe state: released ONLY by the expected effect (OPEN: 254/255, CLOSE:
          252/0) received after the send; a movement already under way (252 / 254) also
          accepts the stop (253) as a releasing effect; any other event (late older value, out
          of table, empty) keeps the lock;
        - sent from an uncertain state (253 or out of table): released by ANY state of the table
          that differs from the state read at send time, received after the send;
        - before the delay: ``barrier_toggle_in_flight``;
        - after the delay without a releasing event: NOT released (``barrier_no_effect``)
          until an event received after the delay differs from the state read at send time.

        Relecture de #425 — each rule is also applied AT RECEPTION of every event
        (``_on_barrier_state_event``): a releasing event stays acquired even if a later event
        (e.g. a stop by another means) brings the state back to a non-releasing value.
        """
        lock = self._barrier_in_flight().get(eq_id)
        if lock is None:
            return None
        if lock.sent_at is None:
            return "barrier_toggle_in_flight"
        if lock.released:
            self._barrier_in_flight().pop(eq_id, None)
            return None
        event_state = self._barrier_event_state_since(eq_id, lock)
        if self._barrier_releases(lock, event_state):
            self._barrier_in_flight().pop(eq_id, None)
            return None
        if time.monotonic() < float(lock.expires_at or 0.0):
            return "barrier_toggle_in_flight"
        # Relecture 3 (résidu I-2) : après le délai, seul un événement reçu APRÈS l'expiration peut
        # libérer le verrou ; un événement antérieur et retardé (ex. 252 arrivé juste après un OPEN)
        # ne doit pas le lever à l'expiration.
        late_state = self._barrier_event_state_since(eq_id, lock, since=float(lock.expires_at or 0.0))
        if late_state is not None and late_state != lock.sent_state:
            self._barrier_in_flight().pop(eq_id, None)
            return None
        return "barrier_no_effect"

    @staticmethod
    def _barrier_releases(lock: _BarrierToggleInFlight, event_state: Optional[str]) -> bool:
        """Story 24.19 (D2) — does this state, received after the send, release the lock?"""
        if event_state is None:
            return False
        if lock.uncertain:
            return event_state != lock.sent_state
        if event_state in _BARRIER_EXPECTED_EFFECT[lock.requested]:
            return True
        return event_state == "stopped" and lock.sent_state in ("opening", "closing")

    def _barrier_event_state_since(
        self, eq_id: int, lock: _BarrierToggleInFlight, since: Optional[float] = None
    ) -> Optional[str]:
        """Barrier state of the last Jeedom event received AFTER the send (or after ``since``), else None."""
        return self._barrier_event_since(eq_id, lock, since)[0]

    def _barrier_event_since(
        self, eq_id: int, lock: _BarrierToggleInFlight, since: Optional[float] = None
    ) -> Tuple[Optional[str], Any]:
        """``(state, raw value)`` of the last Jeedom event received AFTER the send (or ``since``)."""
        state_sync = self._app.get("state_synchronizer") if hasattr(self._app, "get") else None
        reader = getattr(state_sync, "last_event", None)
        if not callable(reader) or lock.state_cmd_id is None:
            return None, None
        try:
            event = reader(eq_id, lock.state_cmd_id)
        except Exception:
            return None, None
        if not (isinstance(event, tuple) and len(event) == 2):
            return None, None
        if lock.sent_at is None or not event[0] > lock.sent_at:
            return None, None
        if since is not None and not event[0] > since:
            return None, None
        return barrier_state(event[1]), event[1]

    def _ensure_barrier_event_capture(self) -> None:
        """Relecture de #425 — subscribe once to the events received by the state synchronizer."""
        state_sync = self._app.get("state_synchronizer") if hasattr(self._app, "get") else None
        register = getattr(state_sync, "add_event_listener", None)
        if not callable(register) or getattr(self, "_barrier_capture_source", None) is state_sync:
            return
        register(self._on_barrier_state_event)
        self._barrier_capture_source = state_sync

    def _on_barrier_state_event(self, eq_id: int, cmd_id: int, received_at: float, value: Any) -> None:
        """Relecture de #425 — apply the release rules (D2, after-delay) to an event as it arrives.

        Memory only: no Jeedom call, no order. An event received before the send, or outside
        the table, captures nothing.
        """
        lock = self._barrier_in_flight().get(eq_id)
        if lock is None or lock.sent_at is None or lock.state_cmd_id != cmd_id:
            return
        if not received_at > lock.sent_at:
            return
        state = barrier_state(value)
        if state is None:
            return
        if lock.first_event is None:
            lock.first_event = (state, value)
        if self._barrier_releases(lock, state) or (
            received_at > float(lock.expires_at or 0.0) and state != lock.sent_state
        ):
            lock.released = True

    def _barrier_watchers(self) -> Dict[int, "asyncio.Task[None]"]:
        watchers = getattr(self, "_barrier_watch_tasks", None)
        if watchers is None:
            watchers = {}
            self._barrier_watch_tasks = watchers
        return watchers

    def _start_barrier_direction_watch(self, eq_id: int, lock: _BarrierToggleInFlight) -> None:
        """Story 24.19 (D4) — one look-out per uncertain / moving send; replaces the previous one."""
        watchers = self._barrier_watchers()
        previous = watchers.pop(eq_id, None)
        if previous is not None:
            previous.cancel()
        task = asyncio.ensure_future(self._barrier_direction_watch(eq_id, lock))
        watchers[eq_id] = task

    async def _barrier_direction_watch(self, eq_id: int, lock: _BarrierToggleInFlight) -> None:
        """Story 24.19 (D4) — log, once, a first table event running against the request.

        Reads memory only: the first table event captured at reception (relecture de #425,
        remarque Codex), else ``state_synchronizer.last_event``. No Jeedom call, no order, never
        a retoggle. Ends at the first event of the table received after the send, at the end
        of the lock window, or when the daemon stops.
        """
        try:
            while True:
                if lock.first_event is not None:
                    state, raw_value = lock.first_event
                else:
                    state, raw_value = self._barrier_event_since(eq_id, lock)
                if state is not None:
                    if state in _BARRIER_CONTRARY[lock.requested]:
                        self._log_cmd(
                            logging.WARNING,
                            eq_id=eq_id,
                            topic=f"jeedom2ha/{eq_id}/set",
                            reason_code="barrier_direction_mismatch",
                            action="observe_barrier_direction",
                            requested=lock.requested,
                            last_state=state,
                            raw_value=raw_value,
                        )
                    return
                if time.monotonic() >= float(lock.expires_at or 0.0):
                    return
                await asyncio.sleep(BARRIER_DIRECTION_WATCH_INTERVAL_S)
        finally:
            watchers = self._barrier_watchers()
            if watchers.get(eq_id) is asyncio.current_task():
                watchers.pop(eq_id, None)

    def _barrier_in_flight(self) -> Dict[int, _BarrierToggleInFlight]:
        locks = getattr(self, "_barrier_in_flight_locks", None)
        if locks is None:
            locks = {}
            self._barrier_in_flight_locks = locks
        return locks

    async def _guard_barrier_toggle(
        self, mapping: MappingResult, eq_id: int, requested: str,
    ) -> Optional[str]:
        """B1 + I3 + I-3 — returns a refusal reason, or None when the toggle may be sent now.

        Atomic per equipment: the lock check and the arming of the "in progress" marker run
        with no await in between, so two concurrent orders cannot both pass. The marker is
        removed on refusal; on success it becomes the in-flight lock BEFORE the RPC, so a
        timeout / RPC error of the send still locks the equipment.
        """
        refusal = self._barrier_lock_refusal(eq_id)
        if refusal is not None:
            self._log_barrier_refusal(eq_id, refusal, requested, None, None)
            return refusal
        locks = self._barrier_in_flight()
        marker = _BarrierToggleInFlight(requested=requested)
        locks[eq_id] = marker

        def _refuse(reason: str, state: Optional[str], raw: Any) -> str:
            if locks.get(eq_id) is marker:
                locks.pop(eq_id, None)
            self._log_barrier_refusal(eq_id, reason, requested, state, raw)
            return reason

        state_cmd = self._barrier_state_cmd(mapping)
        state_cmd_id = self._coerce_int(getattr(state_cmd, "id", None))
        if state_cmd_id is None:
            return _refuse("barrier_without_state", None, None)
        try:
            ok, raw_value = await self._read_info_value(state_cmd_id)
        except asyncio.CancelledError:
            # Nothing was sent: never leave a stale "in progress" marker behind.
            if locks.get(eq_id) is marker:
                locks.pop(eq_id, None)
            raise
        except Exception:
            ok, raw_value = False, None
        if not ok:
            return _refuse("barrier_state_read_failed", None, None)
        state = barrier_state(raw_value)
        if state not in _BARRIER_TOGGLE_ALLOWED[requested]:
            return _refuse(_barrier_refusal_reason(requested, state), state, raw_value)
        now = time.monotonic()
        marker.state_cmd_id = state_cmd_id
        marker.sent_state = state
        marker.sent_at = now
        marker.expires_at = now + float(BARRIER_TOGGLE_IN_FLIGHT_TIMEOUT_S)
        marker.uncertain = state in (None, "stopped")
        self._ensure_barrier_event_capture()
        if marker.uncertain:
            # Story 24.19 (D4) — direction delegated to the Jeedom logic: say so before the send.
            self._log_cmd(
                logging.WARNING,
                eq_id=eq_id,
                topic=f"jeedom2ha/{eq_id}/set",
                reason_code="barrier_direction_delegated",
                action="send_barrier_toggle_uncertain",
                requested=requested,
                last_state=state or "unknown",
                raw_value=raw_value,
            )
        if marker.uncertain or state in ("opening", "closing"):
            self._start_barrier_direction_watch(eq_id, marker)
        return None

    @staticmethod
    def _coerce_int(value: Any) -> Optional[int]:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    async def _read_info_value(self, cmd_id: int) -> Tuple[bool, Any]:
        """I3 — fresh read of a Jeedom info command through the API the daemon already uses.

        ``cmd::execCmd`` on an ``info`` command returns its value (``{"value": …}``) without
        acting on anything. Returns ``(False, None)`` on any failure (refusal upstream).
        """
        if not self._jeedom_api_endpoint or not self._jeedom_core_api_key:
            return False, None
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self._request_timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)
        request_payload = {
            "jsonrpc": "2.0",
            "id": "jeedom2ha-barrier-read",
            "method": "cmd::execCmd",
            "params": {
                "apikey": self._jeedom_core_api_key,
                "id": int(cmd_id),
                "options": {},
            },
        }
        try:
            assert self._session is not None
            async with self._session.post(self._jeedom_api_endpoint, json=request_payload) as response:
                if response.status != 200:
                    return False, None
                payload = await response.json(content_type=None)
        except Exception:
            return False, None
        if not isinstance(payload, Mapping) or payload.get("error"):
            return False, None
        result = payload.get("result")
        if isinstance(result, Mapping):
            result = result.get("value")
        if result is None:
            return False, None
        return True, result

    def _last_known_barrier_value(self, eq_id: int, state_cmd: Any) -> Any:
        """Last known barrier value: last Jeedom event received, else the topology value."""
        state_sync = self._app.get("state_synchronizer") if hasattr(self._app, "get") else None
        reader = getattr(state_sync, "last_event_value", None)
        if callable(reader):
            try:
                value = reader(eq_id, getattr(state_cmd, "id", None))
            except Exception:
                value = None
            if value is not None:
                return value
        return getattr(state_cmd, "current_value", None)

    def _normalize_slider_payload(self, payload: str) -> Optional[int]:
        if payload == "":
            return None
        try:
            value = int(payload)
        except (TypeError, ValueError):
            return None
        if value < 0 or value > 100:
            return None
        return value

    def _select_confirmation_policy(
        self,
        mapping: MappingResult,
        decision: PublicationDecision,
        translation: CommandTranslation,
    ) -> str:
        if mapping.ha_entity_type == "switch" and (mapping.reason_details or {}).get("thermostat_lock"):
            # Story 24.16 — « Verrouillage » d'un thermostat : jamais d'état supposé. C'est un
            # secondaire du climate, et la décision d'un secondaire (evaluate_equipment) ne porte
            # pas de state_topic : on lit le topic propre de l'interrupteur, celui sur lequel
            # StateSynchronizer publie THERMOSTAT_LOCK (``_candidate_state_topic``).
            own_topic = (mapping.reason_details or {}).get("state_topic")
            if own_topic and self._has_reliable_state(mapping, replace(decision, state_topic=own_topic)):
                return "real_state_confirmation"
            return "stateless"

        if translation.command_family == "on_off" and mapping.ha_entity_type in ("light", "switch"):
            if self._has_reliable_state(mapping, decision):
                return "real_state_confirmation"
            return "optimistic_controlled"

        if translation.command_family == "barrier_toggle" and mapping.ha_entity_type == "cover":
            # Story 24.7 — a toggle is only ever sent with a numeric barrier state.
            if self._has_reliable_state(mapping, decision):
                return "real_state_confirmation"
            return "stateless"

        if translation.command_family == "valve_open_close" and mapping.ha_entity_type == "valve":
            # Story 24.8 — ``optimistic: false`` at discovery: never an invented state.
            if self._has_reliable_state(mapping, decision):
                return "real_state_confirmation"
            return "stateless"

        if translation.command_family == "lock_lock_unlock" and mapping.ha_entity_type == "lock":
            # Story 24.9 — ``optimistic: false`` at discovery: never an invented state.
            if self._has_reliable_state(mapping, decision):
                return "real_state_confirmation"
            return "stateless"

        if mapping.ha_entity_type == "alarm_control_panel":
            # FR49 — no ``optimistic`` for an alarm: HA waits for the streamed state.
            if self._has_reliable_state(mapping, decision):
                return "real_state_confirmation"
            return "stateless"

        if translation.command_family in _CLIMATE_FAMILIES and mapping.ha_entity_type == "climate":
            # Story 24.15 — ``optimistic: false``: confirmed by the streamed channel, never invented.
            channel = (
                CLIMATE_CHANNEL_SETPOINT if translation.command_family == "climate_setpoint"
                else CLIMATE_CHANNEL_MODE
            )
            if self._has_reliable_climate_channel(mapping, decision, channel):
                return "real_state_confirmation"
            return "stateless"

        if translation.command_family == "cover_motion" and mapping.ha_entity_type == "cover":
            if self._has_reliable_state(mapping, decision):
                return "real_state_confirmation"
            return "stateless"

        return "stateless"

    def _has_reliable_state(self, mapping: MappingResult, decision: PublicationDecision) -> bool:
        if not getattr(decision, "state_topic", ""):
            return False

        state_sync = self._app.get("state_synchronizer") if hasattr(self._app, "get") else None
        if not self._is_state_sync_active(state_sync):
            return False

        # Scope-aware (Story 12.2): a type the synchronizer does NOT stream must not
        # be treated as reliable, else its optimistic publish is suppressed while no
        # real state ever arrives (regression). Streamed: switch, light, cover.
        if not self._state_sync_streams_type(state_sync, mapping.ha_entity_type):
            return False

        # Story 23.3 — reliability is evaluated per channel and shared with discovery
        # (``optimistic``) and StateSynchronizer through ``sync.readback``. Only the ON/OFF
        # (open/closed) channel decides whether the optimistic publish is suppressed:
        # a brightness / position info command alone never makes it reliable (Q4).
        return has_reliable_channel(mapping.ha_entity_type, mapping, CHANNEL_STATE)

    def _has_reliable_climate_channel(
        self, mapping: MappingResult, decision: PublicationDecision, channel: str,
    ) -> bool:
        """Story 24.15 — a climate channel streamed from a real Jeedom info command."""
        if not getattr(decision, "state_topic", ""):
            return False
        state_sync = self._app.get("state_synchronizer") if hasattr(self._app, "get") else None
        if not self._is_state_sync_active(state_sync):
            return False
        if not self._state_sync_streams_type(state_sync, mapping.ha_entity_type):
            return False
        return has_reliable_channel(mapping.ha_entity_type, mapping, channel)

    @staticmethod
    def _state_sync_streams_type(state_sync: Any, ha_type: Any) -> bool:
        """Whether the state sync actually streams reliable state for ``ha_type``.

        Backward-compatible: a synchronizer without ``streams_actionable_type``
        (older or fake services) keeps the prior behavior (an active sync is treated
        as reliable for the type). The real ``StateSynchronizer`` (Story 12.2)
        returns True for ``switch`` only, so light/cover keep their optimistic path.
        """
        checker = getattr(state_sync, "streams_actionable_type", None)
        if not callable(checker):
            return True
        try:
            return bool(checker(ha_type))
        except Exception:
            return False

    def _is_state_sync_active(self, state_sync: Any) -> bool:
        """Return True only when a state sync service is really active and usable."""
        if state_sync is None:
            return False

        explicit_flag = getattr(state_sync, "is_active", None)
        if callable(explicit_flag):
            try:
                return bool(explicit_flag())
            except Exception:
                return False
        if explicit_flag is not None:
            return bool(explicit_flag)

        task = getattr(state_sync, "_task", None)
        if task is None:
            return False
        if hasattr(task, "done"):
            try:
                if task.done():
                    return False
            except Exception:
                return False

        endpoint = getattr(state_sync, "_jeedom_api_endpoint", "")
        core_apikey = getattr(state_sync, "_jeedom_core_apikey", "")
        return bool(endpoint and core_apikey)

    def _publish_optimistic_state(
        self,
        eq_id: int,
        topic: str,
        decision: PublicationDecision,
        payload: str,
    ) -> None:
        state_topic = getattr(decision, "state_topic", None)
        if not state_topic or not str(state_topic).startswith("jeedom2ha/"):
            self._log_cmd(
                logging.WARNING,
                eq_id=eq_id,
                topic=topic,
                reason_code="missing_state_topic_runtime",
                action="skip_optimistic_state",
            )
            return

        ok = self._mqtt_bridge.publish_message(state_topic, payload, qos=1, retain=False)
        if ok:
            self._log_cmd(
                logging.INFO,
                eq_id=eq_id,
                topic=topic,
                reason_code="optimistic_controlled",
                action="publish_immediate_state",
                state_topic=state_topic,
            )
        else:
            self._log_cmd(
                logging.WARNING,
                eq_id=eq_id,
                topic=topic,
                reason_code="mqtt_publish_failed",
                action="publish_immediate_state",
                state_topic=state_topic,
            )

    async def _execute_exec_cmd(self, cmd_id: int, options: Dict[str, str]) -> bool:
        self._last_exec_error_reason = ""
        self._last_exec_error_detail = ""  # Story 24.13

        if not self._jeedom_api_endpoint or not self._jeedom_core_api_key:
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail("jeedom_api_not_configured")  # Story 24.13
            return False

        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self._request_timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)

        request_payload = {
            "jsonrpc": "2.0",
            "id": "jeedom2ha-command-sync",
            "method": "cmd::execCmd",
            "params": {
                "apikey": self._jeedom_core_api_key,
                "id": int(cmd_id),
                "options": dict(options),
            },
        }

        try:
            assert self._session is not None
            async with self._session.post(self._jeedom_api_endpoint, json=request_payload) as response:
                if response.status != 200:
                    self._last_exec_error_reason = "jeedom_rpc_error"
                    self._set_exec_error_detail(f"http_status={response.status}")  # Story 24.13
                    return False
                payload = await response.json(content_type=None)
        except asyncio.TimeoutError:
            self._last_exec_error_reason = "jeedom_rpc_timeout"
            self._set_exec_error_detail(_rpc_exception_detail())  # Story 24.13
            return False
        except aiohttp.ClientError:
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail(_rpc_exception_detail())  # Story 24.13
            return False
        except Exception:
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail(_rpc_exception_detail())  # Story 24.13
            return False

        if isinstance(payload, Mapping) and payload.get("error"):
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail(_rpc_error_payload_detail(payload.get("error")))  # Story 24.13
            return False

        return True

    async def _handle_scenario_command(self, scenario_id: int, topic: str) -> bool:
        """Handle a button press for a Jeedom scenario (Story 10.1)."""
        if not self._mqtt_bridge or not getattr(self._mqtt_bridge, "is_connected", False):
            self._log_cmd(logging.INFO, eq_id=f"scenario_{scenario_id}", topic=topic,
                          reason_code="mqtt_unavailable", action="reject_scenario_command")
            return False

        scenario_publications = self._app.get("scenario_publications", {}) if hasattr(self._app, "get") else {}
        decision = scenario_publications.get(scenario_id)
        if decision is None or not getattr(decision, "should_publish", False):
            self._log_cmd(logging.INFO, eq_id=f"scenario_{scenario_id}", topic=topic,
                          reason_code="unknown_runtime_entity", action="reject_scenario_command")
            return False

        # Story 24.14 (D1 A) — le bouton d'un scénario inactif reste publié (grisé) : un appui
        # qui l'atteint malgré tout est refusé sans aucun appel à Jeedom.
        if not getattr(decision, "active_or_alive", True):
            self._log_cmd(logging.INFO, eq_id=f"scenario_{scenario_id}", topic=topic,
                          reason_code="scenario_inactive", action="reject_scenario_command")
            return False

        executed = await self._execute_scenario_start(scenario_id)
        if not executed:
            reason = self._last_exec_error_reason or "jeedom_rpc_error"
            self._log_cmd(logging.WARNING, eq_id=f"scenario_{scenario_id}", topic=topic,
                          reason_code=reason, action="execute_scenario_command")
            return False

        self._log_cmd(logging.INFO, eq_id=f"scenario_{scenario_id}", topic=topic,
                      reason_code="scenario_started", action="execute_scenario_command")
        return True

    async def _execute_scenario_start(self, scenario_id: int) -> bool:
        """Call scenario::changeState run on Jeedom for a scenario button (Story 10.1)."""
        self._last_exec_error_reason = ""
        self._last_exec_error_detail = ""  # Story 24.13

        if not self._jeedom_api_endpoint or not self._jeedom_core_api_key:
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail("jeedom_api_not_configured")  # Story 24.13
            return False

        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=self._request_timeout)
            self._session = aiohttp.ClientSession(timeout=timeout)

        request_payload = {
            "jsonrpc": "2.0",
            "id": "jeedom2ha-scenario-start",
            "method": "scenario::changeState",
            "params": {
                "apikey": self._jeedom_core_api_key,
                "id": scenario_id,
                "state": "run",
            },
        }

        try:
            assert self._session is not None
            async with self._session.post(self._jeedom_api_endpoint, json=request_payload) as response:
                if response.status != 200:
                    self._last_exec_error_reason = "jeedom_rpc_error"
                    self._set_exec_error_detail(f"http_status={response.status}")  # Story 24.13
                    return False
                result = await response.json(content_type=None)
        except asyncio.TimeoutError:
            self._last_exec_error_reason = "jeedom_rpc_timeout"
            self._set_exec_error_detail(_rpc_exception_detail())  # Story 24.13
            return False
        except aiohttp.ClientError:
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail(_rpc_exception_detail())  # Story 24.13
            return False
        except Exception:
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail(_rpc_exception_detail())  # Story 24.13
            return False

        if isinstance(result, Mapping) and result.get("error"):
            self._last_exec_error_reason = "jeedom_rpc_error"
            self._set_exec_error_detail(_rpc_error_payload_detail(result.get("error")))  # Story 24.13
            return False

        return True

    def _log_cmd(
        self,
        level: int,
        eq_id: Any,
        topic: str,
        reason_code: str,
        action: str,
        **extra: Any,
    ) -> None:
        # Story 24.13 — the failed RPC's safe detail joins the existing WARNING line.
        if (
            reason_code in _RPC_ERROR_DETAIL_REASON_CODES
            and action in _RPC_ERROR_DETAIL_ACTIONS
            and self._last_exec_error_detail
            and "error_detail" not in extra
        ):
            extra["error_detail"] = self._last_exec_error_detail
        details = " ".join(f"{key}={value}" for key, value in extra.items())
        suffix = f" {details}" if details else ""
        _LOGGER.log(
            level,
            "[SYNC-CMD] eq_id=%s topic=%s reason_code=%s action=%s%s",
            eq_id,
            topic,
            reason_code,
            action,
            suffix,
        )

    def _set_exec_error_detail(self, raw: Any) -> None:
        """Story 24.13 — keep a masked, single-line, truncated detail of the last RPC failure."""
        self._last_exec_error_detail = _sanitize_rpc_error_detail(raw, (self._jeedom_core_api_key,))
