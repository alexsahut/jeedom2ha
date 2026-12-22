"""Story 24.19 — barrière en mode bascule : transmettre l'ordre comme Homebridge (D1 à D4).

Identifiants et noms synthétiques uniquement (CC-48). Couvre : la table état × ordre (AC1), STOP
inchangé (AC3), le verrou après un envoi incertain ou un mouvement transmis (AC5, AC6), l'absence
de toute seconde bascule (AC7), les deux lignes WARNING (AC8, AC9) et la garde atomique depuis 253
(AC10). Aucune tâche asyncio n'est laissée en suspens : chaque test attend ou annule la veille de
sens (``CommandSynchronizer.stop``).
"""
from __future__ import annotations

import asyncio
import logging
from unittest.mock import AsyncMock

import pytest

import sync.command as command_module
from sync.state import StateSynchronizer

from .test_story_24_7_portail_garage_cover import (
    GARAGE_ID,
    GATE_ID,
    _Bridge,
    _cmd_sync,
    _direct_eq,
    _gate_eq,
    _garage_eq,
    _map,
    _payload,
)

TOGGLE_ID = 70021        # GB_TOGGLE du garage
STATE_ID = 70022         # GARAGE_STATE du garage
TOPIC = f"jeedom2ha/{GARAGE_ID}/set"
SETTLE_S = 2.0           # borne d'attente d'une tâche de veille (jamais atteinte quand le code est juste)


@pytest.fixture(autouse=True)
def _fast_watch(monkeypatch):
    """La veille du sens contraire sonde vite pendant les tests."""
    monkeypatch.setattr(command_module, "BARRIER_DIRECTION_WATCH_INTERVAL_S", 0.001, raising=False)


@pytest.fixture
async def garage():
    """Garage à bascule, état relu injectable ; la veille éventuelle est annulée à la fin."""
    state_sync = StateSynchronizer(app={"publications": {}}, mqtt_bridge=_Bridge())
    sync, _bridge = _cmd_sync(_map(_garage_eq()), state_sync, fresh="0")
    yield sync, state_sync
    await sync.stop()


async def _order(sync, payload, fresh):
    sync._read_info_value = AsyncMock(return_value=(True, fresh))
    return await sync.handle_command_message(TOPIC, payload)


async def _event(state_sync, value):
    await state_sync.handle_state_message(GARAGE_ID, STATE_ID, value)


async def _watch_ended(sync):
    """Attend la fin de la veille du sens contraire (au premier événement de la table)."""
    tasks = list(sync._barrier_watchers().values())
    assert tasks, "aucune veille du sens contraire n'a été lancée"
    await asyncio.wait_for(asyncio.gather(*tasks), SETTLE_S)


def _count(caplog, needle):
    return sum(1 for record in caplog.records if needle in record.getMessage())


# --- 2.1 table D1 : 7 états × OPEN / CLOSE (AC1) ----------------------------------------

# (relecture, OPEN, CLOSE) ; chaque case : None = transmis, sinon code du refus.
D1_TABLE = [
    ("0", None, "barrier_already_closed"),
    ("252", None, "barrier_in_motion"),
    ("253", None, None),
    ("254", "barrier_in_motion", None),
    ("255", "barrier_already_open", None),
    ("9", None, None),  # valeur hors table : transmis
]


def _d1_cases():
    for fresh, open_case, close_case in D1_TABLE:
        yield pytest.param("OPEN", fresh, open_case, id=f"OPEN-{fresh}")
        yield pytest.param("CLOSE", fresh, close_case, id=f"CLOSE-{fresh}")


@pytest.mark.parametrize("payload,fresh,refusal", list(_d1_cases()))
async def test_d1_table_toggle_mode(garage, caplog, payload, fresh, refusal):
    sync, _state_sync = garage
    with caplog.at_level(logging.INFO):
        ok = await _order(sync, payload, fresh)
    if refusal is None:
        assert ok is True
        sync._execute_exec_cmd.assert_awaited_once_with(TOGGLE_ID, {})
    else:
        assert ok is False
        sync._execute_exec_cmd.assert_not_awaited()
        assert f"reason_code={refusal} action=refuse_barrier_order" in caplog.text
        assert f"reason_code={refusal} action=reject_command" in caplog.text


