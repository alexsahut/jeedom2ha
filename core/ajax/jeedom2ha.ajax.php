<?php
/* SPDX-License-Identifier: AGPL-3.0-or-later
 * This file is part of Jeedom2HA.
 *
 * Jeedom2HA is free software: you can redistribute it and/or modify
 * it under the terms of the GNU Affero General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * Jeedom2HA is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
 * GNU Affero General Public License for more details.
 *
 * You should have received a copy of the GNU Affero General Public License
 * along with Jeedom2HA. If not, see <https://www.gnu.org/licenses/>.
 */

// Story 19.5 (AC11) — fonctions pures du réalignement des listeners (sans cœur Jeedom).
require_once __DIR__ . '/../php/jeedom2ha_state_listeners.php';
// Story 19.6 (AC1-AC5, AC8) — budget fixe du relais et orchestration pure (sans cœur Jeedom).
require_once __DIR__ . '/../php/jeedom2ha_action_budget.php';
require_once __DIR__ . '/../php/jeedom2ha_alarm.php'; // FR49 (12.4) — infos d'alarme lues à null au clic
require_once __DIR__ . '/../php/jeedom2ha_reevaluation.php'; // Story 24.14 — fonctions pures, sans cœur Jeedom
require_once __DIR__ . '/../php/jeedom2ha_scenario_publication.php'; // front v3 (Lot 4a) — fonctions pures

/**
 * Story A1 — branche le relais borné sur le vrai callDaemon et le journal Jeedom.
 * $call : function(int $timeoutS): ?array
 */
function _jeedom2ha_run_parc_relay(string $relais, callable $call): array {
  return jeedom2ha_dispatch_parc_relay(
    $relais,
    $call,
    function (int $timeoutS, int $maxAttempts) {
      return jeedom2ha::callDaemon('/system/status', null, 'GET', $timeoutS, $maxAttempts);
    },
    function (string $level, string $message) {
      log::add('jeedom2ha', $level, $message);
    },
    function () {
      return microtime(true);
    }
  );
}

/**
 * Front v3 (Lot 4a) — relecture après un choix de publication de scénarios : même enchaînement que `scanTopology`
 * (empreinte lue avant la topologie, invalidée avant l'envoi, mémorisée seulement si la synchro aboutit, écouteurs
 * réalignés). Rend la réponse du démon, ou un tableau `status: error` s'il ne répond pas : le choix reste enregistré
 * et sera appliqué à la prochaine synchro (cron, démarrage du démon).
 */
function _jeedom2ha_scenario_publication_rescan(): array {
  $fingerprint = jeedom2ha::safeDecisionFingerprint();
  $topology = jeedom2ha::getFullTopology();
  $fingerprint = jeedom2ha_reevaluation_stable_fingerprint($fingerprint, jeedom2ha::safeDecisionFingerprint());
  jeedom2ha::invalidateDecisionFingerprintBeforeSync();
  $result = _jeedom2ha_run_parc_relay('TOPOLOGY', function (int $timeoutS) use ($topology) {
    return jeedom2ha::callDaemon('/action/sync', $topology, 'POST', $timeoutS, null, array('X-Jeedom2ha-Sync-Mode' => 'rescan'));
  });
  jeedom2ha::rememberDecisionFingerprintAfterSync($fingerprint, $result);
  if (isset($result['status']) && $result['status'] === 'ok') {
    try {
      jeedom2ha::syncStateListeners();
    } catch (\Throwable $e) {
      log::add('jeedom2ha', 'warning', '[STATE-LISTENER] Réenregistrement après choix des scénarios échoué : ' . $e->getMessage());
    }
  }
  return is_array($result) ? $result : array('status' => 'error');
}

/**
 * Story 24.2 — extrait le document d'export de décision de la réponse du démon.
 * Fonction pure (chargeable sans le cœur Jeedom) : le document est rendu tel quel, jamais
 * retraité ; un démon sans donnée en mémoire ou une réponse inattendue lève une erreur pour l'UI.
 *
 * @throws Exception message destiné à l'UI
 */
function _jeedom2ha_decision_export_payload(array $daemonResult): array {
  $payload = $daemonResult['payload'] ?? null;
  if (($daemonResult['status'] ?? '') !== 'ok' || !is_array($payload) || ($payload['schema_version'] ?? null) === null) {
    throw new Exception('Aucune donnée en mémoire : lancez « Relire Jeedom » avant de télécharger l\'export de décision.');
  }
  // json_decode(..., true) transforme l'objet vide `{}` en tableau vide `[]` : on rend `overrides.types`
  // vide comme un objet, pour que le document téléchargé reste identique à celui du démon.
  foreach ($payload['equipments'] ?? array() as $i => $equipment) {
    if (isset($equipment['overrides']['types']) && $equipment['overrides']['types'] === array()) {
      $payload['equipments'][$i]['overrides']['types'] = new stdClass();
    }
  }
  return $payload;
}

/**
 * Helper — Extrait les commandes par allowlist (cmd_id, cmd_name, generic_type).
 * Story 4.4 — aucun champ hors allowlist ne passe.
 * Story 15.1/15.2 — passthrough additif de state_class/unit_of_measurement et
 * streaming quand fournis par le daemon (jamais de valeur inventee).
 */
function _jeedom2ha_extract_commands(array $cmds): array {
    $result = [];
    foreach ($cmds as $cmd) {
        $entry = [
            'cmd_id'       => (int)($cmd['cmd_id'] ?? 0),
            'cmd_name'     => (string)($cmd['cmd_name'] ?? ''),
            'generic_type' => (string)($cmd['generic_type'] ?? ''),
        ];
        if (isset($cmd['state_class'])) {
            $entry['state_class'] = (string)$cmd['state_class'];
            if (isset($cmd['unit_of_measurement'])) {
                $entry['unit_of_measurement'] = (string)$cmd['unit_of_measurement'];
            }
        }
        if (isset($cmd['streaming'])) {
            $entry['streaming'] = (bool)$cmd['streaming'];
        }
        $result[] = $entry;
    }
    return $result;
}

/**
 * Story 4.5 — Signal synthétique pièce home-only.
 * Domaine contractuel fermé: Publiee / Partiellement publiee / Non publiee.
 */
function _jeedom2ha_build_home_room_status(?int $publies, ?int $total): string {
    if ($publies === null || $total === null || $total <= 0) {
        return '';
    }
    if ($publies <= 0) {
        return 'Non publiee';
    }
    if ($publies >= $total) {
        return 'Publiee';
    }
    return 'Partiellement publiee';
}

/**
 * Story 4.5 — Lecture stricte d'un signal contractuel Statut pièce/global.
 * Domaine fermé: Publiee / Partiellement publiee / Non publiee.
 */
function _jeedom2ha_read_home_room_status_signal($rawStatus): string {
    if (!is_string($rawStatus)) {
        return '';
    }
    $status = trim($rawStatus);
    if ($status === 'Publiee' || $status === 'Partiellement publiee' || $status === 'Non publiee') {
        return $status;
    }
    return '';
}

/**
 * Story 4.5 — Signal contractuel Perimetre au niveau pièce.
 * Domaine fermé: Incluse / Exclue.
 */