@pytest.mark.parametrize("payload", ["OPEN", "CLOSE"])
async def test_d1_failed_fresh_read_is_refused_unchanged(garage, caplog, payload):
    sync, _state_sync = garage
    sync._read_info_value = AsyncMock(return_value=(False, None))
    with caplog.at_level(logging.INFO):
        assert await sync.handle_command_message(TOPIC, payload) is False
    sync._execute_exec_cmd.assert_not_awaited()
    assert "reason_code=barrier_state_read_failed" in caplog.text


def test_stopped_direction_code_is_no_longer_produced_by_the_toggle_table():
    assert all("stopped" in states for states in command_module._BARRIER_TOGGLE_ALLOWED.values())


@pytest.mark.parametrize("payload", ["OPEN", "CLOSE"])
async def test_gate_toggle_from_253_never_calls_gb_open_or_gb_close(payload):
    state_sync = StateSynchronizer(app={"publications": {}}, mqtt_bridge=_Bridge())
    sync, _bridge = _cmd_sync(_map(_gate_eq(state_value="253")), state_sync, fresh="253")
    try:
        assert await sync.handle_command_message(f"jeedom2ha/{GATE_ID}/set", payload) is True
        sync._execute_exec_cmd.assert_awaited_once_with(70013, {})  # GB_TOGGLE uniquement
    finally:
        await sync.stop()


# --- AC3 : STOP inchangé -----------------------------------------------------------------

@pytest.mark.parametrize("fresh", ["0", "253", "255"])
async def test_stop_is_refused_in_toggle_mode(garage, caplog, fresh):
    sync, _state_sync = garage
    sync._read_info_value = AsyncMock(return_value=(True, fresh))
    with caplog.at_level(logging.INFO):
        assert await sync.handle_command_message(TOPIC, "STOP") is False
    sync._execute_exec_cmd.assert_not_awaited()
    assert "reason_code=missing_action_command" in caplog.text
    assert not sync._barrier_in_flight()


async def test_stop_is_refused_in_direct_mode(caplog):
    sync, _bridge = _cmd_sync(_map(_direct_eq(state_value="253")))
    with caplog.at_level(logging.INFO):
        assert await sync.handle_command_message(f"jeedom2ha/{GATE_ID}/set", "STOP") is False
    sync._execute_exec_cmd.assert_not_awaited()
    assert "reason_code=missing_action_command" in caplog.text


def test_published_configuration_keeps_payload_stop_null():
    for eq in (_gate_eq(), _garage_eq()):
        assert _payload(_map(eq))["payload_stop"] is None


# --- 2.2 verrou après un envoi incertain (AC6) -----------------------------------------

@pytest.mark.parametrize("requested,sent_from,effect", [
    ("CLOSE", "253", "254"),  # l'exemple de la story : le sens opposé libère
    ("CLOSE", "253", "252"), ("CLOSE", "253", "0"), ("CLOSE", "253", "255"),
    ("OPEN", "253", "254"), ("OPEN", "253", "255"),
    ("OPEN", "253", "252"), ("OPEN", "253", "0"),
    ("OPEN", "9", "253"), ("CLOSE", "9", "0"), ("CLOSE", "9", "255"),  # hors table : tout état de la table
])
async def test_uncertain_send_lock_is_released_by_any_state_change(garage, requested, sent_from, effect):
    sync, state_sync = garage
    assert await _order(sync, requested, sent_from) is True
    await _event(state_sync, effect)
    assert await _order(sync, "OPEN", "0") is True
    assert sync._execute_exec_cmd.await_count == 2


@pytest.mark.parametrize("sent_from,late", [
    ("253", "253"),   # même état que celui lu à l'envoi
    ("253", "9"),     # hors table
    ("253", ""),
    ("253", None),
    ("9", "9"),       # envoyé hors table : une valeur hors table ne libère pas
])
async def test_uncertain_send_lock_is_kept_by_same_or_out_of_table_event(garage, caplog, sent_from, late):
    sync, state_sync = garage
    assert await _order(sync, "CLOSE", sent_from) is True
    await _event(state_sync, late)
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "CLOSE", "255") is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text
    assert sync._execute_exec_cmd.await_count == 1


async def test_uncertain_send_lock_ignores_an_event_older_than_the_send(garage, caplog):
    sync, state_sync = garage
    await _event(state_sync, "254")  # reçu AVANT l'envoi
    assert await _order(sync, "CLOSE", "253") is True
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "CLOSE", "255") is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text


async def test_uncertain_send_without_change_is_in_flight_then_no_effect(garage, monkeypatch, caplog):
    sync, state_sync = garage
    assert await _order(sync, "CLOSE", "253") is True
    await sync.stop()  # la veille n'est pas l'objet de ce test (et l'horloge est simulée)
    now = command_module.time.monotonic()
    with caplog.at_level(logging.WARNING):
        monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 30.0)
        assert await _order(sync, "CLOSE", "255") is False
        assert "reason_code=barrier_toggle_in_flight action=refuse_barrier_order" in caplog.text
        monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 61.0)
        assert await _order(sync, "CLOSE", "255") is False
        assert "reason_code=barrier_no_effect action=refuse_barrier_order" in caplog.text
        # Un événement de même état, reçu après l'expiration, ne libère pas.
        state_sync._pending_click_values[(GARAGE_ID, STATE_ID)] = (now + 62.0, "253")
        assert await _order(sync, "CLOSE", "255") is False
        # Un état de la table différent, reçu après l'expiration, libère.
        state_sync._pending_click_values[(GARAGE_ID, STATE_ID)] = (now + 63.0, "254")
        assert await _order(sync, "CLOSE", "255") is True
    assert sync._execute_exec_cmd.await_count == 2


# --- 2.3 verrou après un mouvement transmis (AC5) ---------------------------------------

@pytest.mark.parametrize("requested,fresh,effect", [
    ("OPEN", "252", "253"),   # l'installation arrête au lieu d'inverser : 253 libère
    ("OPEN", "252", "254"), ("OPEN", "252", "255"),
    ("CLOSE", "254", "253"),
    ("CLOSE", "254", "252"), ("CLOSE", "254", "0"),
])
async def test_moving_send_lock_is_released_by_the_effect_or_the_stop(garage, requested, fresh, effect):
    sync, state_sync = garage
    assert await _order(sync, requested, fresh) is True
    await _event(state_sync, effect)
    assert await _order(sync, "OPEN", "0") is True
    assert sync._execute_exec_cmd.await_count == 2


@pytest.mark.parametrize("requested,fresh,late", [
    ("OPEN", "252", "252"),  # valeur retardée identique à l'état lu
    ("OPEN", "252", "0"),
    ("OPEN", "252", "9"),
    ("CLOSE", "254", "254"),
    ("CLOSE", "254", "255"),
    ("CLOSE", "254", ""),
])
async def test_moving_send_lock_is_kept_by_other_values(garage, caplog, requested, fresh, late):
    sync, state_sync = garage
    assert await _order(sync, requested, fresh) is True
    await _event(state_sync, late)
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text
    assert sync._execute_exec_cmd.await_count == 1


async def test_moving_send_lock_ignores_a_stop_older_than_the_send(garage, caplog):
    sync, state_sync = garage
    await _event(state_sync, "253")  # valeur antérieure à l'envoi, arrivée en retard
    assert await _order(sync, "OPEN", "252") is True
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "OPEN", "252") is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text


@pytest.mark.parametrize("requested,fresh,effect", [("OPEN", "0", "254"), ("CLOSE", "255", "252")])
async def test_safe_send_lock_is_unchanged_a_stop_does_not_release_it(garage, caplog, requested, fresh, effect):
    # I-1 inchangé depuis un état sûr : seul l'effet attendu libère, 253 ne libère pas.
    sync, state_sync = garage
    assert await _order(sync, requested, fresh) is True
    await _event(state_sync, "253")
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text
    await _event(state_sync, effect)
    assert await _order(sync, requested, fresh) is True


# --- 2.4 aucun retoggle (AC7) -----------------------------------------------------------

@pytest.mark.parametrize("requested,fresh,events", [
    ("OPEN", "253", ["252", "0"]),       # sens contraire
    ("CLOSE", "253", ["254", "255"]),    # sens contraire
    ("OPEN", "252", ["253"]),            # arrêt après un mouvement transmis
    ("CLOSE", "254", ["253", "252"]),
    ("OPEN", "9", ["9", "254"]),
    ("OPEN", "253", []),                 # aucun effet
])
async def test_never_a_second_toggle_whatever_the_events(garage, requested, fresh, events):
    sync, state_sync = garage
    assert await _order(sync, requested, fresh) is True
    for value in events:
        await _event(state_sync, value)
    tasks = list(sync._barrier_watchers().values())
    if events and any(command_module.barrier_state(v) is not None for v in events):
        await asyncio.wait_for(asyncio.gather(*tasks), SETTLE_S)
    await asyncio.sleep(0.02)
    sync._execute_exec_cmd.assert_awaited_once_with(TOGGLE_ID, {})
    assert sync._execute_exec_cmd.await_count == 1