function _jeedom2ha_build_home_piece_perimetre(array $piece): string {
    $rawPerimetre = $piece['home_perimetre'] ?? null;
    if (!is_string($rawPerimetre)) {
        return '';
    }
    $perimetre = trim($rawPerimetre);
    if ($perimetre === 'Incluse' || $perimetre === 'Exclue') {
        return $perimetre;
    }
    return '';
}

/**
 * Story 4.5 — Delta contractuel minimal relay home.
 * Limité strictement à:
 *  - Publies
 *  - Statut synthétique de pièce (home-only)
 */
function _jeedom2ha_build_home_signals(array $publishedScope, array $diagnosticPayload): array {
    $empty = array(
        'global' => array('publies' => null, 'statut' => ''),
        'pieces' => array(),
    );

    $diagEquipments = (isset($diagnosticPayload['equipments']) && is_array($diagnosticPayload['equipments']))
        ? $diagnosticPayload['equipments']
        : null;
    $diagSummary = (isset($diagnosticPayload['summary']) && is_array($diagnosticPayload['summary']))
        ? $diagnosticPayload['summary']
        : array();
    $diagRooms = (isset($diagnosticPayload['rooms']) && is_array($diagnosticPayload['rooms']))
        ? $diagnosticPayload['rooms']
        : array();

    $pieceTotals = array();
    $piecePerimetres = array();
    foreach ($publishedScope['pieces'] ?? array() as $piece) {
        if (!is_array($piece)) {
            continue;
        }
        $objectId = (int)($piece['object_id'] ?? 0);
        $rawTotal = $piece['counts']['total'] ?? null;
        $total = is_numeric($rawTotal) ? (int)$rawTotal : null;
        $pieceTotals[$objectId] = $total;
        $piecePerimetres[$objectId] = _jeedom2ha_build_home_piece_perimetre($piece);
    }

    if (empty($pieceTotals) && $diagEquipments === null) {
        return $empty;
    }

    $eqObjectMap = array();
    foreach ($publishedScope['equipements'] ?? array() as $eq) {
        if (!is_array($eq)) {
            continue;
        }
        $eqId = (int)($eq['eq_id'] ?? 0);
        if ($eqId <= 0) {
            continue;
        }
        $eqObjectMap[$eqId] = (int)($eq['object_id'] ?? 0);
    }

    $piecePublies = array();
    foreach (array_keys($pieceTotals) as $objectId) {
        $piecePublies[$objectId] = null;
    }

    $globalPublies = null;
    if ($diagEquipments !== null) {
        $globalPublies = 0;
        foreach (array_keys($piecePublies) as $objectId) {
            $piecePublies[$objectId] = 0;
        }

        foreach ($diagEquipments as $eq) {
            if (!is_array($eq)) {
                continue;
            }
            $eqId = (int)($eq['eq_id'] ?? 0);
            if ($eqId <= 0) {
                continue;
            }
            if (($eq['statut'] ?? '') !== 'publie') {
                continue;
            }
            $globalPublies++;
            if (array_key_exists($eqId, $eqObjectMap)) {
                $objectId = $eqObjectMap[$eqId];
                if (!array_key_exists($objectId, $piecePublies) || !is_int($piecePublies[$objectId])) {
                    $piecePublies[$objectId] = 0;
                }
                $piecePublies[$objectId]++;
            }
        }
    }

    $diagRoomsByObjectId = array();
    foreach ($diagRooms as $room) {
        if (!is_array($room)) {
            continue;
        }
        $objectId = array_key_exists('object_id', $room) && $room['object_id'] !== null
            ? (int)$room['object_id']
            : 0;
        $diagRoomsByObjectId[$objectId] = $room;
    }

    $piecesSignals = array();
    foreach (array_keys($pieceTotals) as $objectId) {
        $piecePublished = array_key_exists($objectId, $piecePublies) ? $piecePublies[$objectId] : null;
        $roomSignal = $diagRoomsByObjectId[$objectId] ?? array();
        $piecesSignals[] = array(
            'object_id' => $objectId,
            'perimetre' => $piecePerimetres[$objectId] ?? '',
            'publies' => $piecePublished,
            'statut' => _jeedom2ha_read_home_room_status_signal($roomSignal['home_statut'] ?? null),
        );
    }

    return array(
        'global' => array(
            'publies' => $globalPublies,
            'statut' => _jeedom2ha_read_home_room_status_signal($diagSummary['home_statut'] ?? null),
        ),
        'pieces' => $piecesSignals,
    );
}

/**
 * Helper — Pseudonymise les champs PII d'un tableau d'équipements.
 *   name       → Équipement_N  (trié par eq_id croissant, index 1-based)
 *   object_name → Pièce_M      (index 1-based par ordre d'apparition)
 *   cmd_name   → Cmd_{cmd_id}  (dans matched_commands et unmatched_commands)
 * Les champs techniques (eq_id, reason_code, confidence, etc.) restent inchangés.
 * Story 4.4 — appliqué uniquement si mode pseudo activé.
 */
function _jeedom2ha_pseudonymize(array $equipments): array {
    usort($equipments, fn($a, $b) => ($a['eq_id'] ?? 0) <=> ($b['eq_id'] ?? 0));
    $objectMap = [];
    $objectIdx = 1;
    $eqIdx     = 1;
    foreach ($equipments as &$eq) {
        $eq['name'] = 'Équipement_' . $eqIdx++;
        $origObj    = $eq['object_name'] ?? '';
        if (!isset($objectMap[$origObj])) {
            $objectMap[$origObj] = 'Pièce_' . $objectIdx++;
        }
        $eq['object_name'] = $objectMap[$origObj];
        foreach (['matched_commands', 'unmatched_commands'] as $key) {
            $rebuilt = [];
            foreach ($eq[$key] ?? [] as $cmd) {
                $cmd['cmd_name'] = 'Cmd_' . ($cmd['cmd_id'] ?? '?');
                $rebuilt[] = $cmd;
            }
            $eq[$key] = $rebuilt;
        }
    }
    unset($eq);
    return $equipments;
}

/**
 * Helper — Normalise un équipement export via allowlist explicite.
 * Story 4.4 — contrat export inchangé, cohérence 4D garantie.
 */