async def test_never_a_second_toggle_after_the_delay_expired(garage, monkeypatch):
    sync, _state_sync = garage
    assert await _order(sync, "OPEN", "253") is True
    await sync.stop()
    now = command_module.time.monotonic()
    monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 120.0)
    assert await _order(sync, "OPEN", "253") is False  # barrier_no_effect
    assert sync._execute_exec_cmd.await_count == 1


# --- 2.5 journaux (AC8, AC9) ------------------------------------------------------------

@pytest.mark.parametrize("requested,fresh,state_name", [
    ("CLOSE", "253", "stopped"), ("OPEN", "253", "stopped"),
    ("OPEN", "9", "unknown"), ("CLOSE", "9", "unknown"),
])
async def test_uncertain_send_writes_one_warning_before_the_send(garage, caplog, requested, fresh, state_name):
    sync, _state_sync = garage
    seen_at_send = {}

    async def _record(cmd_id, options):  # noqa: ARG001
        seen_at_send["text"] = caplog.text
        return True

    sync._execute_exec_cmd = AsyncMock(side_effect=_record)
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is True
    lines = [r for r in caplog.records if "action=send_barrier_toggle_uncertain" in r.getMessage()]
    assert len(lines) == 1
    assert lines[0].levelno == logging.WARNING
    message = lines[0].getMessage()
    assert "reason_code=barrier_direction_delegated" in message
    assert f"requested={requested}" in message
    assert f"last_state={state_name}" in message
    assert f"raw_value={fresh}" in message
    assert "action=send_barrier_toggle_uncertain" in seen_at_send["text"]  # émise avant l'envoi
    assert "reason_code=command_executed" in caplog.text  # la ligne habituelle suit


@pytest.mark.parametrize("requested,fresh", [("OPEN", "0"), ("CLOSE", "255"), ("OPEN", "252"), ("CLOSE", "254")])
async def test_safe_or_moving_send_writes_no_uncertain_line(garage, caplog, requested, fresh):
    sync, _state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is True
    assert "send_barrier_toggle_uncertain" not in caplog.text
    assert "barrier_direction_delegated" not in caplog.text
    assert "reason_code=command_executed" in caplog.text


@pytest.mark.parametrize("requested,fresh,observed,raw", [
    ("OPEN", "253", "closing", "252"),
    ("OPEN", "253", "closed", "0"),
    ("CLOSE", "253", "opening", "254"),
    ("CLOSE", "253", "open", "255"),
    ("OPEN", "9", "closing", "252"),
    ("OPEN", "252", "closed", "0"),      # mouvement transmis, puis sens contraire
    ("CLOSE", "254", "open", "255"),
])
async def test_contrary_direction_writes_one_warning_and_does_nothing(garage, caplog, requested, fresh, observed, raw):
    sync, state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is True
        await _event(state_sync, raw)
        await _watch_ended(sync)
    lines = [r for r in caplog.records if "reason_code=barrier_direction_mismatch" in r.getMessage()]
    assert len(lines) == 1
    assert lines[0].levelno == logging.WARNING
    assert f"requested={requested}" in lines[0].getMessage()
    assert f"last_state={observed}" in lines[0].getMessage()
    assert f"raw_value={raw}" in lines[0].getMessage()
    sync._execute_exec_cmd.assert_awaited_once_with(TOGGLE_ID, {})  # aucune action


@pytest.mark.parametrize("requested,fresh,raw", [
    ("OPEN", "253", "254"), ("OPEN", "253", "255"), ("OPEN", "253", "253"),
    ("CLOSE", "253", "252"), ("CLOSE", "253", "0"),
    ("OPEN", "252", "253"),     # un arrêt après un mouvement transmis n'est pas un désaccord
    ("CLOSE", "254", "253"),
    ("OPEN", "252", "254"), ("CLOSE", "254", "252"),
])
async def test_wanted_direction_or_stop_writes_no_mismatch(garage, caplog, requested, fresh, raw):
    sync, state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is True
        await _event(state_sync, raw)
        await _watch_ended(sync)
    assert "barrier_direction_mismatch" not in caplog.text


async def test_only_the_first_table_event_counts_and_only_once(garage, caplog):
    sync, state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "OPEN", "253") is True
        await _event(state_sync, "9")      # hors table : ignoré, la veille continue
        await asyncio.sleep(0.02)
        await _event(state_sync, "252")    # premier événement de la table, contraire
        await _watch_ended(sync)
        await _event(state_sync, "0")      # suivant : aucune seconde ligne
        await asyncio.sleep(0.02)
    assert _count(caplog, "reason_code=barrier_direction_mismatch") == 1


async def test_a_wanted_first_event_closes_the_watch_for_good(garage, caplog):
    sync, state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "OPEN", "253") is True
        await _event(state_sync, "254")    # premier événement : dans le sens demandé
        await _watch_ended(sync)
        await _event(state_sync, "252")    # plus tard, contraire : ce n'est plus le premier
        await asyncio.sleep(0.02)
    assert "barrier_direction_mismatch" not in caplog.text


async def test_event_older_than_the_send_is_not_the_first_event(garage, caplog):
    sync, state_sync = garage
    await _event(state_sync, "252")  # antérieur à l'envoi
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "OPEN", "253") is True
        await asyncio.sleep(0.02)
        await _event(state_sync, "254")
        await _watch_ended(sync)
    assert "barrier_direction_mismatch" not in caplog.text


@pytest.mark.parametrize("requested,fresh", [("OPEN", "0"), ("CLOSE", "255")])
async def test_safe_send_has_no_direction_watch(garage, caplog, requested, fresh):
    sync, state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is True
        await _event(state_sync, "0" if requested == "CLOSE" else "255")
        await asyncio.sleep(0.02)
    assert not sync._barrier_watchers()
    assert "barrier_direction_mismatch" not in caplog.text


async def test_watch_ends_at_the_delay_without_any_event(garage, monkeypatch, caplog):
    sync, _state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "OPEN", "253") is True
        task = sync._barrier_watchers()[GARAGE_ID]
        now = command_module.time.monotonic()
        monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 61.0)
        await asyncio.wait_for(task, SETTLE_S)
    assert "barrier_direction_mismatch" not in caplog.text


async def test_stopping_the_synchronizer_cancels_the_watch(garage):
    sync, _state_sync = garage
    assert await _order(sync, "OPEN", "253") is True
    task = sync._barrier_watchers()[GARAGE_ID]
    assert not task.done()
    await sync.stop()
    assert task.done()
    assert not sync._barrier_watchers()


# --- 2.6 concurrence depuis 253 (AC10) ----------------------------------------------------

async def test_concurrent_orders_from_253_send_a_single_toggle(garage):
    sync, _state_sync = garage
    gate = asyncio.Event()

    async def _slow_read(cmd_id):  # noqa: ARG001
        await gate.wait()
        return True, "253"

    sync._read_info_value = AsyncMock(side_effect=_slow_read)
    first = asyncio.create_task(sync.handle_command_message(TOPIC, "OPEN"))
    second = asyncio.create_task(sync.handle_command_message(TOPIC, "CLOSE"))
    await asyncio.sleep(0)
    await asyncio.sleep(0)
    gate.set()
    results = await asyncio.gather(first, second)
    assert sorted(results) == [False, True]
    sync._execute_exec_cmd.assert_awaited_once_with(TOGGLE_ID, {})


async def test_rpc_failure_after_an_uncertain_send_still_locks(garage):
    sync, _state_sync = garage

    async def _timeout(cmd_id, options):  # noqa: ARG001
        sync._last_exec_error_reason = "jeedom_rpc_timeout"
        return False

    sync._execute_exec_cmd = AsyncMock(side_effect=_timeout)
    assert await _order(sync, "OPEN", "253") is False
    sync._execute_exec_cmd = AsyncMock(return_value=True)
    assert await _order(sync, "OPEN", "253") is False
    sync._execute_exec_cmd.assert_not_awaited()


# --- 2.7 relecture ClaudeBox de #425 : mouvement intermédiaire mémorisé à la réception -----

# (ordre, état lu à l'envoi, événements reçus après l'envoi) : un événement libérant le verrou
# arrive, puis la barrière est arrêtée par un autre moyen (app Maison, télécommande) et 253 arrive.
INTERMEDIATE_CASES = [
    ("OPEN", "253", ["254", "253"]),   # envoi incertain
    ("CLOSE", "253", ["252", "253"]),
    ("OPEN", "0", ["254", "253"]),     # envoi sûr : l'effet attendu est vu, puis un arrêt
    ("CLOSE", "255", ["252", "253"]),
]