function _jeedom2ha_build_export_equipment(array $rawEq): array {
    return [
        'eq_id'                  => (int)($rawEq['eq_id'] ?? 0),
        'eq_type_name'           => (string)($rawEq['eq_type_name'] ?? ''),
        'name'                   => (string)($rawEq['name'] ?? ''),
        'object_name'            => (string)($rawEq['object_name'] ?? ''),
        // Contrat 4D (Story 4.3)
        'perimetre'              => (string)($rawEq['perimetre'] ?? ''),
        'statut'                 => (string)($rawEq['statut'] ?? ''),
        'ecart'                  => (bool)($rawEq['ecart'] ?? false),
        'cause_code'             => isset($rawEq['cause_code']) ? (string)$rawEq['cause_code'] : null,
        'cause_label'            => isset($rawEq['cause_label']) ? (string)$rawEq['cause_label'] : null,
        'cause_action'           => isset($rawEq['cause_action']) ? (string)$rawEq['cause_action'] : null,
        // Couche technique (backward compat — ne jamais supprimer)
        'status'                 => (string)($rawEq['status'] ?? ''),
        'status_code'            => (string)($rawEq['status_code'] ?? 'not_published'),
        'confidence'             => (string)($rawEq['confidence'] ?? ''),
        'reason_code'            => (string)($rawEq['reason_code'] ?? ''),
        'detail'                 => (string)($rawEq['detail'] ?? ''),
        'remediation'            => (string)($rawEq['remediation'] ?? ''),
        'v1_limitation'          => (bool)($rawEq['v1_limitation'] ?? false),
        'v1_compatibility'       => (bool)($rawEq['v1_compatibility'] ?? false),
        'detected_generic_types' => (array)($rawEq['detected_generic_types'] ?? []),
        'traceability'           => $rawEq['traceability'] ?? null,
        // Story 6.1 — étape visible du pipeline (additif — ne supprime aucun champ existant)
        'pipeline_step_visible'  => isset($rawEq['pipeline_step_visible']) ? (int)$rawEq['pipeline_step_visible'] : null,
        'matched_commands'       => _jeedom2ha_extract_commands($rawEq['matched_commands'] ?? []),
        'unmatched_commands'     => _jeedom2ha_extract_commands($rawEq['unmatched_commands'] ?? []),
    ];
}

/**
 * Helper — Résumé export 4D (cohérence console/diagnostic/export).
 */
function _jeedom2ha_build_export_summary(array $equipments): array {
    $summary = ['total' => 0, 'inclus' => 0, 'exclus' => 0, 'ecarts' => 0, 'publies' => 0, 'non_publies' => 0];
    foreach ($equipments as $eq) {
        $summary['total']++;
        $p = $eq['perimetre'] ?? '';
        if ($p === 'inclus') {
            $summary['inclus']++;
        } elseif ($p !== '') {
            $summary['exclus']++;
        }
        if (($eq['ecart'] ?? false) === true) {
            $summary['ecarts']++;
        }
        if (($eq['statut'] ?? '') === 'publie') {
            $summary['publies']++;
        } elseif (($eq['statut'] ?? '') === 'non_publie') {
            $summary['non_publies']++;
        }
    }
    return $summary;
}

/**
 * Story 19.5 (AC6) — fonction pure : rend {cmd_id: valeur} pour les commandes de
 * type 'info' d'une liste de commandes injectées, via un getter de valeur injecté
 * (motif de getFullTopology / getCache('value', null), jeedom2ha.class.php:729).
 * Omet les commandes sans valeur (null) : c'est le résiduel AC6 (aucune erreur).
 * $cmds : tableau de ['cmd_id' => int, 'type' => string, ...(payload libre pour le getter)].
 */
function _jeedom2ha_read_current_values(array $cmds, callable $_valueGetter): array {
    $values = [];
    foreach ($cmds as $cmd) {
        if (!is_array($cmd) || ($cmd['type'] ?? '') !== 'info') {
            continue;
        }
        $cmdId = (int)($cmd['cmd_id'] ?? 0);
        if ($cmdId <= 0) {
            continue;
        }
        $value = $_valueGetter($cmd);
        if ($value === null) {
            continue;
        }
        $values[$cmdId] = $value;
    }
    return $values;
}

/**
 * Story 19.5 (AC6/AC11) — fonction pure : étend une portée (equipement/piece/global)
 * en liste d'eq_id, AVANT toute lecture de valeur. Les résolveurs piece/global sont
 * injectés (dépendent du cœur Jeedom en runtime, mockables en test).
 */
function _jeedom2ha_expand_portee_to_eq_ids(
    string $portee,
    array $selection,
    callable $_pieceEqIdsFetcher,
    callable $_allEqIdsFetcher
): array {
    $ids = [];
    if ($portee === 'equipement') {
        foreach ($selection as $s) {
            if (ctype_digit((string)$s)) {
                $ids[] = (int)$s;
            }
        }
        return $ids;
    }
    if ($portee === 'piece') {
        foreach ($selection as $pieceId) {
            if (!ctype_digit((string)$pieceId)) {
                continue;
            }
            foreach ($_pieceEqIdsFetcher((int)$pieceId) as $eqId) {
                $ids[] = (int)$eqId;
            }
        }
        return $ids;
    }
    if ($portee === 'global') {
        foreach ($_allEqIdsFetcher() as $eqId) {
            $ids[] = (int)$eqId;
        }
        return $ids;
    }
    return [];
}

/**
 * Story 19.6 (AC2) — variante bornée de _jeedom2ha_read_current_values : s'arrête dès que
 * l'échéance ($deadlineS, horloge injectée $_now) est atteinte, transmet les valeurs déjà
 * lues, et avertit avec le nombre de commandes lues (tentées). Les commandes non atteintes
 * restent sans état au clic, comme une valeur absente (AC7 de la Story 19.5).
 */
function _jeedom2ha_read_current_values_bounded(
    array $cmds,
    callable $_valueGetter,
    callable $_now,
    float $deadlineS,
    callable $_warn
): array {
    $values = [];
    $start = $_now();
    $readCount = 0;
    foreach ($cmds as $cmd) {
        if (($_now() - $start) >= $deadlineS) {
            $_warn('[ACTION] Échéance de lecture des valeurs au clic atteinte (' . $deadlineS
                . ' s), ' . $readCount . ' commande(s) lue(s), le reste part sans état initial');
            break;
        }
        if (!is_array($cmd) || ($cmd['type'] ?? '') !== 'info') {
            continue;
        }
        $cmdId = (int)($cmd['cmd_id'] ?? 0);
        if ($cmdId <= 0) {
            continue;
        }
        $value = $_valueGetter($cmd);
        $readCount++;
        if ($value === null) {
            continue;
        }
        $values[$cmdId] = $value;
    }
    return $values;
}

/**
 * Story 19.5 (AC6, AC7) — collecte des valeurs au clic, en best-effort : développe la
 * portée, liste les commandes et lit leurs valeurs (fonctions injectées). Toute exception
 * (cœur Jeedom, cache) rend null avec un avertissement : la publication part alors SANS
 * `current_values`, donc avec le comportement 19-4 (AC7), au lieu d'échouer
 * (relecture ClaudeBox, PR #185).
 *
 * Story 19.6 (AC2) — $_now/$deadlineS optionnels : bornent la lecture à $deadlineS secondes
 * (horloge injectable, testée). Omis (défaut), le comportement 19.5 est inchangé.
 *
 * @return array|null {cmd_id: valeur}, ou null si la lecture a échoué
 */
function _jeedom2ha_collect_click_values(
    string $portee,
    array $selection,
    callable $_pieceEqIdsFetcher,
    callable $_allEqIdsFetcher,
    callable $_cmdsFetcher,
    callable $_valueGetter,
    callable $_warn,
    ?callable $_now = null,
    ?float $deadlineS = null
): ?array {
    $bounded = ($_now !== null && $deadlineS !== null);
    // Correction de revue (bloc C) — l'horloge démarre ici, avant l'expansion de la
    // portée : l'échéance couvre le développement de la portée et la liste des
    // commandes, pas seulement la lecture des valeurs.
    $start = $bounded ? $_now() : null;
    try {
        $eqIds = _jeedom2ha_expand_portee_to_eq_ids($portee, $selection, $_pieceEqIdsFetcher, $_allEqIdsFetcher);
        $cmds = [];
        foreach ($eqIds as $eqId) {
            if ($bounded && ($_now() - $start) >= $deadlineS) {
                $_warn('[ACTION] Échéance de lecture des valeurs au clic atteinte (' . $deadlineS
                    . ' s) pendant la liste des commandes, 0 commande lue, le reste part sans état initial');
                return [];
            }
            foreach ($_cmdsFetcher($eqId) as $cmd) {
                $cmds[] = $cmd;
            }
        }
        if ($bounded) {
            $remainingS = max(0.0, $deadlineS - ($_now() - $start));
            return _jeedom2ha_read_current_values_bounded($cmds, $_valueGetter, $_now, $remainingS, $_warn);
        }
        return _jeedom2ha_read_current_values($cmds, $_valueGetter);
    } catch (\Throwable $e) {
        $_warn('[ACTION] Lecture des valeurs au clic impossible, publication sans état initial : ' . $e->getMessage());
        return null;
    }
}

/**
 * Story 20-2 (P1, revue ClaudeBox X4 point 1) — paramètres plats envoyés au démon pour
 * l'aperçu d'override (route /system/overrides/preview), fonction pure testée isolément.
 * `cmdId` '' ou non numérique = portée équipement (jamais 0 par défaut, écart X3 : le démon
 * refusait alors tout aperçu de forçage/exclusion avec « ha_entity_type doit être une chaîne
 * non vide »). `haEntityType` vide est omis (jamais envoyé comme chaîne vide). Au moins l'un
 * des deux (`haEntityType` ou `publicationPolicy`) est requis, comme côté démon.
 */
function _jeedom2ha_build_override_preview_params(
    $eqId,
    $cmdId,
    string $haEntityType,
    string $publicationPolicy
): array {
    if (!ctype_digit((string)$eqId)) {
        throw new Exception('eqId invalide');
    }
    $params = array('jeedom_eq_id' => (int)$eqId);
    if ($cmdId !== null && $cmdId !== '' && ctype_digit((string)$cmdId)) {
        $params['jeedom_cmd_id'] = (int)$cmdId;
    }
    if ($haEntityType !== '') {
        $params['ha_entity_type'] = $haEntityType;
    }
    if ($publicationPolicy !== '') {
        if (!in_array($publicationPolicy, array('exclude', 'force_publish'), true)) {
            throw new Exception('publicationPolicy invalide (exclude|force_publish)');
        }
        $params['publication_policy'] = $publicationPolicy;
    }
    if (!isset($params['ha_entity_type']) && !isset($params['publication_policy'])) {
        throw new Exception('haEntityType ou publicationPolicy requis');
    }
    return $params;
}