@pytest.mark.parametrize("expired", [False, True], ids=["avant-delai", "apres-delai"])
@pytest.mark.parametrize("requested,fresh,events", INTERMEDIATE_CASES)
async def test_a_releasing_event_followed_by_a_stop_still_releases(
    garage, monkeypatch, requested, fresh, events, expired,
):
    sync, state_sync = garage
    assert await _order(sync, requested, fresh) is True
    for value in events:
        await _event(state_sync, value)
    await sync.stop()  # la veille n'est pas l'objet de ce test (et l'horloge peut être simulée)
    if expired:
        now = command_module.time.monotonic()
        monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 61.0)
    assert await _order(sync, requested, "253") is True
    assert sync._execute_exec_cmd.await_count == 2


async def test_after_the_delay_a_change_followed_by_a_return_still_releases(garage, monkeypatch):
    # Règle d'après délai, mémorisée elle aussi : un état différent reçu après l'expiration libère,
    # même si la barrière revient ensuite à l'état lu à l'envoi.
    sync, state_sync = garage
    assert await _order(sync, "OPEN", "0") is True
    now = command_module.time.monotonic()
    monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 61.0)
    await _event(state_sync, "253")
    monkeypatch.setattr(command_module.time, "monotonic", lambda: now + 62.0)
    await _event(state_sync, "0")
    assert await _order(sync, "OPEN", "0") is True
    assert sync._execute_exec_cmd.await_count == 2


@pytest.mark.parametrize("requested,fresh,events", [
    ("OPEN", "0", ["253", "253"]),     # 253 seul depuis un état sûr : ne libère toujours pas
    ("CLOSE", "255", ["253", "9"]),
    ("CLOSE", "253", ["253", "9", ""]),
])
async def test_captured_events_without_a_releasing_one_keep_the_lock(garage, caplog, requested, fresh, events):
    sync, state_sync = garage
    assert await _order(sync, requested, fresh) is True
    for value in events:
        await _event(state_sync, value)
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, fresh) is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text
    assert sync._execute_exec_cmd.await_count == 1


async def test_a_releasing_event_older_than_the_send_is_not_captured(garage, caplog):
    sync, state_sync = garage
    await _event(state_sync, "254")  # reçu AVANT l'envoi
    assert await _order(sync, "CLOSE", "253") is True
    await _event(state_sync, "253")
    with caplog.at_level(logging.INFO):
        assert await _order(sync, "CLOSE", "253") is False
    assert "reason_code=barrier_toggle_in_flight" in caplog.text


@pytest.mark.parametrize("requested,events,observed", [
    ("OPEN", ["252", "253"], "closing"),
    ("CLOSE", ["254", "253"], "opening"),
])
async def test_the_watch_judges_the_first_event_received_not_the_last_read(
    garage, monkeypatch, caplog, requested, events, observed,
):
    # Remarque Codex (ligne 1417) : deux événements entre deux lectures de la veille.
    monkeypatch.setattr(command_module, "BARRIER_DIRECTION_WATCH_INTERVAL_S", 0.2, raising=False)
    sync, state_sync = garage
    with caplog.at_level(logging.INFO):
        assert await _order(sync, requested, "253") is True
        await asyncio.sleep(0.02)  # première lecture faite : la veille dort jusqu'à la suivante
        for value in events:
            await _event(state_sync, value)
        await _watch_ended(sync)
    lines = [r for r in caplog.records if "reason_code=barrier_direction_mismatch" in r.getMessage()]
    assert len(lines) == 1
    assert f"last_state={observed}" in lines[0].getMessage()
    assert f"raw_value={events[0]}" in lines[0].getMessage()
    sync._execute_exec_cmd.assert_awaited_once_with(TOGGLE_ID, {})


async def test_state_event_listener_gets_each_event_and_cannot_break_reception():
    state_sync = StateSynchronizer(app={"publications": {}}, mqtt_bridge=_Bridge())
    seen = []

    def _boom(*_args):
        raise RuntimeError("listener en échec")

    state_sync.add_event_listener(_boom)
    state_sync.add_event_listener(lambda *args: seen.append(args))
    await state_sync.handle_state_message(GARAGE_ID, STATE_ID, "254")
    await state_sync.handle_state_message(GARAGE_ID, STATE_ID, "253")
    assert [(eq, cmd, value) for eq, cmd, _at, value in seen] == [
        (GARAGE_ID, STATE_ID, "254"), (GARAGE_ID, STATE_ID, "253"),
    ]
    assert seen[0][2] <= seen[1][2]
    assert state_sync.last_event(GARAGE_ID, STATE_ID) == (seen[1][2], "253")