if (!defined('JEEDOM2HA_AJAX_FUNCTIONS_ONLY')) {
try {
    require_once dirname(__FILE__) . '/../../../../core/php/core.inc.php';
    include_file('core', 'authentification', 'php');

    if (!isConnect('admin')) {
        throw new Exception(__('401 - Accès non autorisé', __FILE__));
    }

  /* Fonction permettant l'envoi de l'entête 'Content-Type: application/json'
    En V3 : indiquer l'argument 'true' pour contrôler le token d'accès Jeedom
    En V4 : autoriser l'exécution d'une méthode 'action' en GET en indiquant le(s) nom(s) de(s) action(s) dans un tableau en argument
  */
    ajax::init();

    $action = init('action');

    if ($action == 'getMqttConfig') {
      $hasPassword = (config::byKey('mqttPassword', 'jeedom2ha', '') !== '');
      // Tente l'auto-détection mqtt2, sinon retourne la config manuelle stockée
      $mqtt2Config = jeedom2ha::getMqttManagerConfig();
      if ($mqtt2Config !== null) {
        unset($mqtt2Config['password']); // Sécurité : ne jamais renvoyer le password
        $mqtt2Config['has_password'] = $hasPassword;
        ajax::success($mqtt2Config);
      }
      // Fallback : retourner la config manuelle si elle existe
      $host = config::byKey('mqttHost', 'jeedom2ha', '');
      if ($host !== '') {
        ajax::success(array(
          'host' => $host,
          'port' => intval(config::byKey('mqttPort', 'jeedom2ha', 1883)),
          'user' => config::byKey('mqttUser', 'jeedom2ha', ''),
          'has_password' => $hasPassword,
          'source' => 'manual',
        ));
      }
      ajax::success(array('source' => 'none', 'has_password' => $hasPassword));
    }
    else if ($action == 'forceMqttManagerImport') {
      $config = jeedom2ha::getMqttManagerConfig();
      if ($config === null) {
        $reason = jeedom2ha::$_lastDetectionReason;
        $messages = array(
          'plugin_inactive' => __('Plugin MQTT Manager (mqtt2) non détecté ou inactif', __FILE__),
          'keys_not_found'  => __('Configuration MQTT Manager non trouvable — saisissez les paramètres manuellement', __FILE__),
          'unknown'         => __('Auto-détection MQTT Manager échouée', __FILE__),
        );
        ajax::success(array(
          'status'  => 'not_found',
          'reason'  => $reason,
          'message' => isset($messages[$reason]) ? $messages[$reason] : $messages['unknown'],
        ));
      }
      // Stocker la config détectée directement côté serveur
      // Le password ne quitte JAMAIS le serveur — stocké chiffré uniquement
      config::save('mqttHost', $config['host'], 'jeedom2ha');
      config::save('mqttPort', $config['port'], 'jeedom2ha');
      config::save('mqttUser', $config['user'], 'jeedom2ha');
      config::save('mqttTls', $config['tls'] ? '1' : '0', 'jeedom2ha');
      if ($config['password'] !== '' && $config['password'] !== null) {
        config::save('mqttPassword', utils::encrypt($config['password']), 'jeedom2ha');
      }
      log::add('jeedom2ha', 'info', '[MQTT] Import forcé depuis MQTT Manager : host=' . $config['host'] . ' port=' . $config['port']);
      ajax::success(array(
        'status'       => 'ok',
        'host'         => $config['host'],
        'port'         => $config['port'],
        'user'         => $config['user'],
        'tls'          => $config['tls'],
        'has_password' => ($config['password'] !== '' && $config['password'] !== null),
        'message'      => __('Configuration importée depuis MQTT Manager', __FILE__),
      ));
    }
    else if ($action == 'testMqttConnection') {
      $password = init('password', '');
      // Priorité : Formulaire > Secret Stocké > Aucun
      if ($password === '') {
        $storedPassword = config::byKey('mqttPassword', 'jeedom2ha', '');
        if ($storedPassword !== '') {
          $password = utils::decrypt($storedPassword);
        }
      }

      $params = array(
        'host'       => init('host', ''),
        'port'       => intval(init('port', 1883)),
        'user'       => init('user', ''),
        'password'   => $password,
        'tls'        => (init('tls', '0') === '1'),
        'tls_verify' => (init('tls_verify', '1') === '1'),
      );
      // Story A1 (audit) : test de connexion au broker, indépendant de la taille du parc
      // (le démon borne lui-même la connexion à 5 s) → budget court fixe conservé, pas de
      // deadline_s ni de plafond de lissage.
      $startedAt = microtime(true);
      $result = jeedom2ha::callDaemon('/action/mqtt_test', $params, 'POST', JEEDOM2HA_RELAY_BUDGET_SHORT_S);
      if ($result === null) {
        $durationS = microtime(true) - $startedAt;
        $probe = @fsockopen('127.0.0.1', intval(config::byKey('daemonApiPort', 'jeedom2ha', '55080')), $errno, $errstr, 1);
        if ($probe !== false) {
          fclose($probe);
        }
        $failure = jeedom2ha_mqtt_test_failure($probe !== false, $durationS, JEEDOM2HA_RELAY_BUDGET_SHORT_S);
        log::add('jeedom2ha', $failure['code'] === JEEDOM2HA_DAEMON_STOPPED_CODE ? 'warning' : 'error', '[MQTT] ' . $failure['log']);
        throw new Exception(__($failure['message'], __FILE__), $failure['code']);
      }
      log::add('jeedom2ha', 'debug', '[MQTT] Résultat du test de connexion : ' . json_encode($result));
      ajax::success($result);
    }
    else if ($action == 'getBridgeStatus') {
      $status = jeedom2ha::callDaemon('/system/status');
      if ($status === null) {
        ajax::success(array(
            'daemon' => false,
            'mqtt'   => array('state' => 'unknown', 'connected' => false, 'broker' => ''),
            'demon'  => array(),
            'broker' => array('state' => 'unknown', 'connected' => false, 'broker' => ''),
            'derniere_synchro_terminee' => null,
            // Front v2 Lot 3 (additif) : birth de HA et dénombrement de la publication, null si absents.
            'ha' => null,
            'publication' => null,
            'scenarios' => null,
            'derniere_operation_resultat' => 'aucun'
        ));
      }
      $mqtt = (isset($status['payload']['mqtt'])) ? $status['payload']['mqtt'] : array('state' => 'disconnected', 'connected' => false, 'broker' => '');
      $demon = (isset($status['payload']['demon'])) ? $status['payload']['demon'] : array();
      $broker = (isset($status['payload']['broker'])) ? $status['payload']['broker'] : array('state' => 'disconnected', 'connected' => false, 'broker' => '');
      $derniere_synchro_terminee = (isset($status['payload']['derniere_synchro_terminee'])) ? $status['payload']['derniere_synchro_terminee'] : null;
      $derniere_operation_resultat = (isset($status['payload']['derniere_operation_resultat'])) ? $status['payload']['derniere_operation_resultat'] : 'aucun';
      // Front v2 Lot 3 (additif) : relayés tels quels, null si le démon ne les fournit pas.
      $ha = (isset($status['payload']['ha']) && is_array($status['payload']['ha'])) ? $status['payload']['ha'] : null;
      $publication = (isset($status['payload']['publication']) && is_array($status['payload']['publication'])) ? $status['payload']['publication'] : null;
      // Front v3 (Lot 4a, additif) : liste des scénarios et de leur publication, null si le démon ne la fournit pas.
      $scenarios = (isset($status['payload']['scenarios']) && is_array($status['payload']['scenarios'])) ? $status['payload']['scenarios'] : null;
      ajax::success(array(
        'daemon' => true,
        'mqtt' => $mqtt,
        'demon' => $demon,
        'broker' => $broker,
        'derniere_synchro_terminee' => $derniere_synchro_terminee,
        'ha' => $ha,
        'publication' => $publication,
        'scenarios' => $scenarios,
        'derniere_operation_resultat' => $derniere_operation_resultat
      ));
    }
    else if ($action == 'scanTopology') {
      // Story 24.14 (revue P2) — empreinte lue AVANT la topologie, mémorisée si la relecture aboutit.
      $fingerprint = jeedom2ha::safeDecisionFingerprint();
      $topology = jeedom2ha::getFullTopology();
      // Revue P2 (5e passe) — empreinte mémorisable seulement si elle n'a pas bougé pendant l'extraction.
      $fingerprint = jeedom2ha_reevaluation_stable_fingerprint($fingerprint, jeedom2ha::safeDecisionFingerprint());
      // Revue P2 (3e passe) — empreinte invalidée avant l'envoi : échec, délai dépassé ou résultat partiel → resynchro au pas suivant.
      jeedom2ha::invalidateDecisionFingerprintBeforeSync();
      // Story A1 : durée proportionnelle au parc → budget fixe R (motif (b') de 19-6).
      // Le sync démon ne fait aucune pause de lissage : pas de deadline_s à transmettre.
      $result = _jeedom2ha_run_parc_relay('TOPOLOGY', function (int $timeoutS) use ($topology) {
        return jeedom2ha::callDaemon('/action/sync', $topology, 'POST', $timeoutS, null, array('X-Jeedom2ha-Sync-Mode' => 'rescan'));
      });
      jeedom2ha::rememberDecisionFingerprintAfterSync($fingerprint, $result);
      if (isset($result['status']) && $result['status'] === 'ok') {
        // Un résultat partiel a pu publier : réaligner dès que le sync est terminé.
        try {
          jeedom2ha::syncStateListeners();
        } catch (\Throwable $e) {
          log::add('jeedom2ha', 'warning', '[STATE-LISTENER] Réenregistrement post-scan échoué : ' . $e->getMessage());
        }
      }
      ajax::success($result);
    }
    else if ($action == 'getDiagnostics') {
      // Story A1 : payload proportionnel au parc → budget fixe R, une seule tentative
      // (le retry GET par défaut doublerait le budget).
      $result = _jeedom2ha_run_parc_relay('DIAGNOSTICS', function (int $timeoutS) {
        return jeedom2ha::callDaemon('/system/diagnostics', null, 'GET', $timeoutS, 1);
      });
      ajax::success($result);
    }
    else if ($action == 'getDecisionExport') {
      // Story 24.2 — export JSON versionné du contrat de décision (identifiants seulement, aucun nom).
      // Lecture seule, réservée à l'administrateur (garde ci-dessus). Payload proportionnel au parc →
      // budget fixe R, une seule tentative (motif A1) ; la route du démon reste interne.
      $result = _jeedom2ha_run_parc_relay('DECISION_EXPORT', function (int $timeoutS) {
        return jeedom2ha::callDaemon('/system/decision_export', null, 'GET', $timeoutS, 1);
      });
      ajax::success(_jeedom2ha_decision_export_payload($result));
    }
    else if ($action == 'getPublishedScopeForConsole') {
      $result = jeedom2ha::getPublishedScopeForConsole();
      // Story 3.4 — Option B : merge diagnostic data into scope response (soft-fail)
      // Si le daemon ne répond pas, la vue scope-only reste affichée sans diagnostic.
      if ($result['status'] === 'ok') {
        $diagResult = jeedom2ha::callDaemon('/system/diagnostics', null, 'GET', 10);
        if ($diagResult !== null && isset($diagResult['payload'])) {
          $dp = $diagResult['payload'];
          $result['diagnostic_summary'] = $dp['summary'] ?? null;
          $result['diagnostic_rooms']   = $dp['rooms'] ?? [];
          // Index équipements par eq_id pour lookup O(1) côté JS
          $eqDiag = [];
          foreach ($dp['equipments'] ?? [] as $eq) {
            $eqId = (int)($eq['eq_id'] ?? 0);
            if ($eqId > 0) {
              $eqDiag[$eqId] = [
                // Story 4.4 — contrat 4D frontend (lecture stricte backend)
                'statut'       => (string)($eq['statut'] ?? ''),
                // Story 4.5 — signal Publies (niveau équipement) exposé tel quel
                'publies'      => (($eq['statut'] ?? '') === 'publie') ? 1 : 0,
                'ecart'        => array_key_exists('ecart', $eq) ? (bool)$eq['ecart'] : null,
                'cause_code'   => isset($eq['cause_code']) ? (string)$eq['cause_code'] : '',
                'cause_label'  => isset($eq['cause_label']) ? (string)$eq['cause_label'] : '',
                'cause_action' => isset($eq['cause_action']) ? (string)$eq['cause_action'] : '',
                'status_code'   => (string)($eq['status_code'] ?? ''),
                'reason_code'   => (string)($eq['reason_code'] ?? ''),
                'detail'        => (string)($eq['detail'] ?? ''),
                'remediation'   => (string)($eq['remediation'] ?? ''),
                'v1_limitation' => (bool)($eq['v1_limitation'] ?? false),
                // Story 4.3 — champs ajoutés pour badge source d'exclusion et diagnostic technique
                'perimetre'     => (string)($eq['perimetre'] ?? ''),
                'confidence'    => (string)($eq['confidence'] ?? ''),
                // Story 4.4 / AC8 — détails techniques de couverture commandes (surface technique uniquement)
                'matched_commands'   => _jeedom2ha_extract_commands($eq['matched_commands'] ?? []),
                'unmatched_commands' => _jeedom2ha_extract_commands($eq['unmatched_commands'] ?? []),
                // Story 5.1 — signal actions_ha en passthrough strict (aucun calcul local)
                'actions_ha'         => $eq['actions_ha'] ?? null,
                // Story 15.3 — passthrough additif de fan_switch_parity (jamais de valeur inventee)
                'fan_switch_parity'  => array_key_exists('fan_switch_parity', $eq) ? (bool)$eq['fan_switch_parity'] : null,
              ];
            }
          }
          $result['diagnostic_equipments'] = $eqDiag;

          // Story 4.3 — surface filtrée in-scope (perimetre=inclus uniquement) pour le frontend
          $inScopeEquipments = [];
          foreach ($dp['in_scope_equipments'] ?? [] as $eq) {
            $eqId = (int)($eq['eq_id'] ?? 0);
            if ($eqId > 0) {
              $inScopeEquipments[] = ['eq_id' => $eqId];
            }
          }
          $result['in_scope_equipments'] = $inScopeEquipments;
          // Story 4.5 — delta relay minimal strictement borné à Publies + Statut pièce.
          $result['home_signals'] = _jeedom2ha_build_home_signals(
            $result['published_scope'] ?? array(),
            $dp
          );
        }
      }
      if (!array_key_exists('home_signals', $result)) {
        $result['home_signals'] = array(
          'global' => array('publies' => null, 'statut' => ''),
          'pieces' => array(),
        );
      }
      ajax::success($result);
    }
    else if ($action == 'exportDiagnostic') {
      $pseudonymize = (init('pseudonymize', '0') === '1');

      // 1. Diagnostics (budget fixe R, story A1 — source principale de l'export, mêmes données
      // que le scan : proportionnelles au parc ; une seule tentative).
      $diagResult = _jeedom2ha_run_parc_relay('EXPORT', function (int $timeoutS) {
        return jeedom2ha::callDaemon('/system/diagnostics', null, 'GET', $timeoutS, 1);
      });
      $rawEquipments = $diagResult['payload']['equipments'] ?? [];

      // 2. Statut daemon (timeout 5s — info version/broker, non bloquant)
      $statusResult  = jeedom2ha::callDaemon('/system/status', null, 'GET', 5);
      $statusPayload = $statusResult['payload'] ?? [];

      // 3. Versions — construction PHP stricte, jamais passthrough daemon
      $pluginInfo  = json_decode(file_get_contents(dirname(__FILE__) . '/../../plugin_info/info.json'), true);
      $mqttInfo    = $statusPayload['mqtt'] ?? [];
      $brokerParts = !empty($mqttInfo['broker']) ? explode(':', $mqttInfo['broker'], 2) : [];
      if ($pseudonymize) {
        $brokerHost = 'masked';
        $brokerPort = null;
      } else {
        $brokerHost = $brokerParts[0] ?? 'unknown';
        $brokerPort = isset($brokerParts[1]) ? (int)$brokerParts[1] : null;
      }
      $versions = [
        'plugin'      => $pluginInfo['pluginVersion'] ?? 'unknown',
        'jeedom'      => jeedom::version(),
        'daemon'      => $statusPayload['version'] ?? 'unknown',
        'python'      => $statusPayload['python_version'] ?? 'unknown',
        'broker_host' => $brokerHost,
        'broker_port' => $brokerPort,
      ];

      // 4. Extraction par allowlist explicite — aucun passthrough brut
      $equipments = [];
      foreach ($rawEquipments as $rawEq) {
        $equipments[] = _jeedom2ha_build_export_equipment($rawEq);
      }

      // 5. Story 4.3 — Résumé basé sur le modèle 4D (perimetre + statut)
      // La catégorie partially_published disparaît — absorbée par statut=publie, ecart=false
      $summary = _jeedom2ha_build_export_summary($equipments);

      // 6. Warning si aucun équipement en mémoire
      $warning = empty($equipments) ? 'Aucune donnée en mémoire : effectuez un scan d\'abord.' : null;

      // 7. Pseudonymisation + exclusion traceability si mode pseudo activé
      // Note : detail et remediation proviennent de templates fixes sans noms réels
      // (_DIAGNOSTIC_MESSAGES côté daemon) — ils sont conservés en mode pseudo.
      if ($pseudonymize && !empty($equipments)) {
        $equipments = _jeedom2ha_pseudonymize($equipments);
        foreach ($equipments as &$eq) {
          unset($eq['traceability']);  // traceability exclu en mode pseudo (risque champs contextuels)
        }
        unset($eq);
      }

      ajax::success([
        'export_format_version' => '2.0',  // Story 4.3 : ajout champs 4D, résumé 4D (plus de partially_published)
        'generated_at'          => gmdate('Y-m-d\TH:i:s\Z'),
        'pseudonymized'         => $pseudonymize,
        'versions'              => $versions,
        'summary'               => $summary,
        'warning'               => $warning,
        'equipments'            => $equipments,
      ]);
    }
    else if ($action == 'saveFilteringConfig') {
      // Story 25.9 : seules `excludedPlugins` et `confidencePolicy` sont écrites. La clé des pièces exclues n'est ni écrite ni
      // effacée ici (elle ne s'écrit que depuis la surface, route saveRoomExclusion) : une ancienne page restée ouverte ne la
      // périme plus.
      require_once __DIR__ . '/../php/jeedom2ha_excluded_plugins.php'; // fonctions pures, sans cœur Jeedom
      jeedom2ha_save_filtering_config(
        array(
          'excludedPlugins'  => init('excludedPlugins', ''),
          'confidencePolicy' => init('confidencePolicy', 'sure_probable'),
        ),
        function (string $key, string $value) {
          config::save($key, $value, 'jeedom2ha');
        },
        function (string $level, string $message) {
          log::add('jeedom2ha', $level, $message);
        }
      );
      ajax::success(['saved' => true]);
    }
    else if ($action == 'saveRoomExclusion') {
      // Story 25.8 (D2) — exclusion d'une pièce depuis la surface : lit, modifie puis écrit la SEULE clé
      // `excludedObjects` (jamais excludedPlugins ni confidencePolicy). Aucun appel au démon, aucune relecture
      // implicite : l'interface enchaîne explicitement la relecture après la confirmation chiffrée.
      require_once __DIR__ . '/../php/jeedom2ha_room_exclusion.php'; // fonctions pures, sans cœur Jeedom
      $result = jeedom2ha_save_room_exclusion(
        init('objectId', ''),
        init('excluded', ''),
        function (int $objectId) {
          return is_object(jeeObject::byId($objectId));
        },
        function () {
          return (string) config::byKey('excludedObjects', 'jeedom2ha', '');
        },
        function (string $value) {
          config::save('excludedObjects', $value, 'jeedom2ha');
        },
        function (string $level, string $message) {
          log::add('jeedom2ha', $level, $message);
        }
      );
      ajax::success($result);
    }
    else if ($action == 'saveScenarioPublication') {
      // Front v3 (Lot 4a, option B) — publier / ne plus publier des scénarios : `ids_to_publish` et `ids_to_unpublish`,
      // listes JSON d'identifiants (ex. `[12,15]`). Met à jour `publishedScenarios` et `knownScenarioIds` (migration
      // faite d'abord si besoin), puis relit Jeedom : le démon publie les nouveaux et retire les autres par le chemin
      // `unpublish` existant. Rien n'est écrit si la demande est invalide.
      $saved = jeedom2ha_save_scenario_publication(
        init('ids_to_publish', ''),
        init('ids_to_unpublish', ''),
        jeedom2ha::scenarioPublicationDeps()
      );
      // Choix enregistré : empreinte invalidée AVANT toute extraction qui peut échouer, pour que la tâche périodique
      // resynchronise quoi qu'il arrive à la relecture ci-dessous (revue P2 #399).
      jeedom2ha::invalidateDecisionFingerprintBeforeSync();
      try {
        $rescan = _jeedom2ha_scenario_publication_rescan();
      } catch (\Throwable $e) {
        log::add('jeedom2ha', 'warning', '[SCENARIO] Relecture après le choix des scénarios échouée : ' . $e->getMessage());
        $rescan = array('status' => 'error', 'message' => 'Relecture échouée : le choix est enregistré, il sera appliqué à la prochaine synchro');
      }
      ajax::success(array(
        'saved' => true,
        'ids_to_publish' => $saved['ids_to_publish'],
        'ids_to_unpublish' => $saved['ids_to_unpublish'],
        'rescan' => $rescan,
      ));
    }
    else if ($action == 'executeHaAction') {
      // Story 5.1 — Relay strict de la façade backend unique /action/execute.
      // Aucun calcul local : les paramètres sont transmis au daemon tel quel.
      // Story 19.6 (AC1, AC3, AC4, AC5, AC8) — orchestration déléguée à la fonction pure
      // jeedom2ha_dispatch_action_relay (budget fixe R, sonde de statut, échéance au démon).
      $params = array(
        'intention' => init('intention', ''),
        'portee'    => init('portee', ''),
        'selection' => json_decode(init('selection', '[]'), true),
      );
      if (!is_array($params['selection'])) {
        $params['selection'] = [];
      }

      // Story 19.5 (AC6) — pour 'publier' uniquement : étendre la portée en eq_id
      // AVANT toute lecture de valeur, puis lire les valeurs courantes (lecture
      // seule, getCache('value', null), jamais execCmd) pour transmission au démon.
      // FR49 (12.4, revue Codex) — infos d'alarme LUES à null au clic : envoyées à part
      // (`current_values_null`), pour que le démon distingue « lu à null » de « non lu ».
      $alarmReadNull = new ArrayObject();
      $collectClickValues = ($params['intention'] === 'publier') ? function () use ($params, $alarmReadNull) {
        return _jeedom2ha_collect_click_values(
          (string)$params['portee'],
          $params['selection'],
          function ($pieceId) {
            $ids = [];
            foreach (eqLogic::byObjectId($pieceId) as $eq) {
              if ($eq->getEqType_name() !== 'jeedom2ha') {
                $ids[] = $eq->getId();
              }
            }
            return $ids;
          },
          function () {
            $ids = [];
            foreach (eqLogic::all() as $eq) {
              if ($eq->getEqType_name() !== 'jeedom2ha') {
                $ids[] = $eq->getId();
              }
            }
            return $ids;
          },
          function ($eqId) {
            $cmds = [];
            foreach (cmd::byEqLogicId($eqId) as $cmd) {
              $cmds[] = ['cmd_id' => $cmd->getId(), 'type' => $cmd->getType(), '_cmd' => $cmd];
              $cmds[count($cmds) - 1]['alarm_info'] = jeedom2ha_alarm_is_info_cmd($cmd->getGeneric_type(), $cmd->getLogicalId(), $cmd->getEqType_name());
            }
            return $cmds;
          },
          function ($c) use ($alarmReadNull) {
            return jeedom2ha_alarm_click_read($c, $c['_cmd']->getCache('value', null), $alarmReadNull);
          },
          function (string $message) {
            log::add('jeedom2ha', 'warning', $message);
          },
          // Story 19.6 (AC2) — échéance explicite de 10 s au plus pour la lecture au clic.
          function () {
            return microtime(true);
          },
          (float)JEEDOM2HA_ACTION_BUDGET_CLICK_READ_DEADLINE_S
        );
      } : null;

      $result = jeedom2ha_dispatch_action_relay(
        (string)$params['intention'],
        $params,
        function (int $timeoutS, int $maxAttempts) {
          return jeedom2ha::callDaemon('/system/status', null, 'GET', $timeoutS, $maxAttempts);
        },
        $collectClickValues,
        function (array $callParams, int $timeoutS) use ($alarmReadNull) {
          $callParams = jeedom2ha_alarm_add_click_null_reads($callParams, $alarmReadNull);
          return jeedom2ha::callDaemon('/action/execute', $callParams, 'POST', $timeoutS, 1);
        },
        function (array $daemonResult) use ($params) {
          // Story 19.5 (AC11) — réalignement des listeners d'état après « publier » seulement,
          // budget 3 s / une tentative, jamais d'exception vers l'UI (fonction pure testée).
          jeedom2ha_realign_after_action(
            (string)$params['intention'],
            $daemonResult,
            function (int $timeout, int $maxAttempts) {
              return jeedom2ha::syncStateListeners(null, $timeout, $maxAttempts);
            },
            function (string $message) {
              log::add('jeedom2ha', 'warning', $message);
            }
          );
        },
        // Correction de revue (bloc C) — niveau porté par l'appelant : 'error' démon
        // injoignable, 'warning' dépassement AC5 ou refus 409, 'info' ligne de budget AC1.
        function (string $level, string $message) {
          log::add('jeedom2ha', $level, $message);
        },
        function () {
          return microtime(true);
        }
      );

      ajax::success($result);
    }
    else if ($action == 'getMappingOverrides') {
      // Story 16.5 — arbre de mapping par équipement (lecture seule) pour le triptyque.
      $eqId = init('eqId', '');
      if ($eqId === '' || !ctype_digit((string)$eqId)) {
        throw new Exception(__('eqId invalide', __FILE__));
      }
      // Story A1 (audit) : lecture d'un seul eqId, indépendante de la taille du parc → budget
      // court fixe conservé (une seule tentative n'est pas imposée : comportement d'origine).
      $result = jeedom2ha::callDaemon('/system/mapping_overrides/' . (int)$eqId, null, 'GET', JEEDOM2HA_RELAY_BUDGET_SHORT_S);
      if ($result === null) {
        log::add('jeedom2ha', 'error', '[MAPPING-OVERRIDE] Le démon n\'a pas répondu (timeout 15s)');
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else if ($action == 'getEquipmentStates') {
      // Story 25.2 — états de tous les équipements en un appel (lecture seule, cache côté démon).
      // `refresh=1` est réservé au bouton « Actualiser » : le démon invalide son cache lui-même.
      // Story A1 (audit) : lecture unique indépendante de la taille du parc (cache démon) → budget
      // court fixe, comme getMappingOverrides.
      $endpoint = '/system/equipment_states';
      if (in_array((string)init('refresh', ''), array('1', 'true'), true)) {
        $endpoint .= '?refresh=1';
      }
      $result = jeedom2ha::callDaemon($endpoint, null, 'GET', JEEDOM2HA_RELAY_BUDGET_SHORT_S);
      if ($result === null) {
        log::add('jeedom2ha', 'error', '[EQUIPMENT-STATES] Le démon n\'a pas répondu (timeout 15s)');
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else if ($action == 'previewMappingOverride') {
      // Story 16.5 — dry-run instantané (lecture seule, aucune persistance) via 16.6.
      // callDaemon enveloppe déjà le payload dans une clé 'payload' : on passe donc
      // les champs à plat (ne jamais pré-wrapper, sinon double imbrication côté daemon).
      // Story 20-2 (P1, revue ClaudeBox X4 point 1) : relaie aussi `publicationPolicy`
      // (aperçu d'exclusion/forçage), via la fonction pure _jeedom2ha_build_override_preview_params.
      $params = _jeedom2ha_build_override_preview_params(
        init('eqId', ''),
        init('cmdId', ''),
        (string)init('haEntityType', ''),
        (string)init('publicationPolicy', '')
      );
      $result = jeedom2ha::callDaemon('/system/overrides/preview', $params, 'POST', 15);
      if ($result === null) {
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else if ($action == 'saveMappingOverride') {
      // Story 16.5 — persistance de l'override sur succès du dry-run (auto-validation).
      // Payload à plat : callDaemon ajoute lui-même la clé 'payload' (cf. previewMappingOverride).
      $params = array(
        'jeedom_eq_id'   => (int)init('eqId', 0),
        'jeedom_cmd_id'  => (int)init('cmdId', 0),
        'ha_entity_type' => init('haEntityType', ''),
      );
      $result = jeedom2ha::callDaemon('/action/mapping_override', $params, 'POST', 15);
      if ($result === null) {
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else if ($action == 'savePublicationOverride') {
      $eqId = init('eqId', '');
      $cmdId = init('cmdId', '');
      $policy = init('publicationPolicy', '');
      if (!ctype_digit((string)$eqId) || !in_array($policy, array('exclude', 'force_publish'), true)) {
        throw new Exception(__('Override de publication invalide', __FILE__));
      }
      $payload = array('jeedom_eq_id' => (int)$eqId, 'publication_policy' => $policy);
      if ($cmdId !== '') {
        if (!ctype_digit((string)$cmdId)) {
          throw new Exception(__('cmdId invalide', __FILE__));
        }
        $payload['jeedom_cmd_id'] = (int)$cmdId;
      }
      $result = jeedom2ha::callDaemon('/action/publication_override', $payload, 'POST', 15);
      if ($result === null) {
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else if ($action == 'revertMappingOverride') {
      // Story 16.5 — retour au mode auto (par commande si cmdId fourni, sinon équipement).
      $payload = array('jeedom_eq_id' => (int)init('eqId', 0));
      $cmdId = init('cmdId', '');
      if ($cmdId !== '' && ctype_digit((string)$cmdId)) {
        $payload['jeedom_cmd_id'] = (int)$cmdId;
      }
      // Payload à plat : callDaemon ajoute lui-même la clé 'payload' (cf. previewMappingOverride).
      $result = jeedom2ha::callDaemon('/action/mapping_override_revert', $payload, 'POST', 15);
      if ($result === null) {
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else if ($action == 'revertPublicationOverride') {
      $eqId = init('eqId', '');
      $cmdId = init('cmdId', '');
      if (!ctype_digit((string)$eqId) || ($cmdId !== '' && !ctype_digit((string)$cmdId))) {
        throw new Exception(__('Override de publication invalide', __FILE__));
      }
      $payload = array('jeedom_eq_id' => (int)$eqId);
      if ($cmdId !== '') {
        $payload['jeedom_cmd_id'] = (int)$cmdId;
      }
      // Front v3 (Lot 7) : `scope=command` (cmdId obligatoire) ne retire que le réglage de publication de CETTE commande ;
      // types HA et réglages des autres commandes intacts (« Annuler » après « Publier quand même »).
      if (init('scope', '') === 'command') {
        if ($cmdId === '') {
          throw new Exception(__('Override de publication invalide', __FILE__));
        }
        $payload['scope'] = 'command';
        $result = jeedom2ha::callDaemon('/action/publication_override_revert', $payload, 'POST', 15);
        if ($result === null) {
          throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
        }
        ajax::success($result);
      }
      // Front v2 (Lot 6) : `scope=equipment` (sans cmdId) ne retire que le réglage de publication de l'équipement ;
      // absent, comportement inchangé (retour complet en automatique, CC-19).
      $revertScope = init('scope', '');
      if ($revertScope !== '') {
        if ($revertScope !== 'equipment' || $cmdId !== '') {
          throw new Exception(__('Override de publication invalide', __FILE__));
        }
        $payload['scope'] = 'equipment';
      }
      $result = jeedom2ha::callDaemon('/action/publication_override_revert', $payload, 'POST', 15);
      if ($result === null) {
        throw new Exception(__('Le démon ne répond pas (timeout API) — vérifiez qu\'il est bien démarré', __FILE__));
      }
      ajax::success($result);
    }
    else {
      throw new Exception(__('Aucune méthode correspondante à', __FILE__) . ' : ' . $action);
    }
}
catch (Exception $e) {
    ajax::error(displayException($e), $e->getCode());
}
}
