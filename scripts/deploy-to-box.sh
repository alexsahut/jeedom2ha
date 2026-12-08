#!/bin/bash
# =============================================================================
# DEV/TEST ONLY — deploy-to-box.sh
#
# Utilitaire de déploiement LOCAL → box Jeedom de test.
# Ce script N'EST PAS la procédure de release du projet.
# Distribution canonique : main → beta → stable → Jeedom Market.
#
# Les primitives jeedom2ha_* et les patterns de commandes sont calés sur
# le contrat terrain documenté dans :
#   _bmad-output/implementation-artifacts/jeedom2ha-test-context-jeedom-reel.md
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
FILTER_FILE="${REPO_ROOT}/.rsync-plugin-deploy.filter"
ENV_FILE="${REPO_ROOT}/.env"
VERSION_FILE_LIB="${SCRIPT_DIR}/deploy-version-file.sh"
ROLLBACK_LIB="${SCRIPT_DIR}/deploy-rollback-lib.sh"
INVENTORY_DIFF_LIB="${SCRIPT_DIR}/deploy-inventory-diff.sh"
PROMOTE_LIB="${SCRIPT_DIR}/deploy-promote-lib.sh"

_fail() { echo "ERROR: $*" >&2; exit 1; }

DRY_RUN=false
RESTART_DAEMON=false
CLEANUP_DISCOVERY=false
SKIP_POST_DEPLOY=false
STOP_DAEMON_CLEANUP=false
ROLLBACK_ARCHIVE=""
REQUESTED_SHA=""

# --- Parse args ---
while [[ "$#" -gt 0 ]]; do
  case "$1" in
    --sha)
       [[ "$#" -ge 2 && -n "$2" && "${2:0:2}" != "--" ]] || {
         echo "ERROR: --sha requires a value." >&2; exit 1;
       }
       REQUESTED_SHA="$2"
       shift ;;
    --dry-run)            DRY_RUN=true ;;
    --restart-daemon)     RESTART_DAEMON=true ;;
    --cleanup-discovery)  CLEANUP_DISCOVERY=true ;;
    --skip-post-deploy)    SKIP_POST_DEPLOY=true ;;
    --stop-daemon-cleanup) STOP_DAEMON_CLEANUP=true ;;
    --rollback)
       [[ "$#" -ge 2 && -n "$2" && "${2:0:2}" != "--" ]] || {
         echo "ERROR: --rollback requires a remote .tar.gz archive path." >&2; exit 1;
       }
       ROLLBACK_ARCHIVE="$2"
       shift ;;
    *) echo "ERROR: Unknown argument: $1" >&2
       echo "Usage: $0 --sha <sha> [--dry-run] [--restart-daemon] [--cleanup-discovery] [--skip-post-deploy]" >&2
       echo "       $0 --sha <sha> --rollback <remote-archive.tar.gz>" >&2
       echo "       $0 --sha <sha> --stop-daemon-cleanup  (mode dédié — incompatible avec les autres options)" >&2
       exit 1 ;;
  esac
  shift
done

# =============================================================================
# GARDE-FOU SHA (CC-56) — littéralement la première action du script après le
# parsing des arguments : avant le sourcing des libs, avant le chargement de
# .env (donc avant toute lecture de secret) et avant les guardrails CI
# ci-dessous. Un lancement accidentel (ex. incident du 2026-10-11 19:20, où un
# prompt corrompu a fait exécuter ce script sans argument par un shell
# interne) ne doit produire aucun effet, quel que soit le mode demandé et
# même si --sha n'est pas reconnu par la boucle ci-dessus. S'applique à tous
# les modes (déploiement standard, --dry-run, --rollback,
# --stop-daemon-cleanup, --cleanup-discovery) : aucune raison identifiée de
# dispenser un mode plutôt qu'un autre d'une confirmation explicite du SHA.
# =============================================================================
[[ -n "${REQUESTED_SHA}" ]] \
  || _fail "--sha <sha> est obligatoire (garde-fou CC-56) : passez explicitement \$(git rev-parse HEAD), y compris pour --dry-run/--rollback/--stop-daemon-cleanup."
_actual_head=$(git -C "${REPO_ROOT}" rev-parse HEAD)
[[ "${REQUESTED_SHA}" == "${_actual_head}" ]] \
  || _fail "--sha ${REQUESTED_SHA} ne correspond pas à HEAD (${_actual_head}) ; refus (garde-fou CC-56)."

# jeedom2ha_render_version_content / jeedom2ha_write_version_file_atomic —
# testées sans ssh dans tests/unit/test_deploy_version_file.py.
# jeedom2ha_diff_topic_lists (diff d'inventaire MQTT, point 8) — testée sans
# ssh dans tests/unit/test_deploy_inventory_diff.py ; exécutée en LOCAL ici
# (le contenu avant/après est rapatrié par ssh+cat, mais le diff lui-même ne
# touche à aucune box).
# shellcheck disable=SC1090
source "${VERSION_FILE_LIB}"
# jeedom2ha_verify_ci_green (garde-fou CI, CC-50) — testée dans
# tests/unit/test_deploy_ci_gate_lib.py avec `gh` mocké.
# shellcheck disable=SC1090
source "${SCRIPT_DIR}/deploy-ci-gate-lib.sh"
# shellcheck disable=SC1090
source "${INVENTORY_DIFF_LIB}"
# Read-only SSH configuration primitives shared with parity-snapshot.sh.
source "${SCRIPT_DIR}/box-readonly-lib.sh"

# ROLLBACK_LIB (jeedom2ha_validate_rollback_archive / jeedom2ha_backup_plugin_dir /
# jeedom2ha_stop_daemon_with_pid_fallback — points 5, 6, 7) n'est PAS sourcée
# ici : ses fonctions ne s'exécutent que sur la box, via
# jeedom2ha_rollback_archive qui concatène ce fichier devant le script
# distant (même convention que VERSION_FILE_LIB plus bas pour l'écriture du
# fichier VERSION). Testée sans ssh dans tests/unit/test_deploy_rollback_lib.py.

# Load .env if present
if [[ -f "${ENV_FILE}" ]]; then
  set -o allexport
  # shellcheck disable=SC1090
  source "${ENV_FILE}"
  set +o allexport
fi

# --- Defaults ---
JEEDOM_BOX_HOST="${JEEDOM_BOX_HOST:-}"
# Utilisateur SSH : pas de connexion root directe sur Jeedom standard.
# Utiliser un user avec sudo NOPASSWD (ex: asahut).
JEEDOM_BOX_USER="${JEEDOM_BOX_USER:-clawcode}"
JEEDOM_BOX_PORT="${JEEDOM_BOX_PORT:-22}"
JEEDOM_BOX_PATH="${JEEDOM_BOX_PATH:-/var/www/html/plugins/jeedom2ha}"
# Répertoire de staging sur la box (accessible en écriture par JEEDOM_BOX_USER).
# Le déploiement est en 2 étapes : rsync → staging, puis sudo → plugin dir.
JEEDOM_STAGING_DIR="${JEEDOM_STAGING_DIR:-/home/${JEEDOM_BOX_USER}/jeedom2ha-staging}"
# Répertoire d'archives (backup du plugin existant avant écrasement).
# Dossier en 700, chaque archive tar.gz en 600 (point 4b — hygiène des permissions).
JEEDOM_BACKUP_DIR="${JEEDOM_BACKUP_DIR:-/home/${JEEDOM_BOX_USER}/jeedom2ha-backups}"
# JEEDOM_ROOT est utilisé par PHP via getenv("JEEDOM_ROOT") sur la box
JEEDOM_ROOT="${JEEDOM_ROOT:-/var/www/html}"

# Initialisés par jeedom2ha_refresh_secret
LOCAL_SECRET=""
DAEMON_PORT="55080"
DAEMON_API="http://127.0.0.1:55080"

# MQTT credentials pour cleanup — initialisés par la section cleanup
_mqtt_host=""; _mqtt_port="1883"; _mqtt_user=""; _mqtt_pass=""

# Chemins des fichiers d'inventaire MQTT avant/après — initialisés par
# jeedom2ha_inventory_discovery (point 8, diff affiché en fin de déploiement).
INVENTORY_BEFORE_FILE=""
INVENTORY_AFTER_FILE=""

# Archive de sauvegarde créée par --rollback avant d'écraser le plugin en
# place (point 7, rollback réversible) — initialisée par jeedom2ha_rollback_archive.
PRE_ROLLBACK_BACKUP_ARCHIVE=""

# =============================================================================
# GUARDRAILS
# =============================================================================

# Normal deploys must be reproducible from a committed, CI-validated SHA.  We
# query the GitHub check-runs endpoint directly rather than `gh pr checks`:
# a commit can be deployable even when it has no open PR, and this endpoint is
# explicitly scoped to the exact SHA that is copied by rsync below.
jeedom2ha_verify_deploy_source() {
  _deploy_sha=$(git -C "${REPO_ROOT}" rev-parse HEAD)
  [[ -z "$(git -C "${REPO_ROOT}" status --porcelain)" ]] \
    || _fail "Refus de déployer : l'arbre Git local est sale (fichiers non suivis inclus)."

  _origin_url=$(git -C "${REPO_ROOT}" config --get remote.origin.url 2>/dev/null || true)
  _github_repo=$(sed -E -n 's#^(git@github\.com:|https://github\.com/)([^/]+/[^/.]+)(\.git)?$#\2#p' <<< "${_origin_url}")
  [[ -n "${_github_repo}" ]] || _fail "Impossible de déterminer le dépôt GitHub depuis origin (${_origin_url:-absent})."

  jeedom2ha_verify_ci_green "${_github_repo}" "${_deploy_sha}" || exit 1
  echo "  Source Git validée : ${_deploy_sha} (arbre propre, check-runs GitHub verts, runs push/PR/dispatch de la branche ${JEEDOM2HA_DEPLOY_CI_BRANCH:-main})."
}

# Point 9 — un tag resté local ne sert à rien pour la traçabilité partagée :
# on le pousse vers origin après l'avoir créé en local. Non bloquant : le
# déploiement a déjà réussi à ce stade (fichiers en place, healthcheck OK) ;
# un souci réseau ponctuel sur le push ne doit pas faire échouer le script
# après coup — juste avertir, le tag local reste disponible pour un push
# manuel ultérieur. Extraite en fonction (pure git, aucun ssh) pour être
# testable unitairement sans dérouler tout le flux de déploiement.
jeedom2ha_create_and_push_deploy_tag() {
  local _sha="$1" _ts="$2"
  local _tag="deploy-${_sha}-$(date -u +%Y%m%dT%H%M%SZ)"
  GIT_COMMITTER_DATE="$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    git -C "${REPO_ROOT}" tag -a "${_tag}" "${_sha}" \
      -m "DEV/TEST box deploy ${_sha} (${_ts})"
  echo "  Tag annoté créé : ${_tag}"
  if git -C "${REPO_ROOT}" push origin "${_tag}"; then
    echo "  Tag poussé vers origin : ${_tag}"
  else
    echo "WARNING: push du tag ${_tag} vers origin a échoué (tag local conservé)." >&2
  fi
}

# --stop-daemon-cleanup est un mode dédié, incompatible avec les autres options opérationnelles.
if [[ "${STOP_DAEMON_CLEANUP}" == "true" ]]; then
  _conflicts=()
  [[ "${DRY_RUN}"           == "true" ]] && _conflicts+=(--dry-run)
  [[ "${RESTART_DAEMON}"    == "true" ]] && _conflicts+=(--restart-daemon)
  [[ "${CLEANUP_DISCOVERY}" == "true" ]] && _conflicts+=(--cleanup-discovery)
  [[ "${SKIP_POST_DEPLOY}"  == "true" ]] && _conflicts+=(--skip-post-deploy)
  if [[ "${#_conflicts[@]}" -gt 0 ]]; then
    _fail "--stop-daemon-cleanup est un mode stop+cleanup dédié.
       Il est incompatible avec : ${_conflicts[*]}
       Utilisez --stop-daemon-cleanup seul, ou --cleanup-discovery [--restart-daemon] pour le mode nominal."
  fi
fi

if [[ -n "${ROLLBACK_ARCHIVE}" ]]; then
  [[ "${DRY_RUN}" == "false" && "${RESTART_DAEMON}" == "false" \
     && "${CLEANUP_DISCOVERY}" == "false" && "${SKIP_POST_DEPLOY}" == "false" \
     && "${STOP_DAEMON_CLEANUP}" == "false" ]] \
    || _fail "--rollback est un mode dédié et ne peut pas être combiné avec d'autres options."
  [[ "${ROLLBACK_ARCHIVE}" == /* && "${ROLLBACK_ARCHIVE}" == *.tar.gz ]] \
    || _fail "--rollback attend un chemin absolu vers une archive .tar.gz distante."
fi

[[ -z "${JEEDOM_BOX_HOST}" ]]                         && _fail "JEEDOM_BOX_HOST is not set."
[[ -z "${JEEDOM_BOX_PATH}" ]]                         && _fail "JEEDOM_BOX_PATH is empty."
[[ "${JEEDOM_BOX_PATH:0:1}" != "/" ]]                 && _fail "JEEDOM_BOX_PATH must be absolute."
[[ "${JEEDOM_BOX_PATH}" != */plugins/jeedom2ha ]]     && \
  _fail "JEEDOM_BOX_PATH='${JEEDOM_BOX_PATH}' must end with /plugins/jeedom2ha."
_depth=$(awk -F'/' '{print NF-1}' <<< "${JEEDOM_BOX_PATH}")
[[ "${_depth}" -lt 4 ]]                               && _fail "JEEDOM_BOX_PATH too shallow (depth=${_depth})."

# jq requis localement pour le parsing JSON.
# Le script ne l'utilise pas sur la box distante.
command -v jq &>/dev/null || _fail "jq is required locally. Install: brew install jq"

# This is deliberately before the first ssh/rsync invocation.  A rejected
# source must leave the test box entirely untouched.
if [[ -z "${ROLLBACK_ARCHIVE}" && "${STOP_DAEMON_CLEANUP}" == "false" ]]; then
  echo "--- Garde-fous source..."
  jeedom2ha_verify_deploy_source
  echo ""
fi

SSH_TARGET="${JEEDOM_BOX_USER}@${JEEDOM_BOX_HOST}"
SSH_OPTS=(-p "${JEEDOM_BOX_PORT}" -o "BatchMode=yes" -o "StrictHostKeyChecking=accept-new")

# =============================================================================
# PRÉ-CHECKS CONNEXION
# Effectués avant toute opération, y compris dry-run.
# =============================================================================

echo "--- Pré-checks..."
ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" true 2>/dev/null \
  || _fail "Connexion SSH impossible pour ${SSH_TARGET}. Vérifiez clé SSH et accès."

ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" "sudo -n true" 2>/dev/null \
  || _fail "sudo -n true échoué pour ${JEEDOM_BOX_USER}@${JEEDOM_BOX_HOST}.
       Sans sudo NOPASSWD, le déploiement vers ${JEEDOM_BOX_PATH} est impossible.
       Ajoutez dans /etc/sudoers: ${JEEDOM_BOX_USER} ALL=(ALL) NOPASSWD: ALL"
echo "  SSH OK | sudo OK"
echo ""

# =============================================================================
# PRIMITIVES TERRAIN
# Patterns calés sur jeedom2ha-test-context-jeedom-reel.md, section 0 et 2.
# =============================================================================

# Construit /tmp/jeedom2ha-sync-body.json sur la box (fichier canonique du contrat terrain).
# Format: {"payload": <topology>} — identique à la section 2 du terrain doc.
# Requiert jeedom2ha.class.php explicitement (pattern terrain, pas d'autoload CLI implicite).
jeedom2ha_build_sync_body() {
  ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
sudo rm -f /tmp/jeedom2ha-sync-body.json
sudo env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
require_once getenv("JEEDOM_ROOT") . "/plugins/jeedom2ha/core/class/jeedom2ha.class.php";
echo json_encode(["payload" => jeedom2ha::getFullTopology()], JSON_UNESCAPED_SLASHES);
' | sudo tee /tmp/jeedom2ha-sync-body.json >/dev/null
echo "  sync-body: \$(wc -c < /tmp/jeedom2ha-sync-body.json) bytes → /tmp/jeedom2ha-sync-body.json"
REMOTE
}

# Exécute un appel curl vers l'API daemon locale (127.0.0.1) sur la box, en
# transmettant X-Local-Secret via un fichier de config curl (-K) chmod 600
# écrit et supprimé côté distant (trap EXIT) — le secret ne transite jamais
# par l'argv de ssh ou de curl, ni localement ni sur la box (CC-20).
# LOCAL_SECRET est restitué octet pour octet côté distant via printf %q
# (source bash valide, transmise en stdin — jamais en argument de commande),
# puis échappé au format attendu par curl -K (\\ puis " → voir curl.se,
# section "-K, --config" : une valeur entre guillemets échappe \\ et \").
# Args: $1=url, $2=max-time, $3=méthode (GET|POST, défaut GET),
#       $4=fichier --data-binary distant (optionnel).
jeedom2ha_curl_with_secret() {
  local _url="$1" _max_time="$2" _method="${3:-GET}" _data_file="${4:-}"
  local _secret_src _url_src _max_time_src _method_src _data_file_src
  printf -v _secret_src '%q' "${LOCAL_SECRET}"
  printf -v _url_src '%q' "${_url}"
  printf -v _max_time_src '%q' "${_max_time}"
  printf -v _method_src '%q' "${_method}"
  printf -v _data_file_src '%q' "${_data_file}"
  { printf 'LOCAL_SECRET=%s\nURL=%s\nMAX_TIME=%s\nMETHOD=%s\nDATA_FILE=%s\n' \
      "${_secret_src}" "${_url_src}" "${_max_time_src}" "${_method_src}" "${_data_file_src}"
    cat <<'REMOTE'
set -euo pipefail
_secret_esc=${LOCAL_SECRET//\\/\\\\}
_secret_esc=${_secret_esc//\"/\\\"}
_cfg=$(mktemp)
chmod 600 "${_cfg}"
trap 'rm -f "${_cfg}"' EXIT
{
  echo 'silent'
  echo 'show-error'
  printf 'max-time = %s\n' "${MAX_TIME}"
  printf 'header = "X-Local-Secret: %s"\n' "${_secret_esc}"
  if [[ "${METHOD}" == "POST" ]]; then
    echo 'request = POST'
    echo 'header = "Content-Type: application/json"'
  fi
  [[ -n "${DATA_FILE}" ]] && printf 'data-binary = @%s\n' "${DATA_FILE}"
  printf 'url = "%s"\n' "${URL}"
} > "${_cfg}"
curl -K "${_cfg}"
REMOTE
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s
}

# GET /system/status sur la box (daemon 127.0.0.1 seulement, X-Local-Secret).
# Pattern terrain doc section 1.
jeedom2ha_status() {
  jeedom2ha_curl_with_secret "${DAEMON_API}/system/status" 5 GET
}

# Arrête le daemon via jeedom2ha::deamon_stop() (SIGTERM + SIGKILL fallback après 10s).
# Pattern aligné avec le contrat plugin — arrêt par PID file, pas via jeeApi.php.
jeedom2ha_stop_daemon() {
  ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
sudo -u www-data env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
require_once getenv("JEEDOM_ROOT") . "/plugins/jeedom2ha/core/class/jeedom2ha.class.php";
jeedom2ha::deamon_stop();
'
echo "  jeedom2ha::deamon_stop() appelé."
REMOTE
}

# POST /action/sync en utilisant /tmp/jeedom2ha-sync-body.json sur la box.
# Pattern terrain doc section 2.
jeedom2ha_sync() {
  jeedom2ha_curl_with_secret "${DAEMON_API}/action/sync" 20 POST /tmp/jeedom2ha-sync-body.json
}

# Snapshot retained topics on the box next to deploy backups for manual diffs.
jeedom2ha_inventory_discovery() {
  local _phase="$1"
  local _mqtt_host_src _mqtt_port_src _backup_dir_src _phase_src
  [[ -n "${_mqtt_host}" ]] || { echo "WARNING: mqtt2 host introuvable — inventaire ${_phase} ignoré." >&2; return 0; }
  printf -v _mqtt_host_src '%q' "${_mqtt_host}"
  printf -v _mqtt_port_src '%q' "${_mqtt_port}"
  printf -v _backup_dir_src '%q' "${JEEDOM_BACKUP_DIR}"
  printf -v _phase_src '%q' "${_phase}"
  { printf 'MQTT_HOST=%s\nMQTT_PORT=%s\nBACKUP_DIR=%s\nPHASE=%s\nset -euo pipefail\n' \
      "${_mqtt_host_src}" "${_mqtt_port_src}" "${_backup_dir_src}" "${_phase_src}"
    jeedom2ha_mqtt_auth_snippet
    cat <<'REMOTE'
command -v mosquitto_sub &>/dev/null || { echo "WARNING: mosquitto_sub absent — inventaire ignoré." >&2; exit 0; }
_auth=(-h "${MQTT_HOST}" -p "${MQTT_PORT}")
sudo mkdir -p "${BACKUP_DIR}/inventory"
sudo chmod 700 "${BACKUP_DIR}/inventory"
sudo chown "$(id -un):$(id -gn)" "${BACKUP_DIR}/inventory"
_file="${BACKUP_DIR}/inventory/jeedom2ha-discovery-${PHASE}-$(date -u +%Y%m%dT%H%M%SZ).txt"
TOPICS=$(jeedom2ha_mqtt_run mosquitto_sub "${_auth[@]}" -W 2 -t 'homeassistant/+/+/config' -F '%t' 2>/dev/null || true)
printf '%s\n' "${TOPICS}" | grep '/jeedom2ha_' | sort -u | sudo tee "${_file}" >/dev/null || true
sudo chmod 600 "${_file}"
sudo chown "$(id -un):$(id -gn)" "${_file}"
echo "__JEEDOM2HA_INVENTORY_FILE__=${_file}"
echo "  Inventaire ${PHASE}: ${_file}"
REMOTE
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s
}

# jeedom2ha_fetch_inventory_content <remote_file>
# Rapatrie localement le contenu d'un fichier d'inventaire écrit par
# jeedom2ha_inventory_discovery, pour que jeedom2ha_diff_topic_lists
# (bibliothèque pure bash, point 8) puisse calculer le diff. Chaîne vide si
# <remote_file> est vide ou introuvable — jeedom2ha_diff_topic_lists gère
# ce cas sans erreur.
jeedom2ha_fetch_inventory_content() {
  local _remote_file="$1"
  [[ -n "${_remote_file}" ]] || { echo ""; return 0; }
  ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" "sudo cat '${_remote_file}'" 2>/dev/null || echo ""
}

jeedom2ha_rollback_archive() {
  local _archive="$1"
  local _archive_src _plugin_path_src _jeedom_root_src _backup_dir_src _box_user_src
  echo "--- Rollback archive → ${JEEDOM_BOX_PATH}/"
  printf -v _archive_src '%q' "${_archive}"
  printf -v _plugin_path_src '%q' "${JEEDOM_BOX_PATH}"
  printf -v _jeedom_root_src '%q' "${JEEDOM_ROOT}"
  printf -v _backup_dir_src '%q' "${JEEDOM_BACKUP_DIR}"
  printf -v _box_user_src '%q' "${JEEDOM_BOX_USER}"
  local _remote_output
  local _remote_status=0
  if _remote_output=$(
    { printf 'ARCHIVE=%s\nPLUGIN_PATH=%s\nJEEDOM_ROOT=%s\nBACKUP_DIR=%s\nBOX_USER=%s\n' \
        "${_archive_src}" "${_plugin_path_src}" "${_jeedom_root_src}" "${_backup_dir_src}" "${_box_user_src}"
      cat "${ROLLBACK_LIB}"
      cat "${PROMOTE_LIB}"
      cat <<'REMOTE'
set -euo pipefail
[[ -r "${ARCHIVE}" ]] || { echo "ERROR: archive inaccessible: ${ARCHIVE}" >&2; exit 1; }

# Point 5 — validation sans pipe direct tar|grep sous pipefail (voir
# jeedom2ha_validate_rollback_archive, ROLLBACK_LIB ci-dessus).
jeedom2ha_validate_rollback_archive "${ARCHIVE}"

_parent=$(dirname "${PLUGIN_PATH}")
_work=$(sudo mktemp -d "${_parent}/.jeedom2ha-rollback.XXXXXX")
# Après un échange, ${_work} contient l'ANCIEN arbre (et ses data/) : on ne
# le supprime plus jamais (conservé ensuite en .jeedom2ha.prev-<ts>).
cleanup() { [[ "${JEEDOM2HA_SWITCH_MODE:-}" == "exchange" ]] || sudo rm -rf "${_work}"; }
trap cleanup EXIT
sudo tar -xzf "${ARCHIVE}" -C "${_work}"
sudo test -d "${_work}/jeedom2ha" || { echo "ERROR: jeedom2ha/ absente après extraction." >&2; exit 1; }

# Point 7 — rollback réversible : archive l'état COURANT du plugin en place
# (code + data/, aucune exclusion) AVANT de l'écraser, même format 700/600
# que les archives de pré-déploiement, sous un préfixe distinct pour ne
# jamais les confondre. Non bloquant si aucun plugin n'est en place (rien à
# perdre) : le rollback doit pouvoir s'appliquer même sur une box vierge.
jeedom2ha_backup_plugin_dir "${PLUGIN_PATH}" "${BACKUP_DIR}" "${BOX_USER}:${BOX_USER}" \
  "jeedom2ha-pre-rollback" "false"

# Point 6 — le plugin en place peut être cassé (c'est le scénario même du
# rollback) : jeedom2ha::deamon_stop() peut donc échouer. On tente d'abord
# la voie normale (classe PHP du plugin), puis on replie sur un arrêt direct
# via le PID file si besoin — la restauration ci-dessous doit avoir lieu
# dans tous les cas, que l'arrêt ait réussi ou non.
jeedom2ha_stop_via_plugin_class() {
  sudo -u www-data env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
require_once getenv("JEEDOM_ROOT") . "/plugins/jeedom2ha/core/class/jeedom2ha.class.php";
jeedom2ha::deamon_stop();
'
}
jeedom2ha_stop_daemon_with_pid_fallback "/tmp/jeedom/jeedom2ha/deamon.pid"

# Plus de « rm -rf puis mv » : entre les deux, plugins/jeedom2ha n'existait
# pas et un accès PHP de Jeedom désactivait le plugin (plugin::byId →
# forceDisablePlugin, incident du 15/11/2026 sur l'étape 1b). L'arbre
# restauré est normalisé (www-data, 755/644) et relu en tant que www-data
# HORS de la vue de Jeedom, puis échangé atomiquement avec le plugin en
# place (deploy-promote-lib.sh). Après un échange, l'ancien arbre (avec
# ses data/) reste dans ${_work} : le trap est levé, et deploy-to-box.sh le
# conserve en .jeedom2ha.prev-<ts> une fois le contrôle Jeedom passé.
jeedom2ha_normalize_plugin_tree "${_work}/jeedom2ha" www-data:www-data
sudo chmod 711 "${_work}"
jeedom2ha_check_tree_readable "${_work}/jeedom2ha" www-data
# Une coupure SSH ne doit pas interrompre la bascule.
trap '' HUP INT TERM PIPE
jeedom2ha_switch_plugin_dir "${_work}/jeedom2ha" "${PLUGIN_PATH}" rollback
if [[ "${JEEDOM2HA_SWITCH_MODE}" == "exchange" ]]; then
  trap - EXIT
  echo "__JEEDOM2HA_PREVIOUS_WORK__=${_work}"
fi
sudo -u www-data env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
require_once getenv("JEEDOM_ROOT") . "/plugins/jeedom2ha/core/class/jeedom2ha.class.php";
if (!jeedom2ha::deamon_start()) { fwrite(STDERR, "deamon_start() returned false\\n"); exit(1); }
'
echo "  Rollback restauré et daemon redémarré sous www-data."
REMOTE
    } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s 2>&1
  ); then
    _remote_status=0
  else
    _remote_status=$?
  fi
  echo "${_remote_output}"
  PRE_ROLLBACK_BACKUP_ARCHIVE=$(sed -n 's/^__JEEDOM2HA_BACKUP_ARCHIVE__=//p' <<< "${_remote_output}")
  PREVIOUS_WORK=$(sed -n 's/^__JEEDOM2HA_PREVIOUS_WORK__=//p' <<< "${_remote_output}" | tail -n 1)
  if [[ -n "${PRE_ROLLBACK_BACKUP_ARCHIVE}" ]]; then
    echo ""
    echo "  Ce rollback est lui-même réversible :"
    printf '    ./scripts/deploy-to-box.sh --sha "$(git rev-parse HEAD)" --rollback %q\n' "${PRE_ROLLBACK_BACKUP_ARCHIVE}"
  fi
  if [[ "${_remote_status}" -ne 0 ]]; then
    echo "ERROR: rollback distant échoué (code ${_remote_status})." >&2
    if [[ -n "${PRE_ROLLBACK_BACKUP_ARCHIVE}" ]]; then
      echo "       Archive de sauvegarde pré-rollback : ${PRE_ROLLBACK_BACKUP_ARCHIVE}" >&2
    fi
    return "${_remote_status}"
  fi
}

# Borne basse du contrôle du journal `plugin` (jeedom2ha_verify_plugin_loaded).
# Prise sur la box, par PHP avec la configuration Jeedom (même fuseau que
# log::add), AVANT toute modification du plugin.
DEPLOY_SINCE=""
# Dossier de travail qui contient l'ancien arbre après une bascule atomique
# (marqueur __JEEDOM2HA_PREVIOUS_WORK__). Jamais supprimé avant le contrôle
# Jeedom d'après bascule ; ensuite conservé en .jeedom2ha.prev-<ts>.
PREVIOUS_WORK=""
# Le démon tournait-il avant la bascule ? (arrêté pour la bascule, relancé ensuite)
DAEMON_WAS_RUNNING=0
# Trap EXIT de secours armé dès l'arrêt du démon : à toute sortie avant sa
# relance normale (étape 3), il le relance si l'arbre en place est
# démarrable — sans jamais réactiver le plugin — et garde le code de retour.
DAEMON_RESCUE_ARMED=0
jeedom2ha_daemon_rescue_on_exit() {
  local _rc=$?
  trap - EXIT
  if [[ "${DAEMON_RESCUE_ARMED}" == "1" ]]; then
    DAEMON_RESCUE_ARMED=0
    echo "" >&2
    echo "--- Sortie anticipée (code ${_rc}) alors que le démon a été arrêté pour la bascule : tentative de relance..." >&2
    local _out
    _out=$(
      { printf 'V_JEEDOM_ROOT=%q\nset -uo pipefail\n' "${JEEDOM_ROOT}"
        cat "${PROMOTE_LIB}"
        printf 'jeedom2ha_restart_daemon_if_startable "${V_JEEDOM_ROOT}"\n'
      } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s 2>&1
    ) || true
    printf '%s\n' "${_out}" | grep -v '^__JEEDOM2HA_' >&2 || true
    case "$(sed -n 's/^__JEEDOM2HA_DAEMON_RESTART__=//p' <<< "${_out}" | tail -n 1)" in
      OK)   echo "  Démon relancé sur la version en place. Le déploiement reste en échec (code ${_rc})." >&2 ;;
      SKIP) echo "  Démon NON relancé : le plugin en place n'est pas démarrable vu de Jeedom (le script ne le réactive pas)." >&2 ;;
      *)    echo "  Démon NON relancé (échec de la relance) : à relancer depuis Jeedom." >&2 ;;
    esac
  fi
  exit "${_rc}"
}

# jeedom2ha_capture_deploy_since — fatal si indisponible : on est encore avant
# toute modification, rien n'a été touché.
jeedom2ha_capture_deploy_since() {
  local _raw
  _raw=$(
    { printf 'V_JEEDOM_ROOT=%q\nset -euo pipefail\n' "${JEEDOM_ROOT}"
      cat "${PROMOTE_LIB}"
      printf 'jeedom2ha_box_now "${V_JEEDOM_ROOT}"\n'
    } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s 2>/dev/null
  ) || true
  DEPLOY_SINCE=$(grep -Eo '[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}' <<< "${_raw}" | tail -n 1 || true)
  [[ -n "${DEPLOY_SINCE}" ]] \
    || _fail "Horodatage Jeedom de la box indisponible (php sous www-data) : arrêt AVANT toute modification du plugin."
  echo "  Début de fenêtre de contrôle du journal plugin : ${DEPLOY_SINCE} (heure Jeedom)."
}

# jeedom2ha_remote_verify_plugin <étape>
# Contrôle « Jeedom voit-il le plugin ? » (scripts/deploy-promote-lib.sh,
# jeedom2ha_verify_plugin_loaded) : sous www-data, SANS require_once de la
# classe — byId()->isActive(), class_exists() par l'autoload du cœur, et
# journal `plugin` sans « Plugin introuvable : jeedom2ha » ni « Fichier
# introuvable » jeedom2ha depuis DEPLOY_SINCE. Échec ⇒ rc ≠ 0. Ne réactive
# jamais le plugin.
jeedom2ha_remote_verify_plugin() {
  local _step="$1" _out _rc=0
  echo "--- Contrôle Jeedom du plugin (${_step})..."
  _out=$(
    { printf 'V_JEEDOM_ROOT=%q\nV_SINCE=%q\nset -euo pipefail\n' "${JEEDOM_ROOT}" "${DEPLOY_SINCE}"
      cat "${PROMOTE_LIB}"
      printf 'jeedom2ha_verify_plugin_loaded "${V_JEEDOM_ROOT}" "${V_SINCE}"\n'
    } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s 2>&1
  ) || _rc=$?
  printf '%s\n' "${_out}"
  if [[ "${_rc}" -ne 0 ]] || ! grep -qx '__JEEDOM2HA_PLUGIN_CHECK__=OK' <<< "${_out}"; then
    _fail "Contrôle Jeedom du plugin en échec (${_step}, code ${_rc}) : le déploiement N'EST PAS validé.
       Le script ne réactive pas le plugin. Vérifiez son état dans Jeedom (Plugins > Gestion des plugins)
       et le journal « plugin » ; rollback possible : ./scripts/deploy-to-box.sh --sha \"\$(git rev-parse HEAD)\" --rollback <archive>${PREVIOUS_WORK:+
       Ancienne version du plugin conservée (non supprimée) : ${PREVIOUS_WORK}/jeedom2ha}"
  fi
  echo ""
}

# jeedom2ha_remote_retain_previous — à n'appeler qu'APRÈS un contrôle Jeedom
# réussi : l'ancien arbre devient .jeedom2ha.prev-<ts> (une génération).
jeedom2ha_remote_retain_previous() {
  [[ -n "${PREVIOUS_WORK}" ]] || return 0
  { printf 'V_WORK=%q\nV_PARENT=%q\nset -euo pipefail\n' "${PREVIOUS_WORK}" "$(dirname "${JEEDOM_BOX_PATH}")"
    cat "${PROMOTE_LIB}"
    printf 'jeedom2ha_retain_previous "${V_WORK}" "${V_PARENT}"\n'
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s \
    || echo "WARNING: ancienne version laissée dans ${PREVIOUS_WORK} (renommage en .jeedom2ha.prev-* échoué)." >&2
  PREVIOUS_WORK=""
}

# =============================================================================
echo "======================================================================="
echo "  DEV/TEST DEPLOY — jeedom2ha"
echo "  [NOT the canonical release path — for local test box only]"
echo "======================================================================="
echo "  User    : ${SSH_TARGET}"
echo "  Staging : ${JEEDOM_STAGING_DIR}/"
echo "  Target  : ${JEEDOM_BOX_PATH}/ (via sudo)"
[[ "${DRY_RUN}" == "true" ]] && echo "  Mode    : DRY-RUN"
echo ""

if [[ -n "${ROLLBACK_ARCHIVE}" ]]; then
  jeedom2ha_capture_deploy_since
  if jeedom2ha_rollback_archive "${ROLLBACK_ARCHIVE}"; then
    :
  else
    _rollback_exit=$?
    exit "${_rollback_exit}"
  fi
  jeedom2ha_refresh_secret || _fail "Rollback effectué mais localSecret indisponible après redémarrage."
  if ! _rollback_status=$(jeedom2ha_status 2>&1); then
    _fail "Daemon injoignable après rollback: ${_rollback_status:-aucune sortie}"
  fi
  [[ "$(echo "${_rollback_status}" | jq -r '.status // empty')" == "ok" ]] \
    || _fail "Healthcheck échoué après rollback: ${_rollback_status}"
  jeedom2ha_remote_verify_plugin "après rollback"
  jeedom2ha_remote_retain_previous
  echo "======================================================================="
  echo "  Rollback complete."
  echo "======================================================================="
  exit 0
fi

# =============================================================================
# STEP 1 — déploiement (user SSH non-root + sudo)
#
# Étape 1a      : rsync local → staging (accessible en écriture par JEEDOM_BOX_USER)
# Étape 1a-bis  : backup archive (700/600) du plugin existant, avant écrasement
# Étape 1b      : promotion atomique staging → plugin dir (arbre préparé www-data, bascule renameat2)
# Étape 1c      : écriture atomique du fichier VERSION (version + sha + date)
# Étape 1d      : contrôle Jeedom du plugin (www-data, autoload, journal plugin)
#
# Pattern terrain doc "Sur la box Jeedom de test" adapté pour user non-root.
# Toutes les opérations sur /var/www/html passent par sudo.
# =============================================================================

RSYNC_OPTS=(-avz --delete --delete-excluded --filter="merge ${FILTER_FILE}" -e "ssh -p ${JEEDOM_BOX_PORT}")

if [[ "${DRY_RUN}" == "true" ]]; then
  echo "[DRY-RUN] Rsync simulation → staging (${SSH_TARGET}:${JEEDOM_STAGING_DIR}/):"
  rsync --dry-run "${RSYNC_OPTS[@]}" "${REPO_ROOT}/" "${SSH_TARGET}:${JEEDOM_STAGING_DIR}/"
  echo ""
  echo "[DRY-RUN] Simulation complete — no files transferred, no sudo operations."
  exit 0
fi

# =============================================================================
# MODE stop-daemon-cleanup — arrêt daemon + cleanup discovery uniquement.
# Permet de vérifier dans HA que les entités disparaissent sans republication.
# Pas de déploiement, pas de restart, pas de sync.
# =============================================================================

if [[ "${STOP_DAEMON_CLEANUP}" == "true" ]]; then
  echo "--- [stop] Mode stop-daemon-cleanup : arrêt daemon + cleanup discovery..."
  echo "    (Pas de déploiement, pas de restart, pas de sync)"
  echo ""

  # Credentials MQTT — même extraction que step 2
  _mqtt_json=$(ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
sudo env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
\$mode = config::byKey("mode", "mqtt2", "local");
\$host = (\$mode === "remote") ? config::byKey("remote::ip", "mqtt2", "") : "127.0.0.1";
\$port = (\$mode === "remote") ? intval(config::byKey("remote::port", "mqtt2", 1883)) : 1883;
\$raw  = config::byKey("mqtt::password", "mqtt2", "");
\$line = explode("\n", \$raw)[0];
\$user = ""; \$pass = "";
if (strpos(\$line, ":") !== false) { list(\$user, \$pass) = explode(":", \$line, 2); }
echo json_encode(["host"=>\$host, "port"=>\$port, "user"=>\$user, "pass"=>\$pass]);
'
REMOTE
  )
  _mqtt_host=$(echo "${_mqtt_json}" | jq -r '.host // empty')
  _mqtt_port=$(echo "${_mqtt_json}" | jq -r '.port // "1883"')
  _mqtt_user=$(echo "${_mqtt_json}" | jq -r '.user // empty')
  _mqtt_pass=$(echo "${_mqtt_json}" | jq -r '.pass // empty')

  # Lire le vrai daemonApiPort depuis la config Jeedom (ne pas supposer 55080)
  _real_port=$(ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
sudo env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
echo config::byKey("daemonApiPort", "jeedom2ha", "55080");
'
REMOTE
  )
  _real_port=$(echo "${_real_port}" | tr -d '[:space:]')
  [[ "${_real_port}" =~ ^[0-9]+$ ]] && DAEMON_PORT="${_real_port}"
  echo "  daemonApiPort: ${DAEMON_PORT}"

  # Arrêt daemon
  echo "--- [stop-1/2] Arrêt daemon (jeedom2ha::deamon_stop)..."
  jeedom2ha_stop_daemon
  echo ""

  # Vérification arrêt : poll curl jusqu'à connection refused ou timeout
  echo "  Vérification arrêt daemon (max 30s)..."
  _wait=0; _max=30
  until ! ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" \
      "curl -sS --max-time 2 http://127.0.0.1:${DAEMON_PORT}/system/status" \
    >/dev/null 2>&1; do
    sleep 1; _wait=$((_wait + 1))
    [[ "${_wait}" -ge "${_max}" ]] && {
      echo "WARNING: daemon encore actif après ${_max}s — cleanup lancé quand même." >&2
      break
    }
  done
  [[ "${_wait}" -lt "${_max}" ]] && echo "  Daemon arrêté (${_wait}s)."
  echo ""

  # Cleanup MQTT retained
  if [[ -z "${_mqtt_host}" ]]; then
    echo "WARNING: mqtt2 host introuvable — cleanup ignoré."
    echo "         Vérifiez que MQTT Manager (mqtt2) est installé et configuré."
  else
    echo "--- [stop-2/2] Cleanup retained jeedom2ha discovery topics..."
    echo "    Scope: homeassistant/{light,cover,switch}/jeedom2ha_*/config"
    echo "    Broker: ${_mqtt_host}:${_mqtt_port}"
    { printf 'MQTT_HOST=%q\nMQTT_PORT=%q\nset -euo pipefail\n' "${_mqtt_host}" "${_mqtt_port}"
      jeedom2ha_mqtt_auth_snippet
      cat <<'REMOTE'
command -v mosquitto_sub &>/dev/null && command -v mosquitto_pub &>/dev/null || {
  echo "  ERROR: mosquitto_sub/pub introuvables. apt-get install mosquitto-clients" >&2; exit 1
}
_auth=(-h "${MQTT_HOST}" -p "${MQTT_PORT}")
echo "  Énumération des topics retained (fenêtre 2s)..."
TOPICS=$(jeedom2ha_mqtt_run mosquitto_sub "${_auth[@]}" -W 2 \
  -t 'homeassistant/+/+/config' \
  -F '%t' 2>/dev/null || true)
TOPICS=$(echo "${TOPICS}" | grep '/jeedom2ha_' || true)
[[ -z "${TOPICS}" ]] && { echo "  Aucun topic trouvé — rien à nettoyer."; exit 0; }
_n=0
while IFS= read -r _t; do
  [[ -z "${_t}" ]] && continue
  jeedom2ha_mqtt_run mosquitto_pub "${_auth[@]}" -t "${_t}" -r -n
  echo "  Cleared: ${_t}"; _n=$((_n + 1))
done <<< "${TOPICS}"
echo "  ${_n} topic(s) nettoyé(s)."
REMOTE
    } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s
  fi
  echo ""
  echo "======================================================================="
  echo "  Stop+cleanup terminé. Les entités jeedom2ha devraient disparaître de HA."
  echo '  Pour republier : ./scripts/deploy-to-box.sh --sha "$(git rev-parse HEAD)" --cleanup-discovery --restart-daemon'
  echo "======================================================================="
  exit 0
fi

jeedom2ha_capture_deploy_since

echo "--- Inventaire MQTT avant déploiement..."
jeedom2ha_refresh_mqtt_credentials
_inv_before_output=$(jeedom2ha_inventory_discovery "before")
echo "${_inv_before_output}"
INVENTORY_BEFORE_FILE=$(sed -n 's/^__JEEDOM2HA_INVENTORY_FILE__=//p' <<< "${_inv_before_output}")
echo ""

echo "--- [1/5] Deploy (staging + sudo promotion)..."

# 1a — rsync vers staging (pas de sudo requis)
echo "  1a. rsync → ${JEEDOM_STAGING_DIR}/"
ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" "mkdir -p '${JEEDOM_STAGING_DIR}'"
rsync "${RSYNC_OPTS[@]}" "${REPO_ROOT}/" "${SSH_TARGET}:${JEEDOM_STAGING_DIR}/"

# 1a-bis — sauvegarde du plugin existant avant écrasement (point 4b).
# Ne touche à aucune archive déjà existante — crée uniquement le dossier
# d'archives (700) et, si un plugin est déjà déployé, une nouvelle archive
# horodatée (600) avant que le rsync --delete de l'étape 1b ne l'écrase.
echo "  1a-bis. Backup ${JEEDOM_BOX_PATH}/ → ${JEEDOM_BACKUP_DIR}/ (si plugin déjà déployé)"
_backup_output=$(ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
set -e
sudo mkdir -p "${JEEDOM_BACKUP_DIR}"
sudo chmod 700 "${JEEDOM_BACKUP_DIR}"
sudo chown "${JEEDOM_BOX_USER}:${JEEDOM_BOX_USER}" "${JEEDOM_BACKUP_DIR}"
if [[ -d "${JEEDOM_BOX_PATH}" ]]; then
  # mktemp réserve le nom de fichier de façon atomique avant que tar n'y
  # écrive : deux déploiements dans la même seconde ne peuvent donc jamais
  # calculer/écraser le même chemin d'archive (contrairement à un nom
  # construit uniquement à partir de la date).
  _archive=\$(sudo mktemp "${JEEDOM_BACKUP_DIR}/jeedom2ha-\$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX.tar.gz")
  sudo tar -czf "\${_archive}" -C "$(dirname "${JEEDOM_BOX_PATH}")" "$(basename "${JEEDOM_BOX_PATH}")"
  sudo chmod 600 "\${_archive}"
  sudo chown "${JEEDOM_BOX_USER}:${JEEDOM_BOX_USER}" "\${_archive}"
  echo "__JEEDOM2HA_BACKUP_ARCHIVE__=\${_archive}"
  echo "  Backup créé: \${_archive} (600, ${JEEDOM_BOX_USER}) — dossier ${JEEDOM_BACKUP_DIR} (700, ${JEEDOM_BOX_USER})."
else
  echo "ERROR: plugin absent à ${JEEDOM_BOX_PATH}; aucun rollback sûr ne peut être garanti." >&2
  exit 1
fi
REMOTE
)
echo "${_backup_output}"
BACKUP_ARCHIVE=$(sed -n 's/^__JEEDOM2HA_BACKUP_ARCHIVE__=//p' <<< "${_backup_output}")
[[ -n "${BACKUP_ARCHIVE}" ]] || _fail "Backup absent : le déploiement est annulé pour préserver un rollback sûr."
echo ""

# 1b — promotion staging → plugin dir (scripts/deploy-promote-lib.sh).
# Incident du 15/11/2026 : l'ancien `sudo rsync -a --delete staging/ plugin/`
# suivi APRÈS COUP de chown/chmod recopiait propriétaire (compte SSH) et modes
# du staging sur les dossiers du plugin au fil du transfert ; www-data perdait
# l'accès à core/class/ puis plugin_info/, Jeedom journalisait « Fichier
# introuvable » / « Plugin introuvable : jeedom2ha » et désactivait le plugin
# (plugin::byId → forceDisablePlugin).
# Désormais : arbre complet préparé à côté (code du staging + data/ et
# resources/python_venv/ repris par liens physiques), www-data/755/644 posés
# et relus en tant que www-data, puis bascule atomique (renameat2
# RENAME_EXCHANGE) ; repli rsync --delay-updates depuis l'arbre déjà
# normalisé si l'échange est impossible sur la box.
# resources/python_venv/ est créé par le cœur Jeedom (dépendances pip3 de packages.json) et sert à lancer le démon :
# jamais supprimé, jamais chmod 644 (VM de démo 20/10 : démon « python_venv/bin/python3: not found »).
# Le démon est arrêté le temps de la bascule : data/ (choix de l'utilisateur)
# est déplacé de l'ancien arbre au nouveau et ses écritures ne doivent pas
# croiser ce déplacement. Il est relancé à l'étape 3 s'il tournait, même sans
# --restart-daemon.
echo "  1b-0. arrêt du démon pour la bascule"
_stop_out=$(
  { printf 'V_JEEDOM_ROOT=%q\nV_PLUGIN_PATH=%q\nset -euo pipefail\n' "${JEEDOM_ROOT}" "${JEEDOM_BOX_PATH}"
    cat "${PROMOTE_LIB}"
    # Reste d'une bascule interrompue (data/ hors du plugin) : arrêt avant tout.
    printf 'jeedom2ha_check_leftovers "${V_PLUGIN_PATH}"\n'
    printf 'jeedom2ha_stop_daemon_for_switch "${V_JEEDOM_ROOT}"\n'
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s 2>&1
) || { printf '%s\n' "${_stop_out}"; _fail "Pré-contrôle ou arrêt du démon en échec : bascule annulée, plugin non modifié."; }
printf '%s\n' "${_stop_out}" | grep -v '^__JEEDOM2HA_' || true
if [[ "$(sed -n 's/^__JEEDOM2HA_DAEMON_WAS_RUNNING__=//p' <<< "${_stop_out}" | tail -n 1)" == "1" ]]; then
  DAEMON_WAS_RUNNING=1
  DAEMON_RESCUE_ARMED=1
  trap jeedom2ha_daemon_rescue_on_exit EXIT
fi

echo "  1b. promotion atomique → ${JEEDOM_BOX_PATH}/"
_promote_rc=0
_promote_out=$(
  { printf 'V_STAGING=%q\nV_PLUGIN_PATH=%q\nset -euo pipefail\n' "${JEEDOM_STAGING_DIR}" "${JEEDOM_BOX_PATH}"
    cat "${PROMOTE_LIB}"
    printf 'jeedom2ha_promote_plugin_dir "${V_STAGING}" "${V_PLUGIN_PATH}" www-data:www-data\n'
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s 2>&1
) || _promote_rc=$?
printf '%s\n' "${_promote_out}"
PREVIOUS_WORK=$(sed -n 's/^__JEEDOM2HA_PREVIOUS_WORK__=//p' <<< "${_promote_out}" | tail -n 1)
if [[ "${_promote_rc}" -ne 0 ]]; then
  # Démon relancé par le trap EXIT de secours s'il tournait.
  _fail "Promotion échouée (code ${_promote_rc}) : voir ci-dessus."
fi
echo ""

# 1c — écrire un fichier VERSION à la racine du plugin (hors data/), APRÈS le
# rsync --delete ci-dessus pour ne pas en être la victime. Écriture atomique
# + relecture immédiate via scripts/deploy-version-file.sh (point 1c) —
# la même fonction est testée sans ssh dans tests/unit/test_deploy_version_file.py.
echo "  1c. VERSION → ${JEEDOM_BOX_PATH}/VERSION"
_plugin_version=$(jq -r '.pluginVersion' "${REPO_ROOT}/plugin_info/info.json")
_deploy_ts=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
_deploy_git_status="clean"
_version_content=$(jeedom2ha_render_version_content \
  "${_plugin_version}" "${_deploy_sha}" "${_deploy_ts}" "${_deploy_git_status}")

_remote_version_readback=$(
  { cat "${VERSION_FILE_LIB}"
    printf 'jeedom2ha_write_version_file_atomic %q %q %q\n' "${JEEDOM_BOX_PATH}" "${_version_content}" "www-data:www-data"
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" "sudo bash -s"
)

if [[ "${_remote_version_readback}" == "${_version_content}" ]]; then
  echo "  VERSION vérifié après écriture (relecture identique au contenu attendu) :"
  echo "${_version_content}" | sed 's/^/    /'
else
  _fail "VERSION mismatch après écriture sur la box ${JEEDOM_BOX_PATH}/VERSION.
Attendu:
${_version_content}
Obtenu:
${_remote_version_readback}"
fi
echo ""

# 1d — Jeedom voit-il encore le plugin ? (sous www-data, autoload du cœur,
# journal plugin). Échec ⇒ arrêt, rc ≠ 0, aucune réactivation automatique.
jeedom2ha_remote_verify_plugin "après promotion"
# Contrôle passé : l'ancienne version est conservée (une génération).
jeedom2ha_remote_retain_previous

# =============================================================================
# STEP 2 — Cleanup HA discovery (avant restart/sync)
# Topics : homeassistant/{light,cover,switch}/jeedom2ha_*/config
#   - light et cover : terrain-validés (Story 3.1 / 3.2-bis)
#   - switch : inclus par couverture code (non encore terrain-validé)
# Credentials MQTT : lus depuis la config mqtt2 — source terrain prouvée
#   (section 0 du terrain doc, même extraction que getMqttManagerConfig())
# =============================================================================

if [[ "${CLEANUP_DISCOVERY}" == "true" ]]; then
  echo "--- [2/5] Cleanup retained jeedom2ha discovery topics..."
  echo "    Scope: homeassistant/{light,cover}/jeedom2ha_*/config (terrain-validés)"
  echo "           homeassistant/switch/jeedom2ha_*/config (code-only, non terrain-validé)"
  echo ""

  # Credentials MQTT depuis mqtt2 — même extraction que la section 0 du terrain doc
  _mqtt_json=$(ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
sudo env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
\$mode = config::byKey("mode", "mqtt2", "local");
\$host = (\$mode === "remote") ? config::byKey("remote::ip", "mqtt2", "") : "127.0.0.1";
\$port = (\$mode === "remote") ? intval(config::byKey("remote::port", "mqtt2", 1883)) : 1883;
\$raw  = config::byKey("mqtt::password", "mqtt2", "");
\$line = explode("\n", \$raw)[0];
\$user = ""; \$pass = "";
if (strpos(\$line, ":") !== false) { list(\$user, \$pass) = explode(":", \$line, 2); }
echo json_encode(["host"=>\$host, "port"=>\$port, "user"=>\$user, "pass"=>\$pass]);
'
REMOTE
  )

  _mqtt_host=$(echo "${_mqtt_json}" | jq -r '.host // empty')
  _mqtt_port=$(echo "${_mqtt_json}" | jq -r '.port // "1883"')
  _mqtt_user=$(echo "${_mqtt_json}" | jq -r '.user // empty')
  _mqtt_pass=$(echo "${_mqtt_json}" | jq -r '.pass // empty')

  if [[ -z "${_mqtt_host}" ]]; then
    echo "WARNING: mqtt2 host introuvable — cleanup ignoré."
    echo "         Vérifiez que MQTT Manager (mqtt2) est installé et configuré."
  else
    echo "  Broker: ${_mqtt_host}:${_mqtt_port}"
    # Credentials MQTT jamais en argv : transmis via stdin (jeedom2ha_mqtt_auth_snippet),
    # reconstruits et écrits dans le fichier de config par défaut mosquitto_sub/pub
    # (XDG_CONFIG_HOME) chmod 600 côté distant (CC-20).
    { printf 'MQTT_HOST=%q\nMQTT_PORT=%q\nset -euo pipefail\n' "${_mqtt_host}" "${_mqtt_port}"
      jeedom2ha_mqtt_auth_snippet
      cat <<'REMOTE'
command -v mosquitto_sub &>/dev/null && command -v mosquitto_pub &>/dev/null || {
  echo "  ERROR: mosquitto_sub/pub introuvables. apt-get install mosquitto-clients" >&2; exit 1
}

_auth=(-h "${MQTT_HOST}" -p "${MQTT_PORT}")

echo "  Énumération des topics retained (fenêtre 2s)..."
TOPICS=$(jeedom2ha_mqtt_run mosquitto_sub "${_auth[@]}" -W 2 \
  -t 'homeassistant/+/+/config' \
  -F '%t' 2>/dev/null || true)
TOPICS=$(echo "${TOPICS}" | grep '/jeedom2ha_' || true)

[[ -z "${TOPICS}" ]] && { echo "  Aucun topic trouvé — rien à nettoyer."; exit 0; }

_n=0
while IFS= read -r _t; do
  [[ -z "${_t}" ]] && continue
  jeedom2ha_mqtt_run mosquitto_pub "${_auth[@]}" -t "${_t}" -r -n
  echo "  Cleared: ${_t}"; _n=$((_n + 1))
done <<< "${TOPICS}"
echo "  ${_n} topic(s) nettoyé(s)."
REMOTE
    } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s
  fi
  echo ""
fi

# =============================================================================
# STEP 3 — Restart daemon (optionnel)
# Utilise jeedom2ha::deamon_start() — jeedom::startDaemon() absent sur certaines boxes.
# Boucle readiness : condition identique au protocole terrain 3.2b-A.
# Le curl s'exécute sur la box (daemon 127.0.0.1 seulement) et le JSON
# est rapatrié localement pour être évalué par jq local — pas de jq distant requis.
# =============================================================================

if [[ "${RESTART_DAEMON}" != "true" && "${DAEMON_WAS_RUNNING}" == "1" ]]; then
  echo "  Le démon tournait avant la bascule : relance (étape 3) même sans --restart-daemon."
  RESTART_DAEMON=true
fi

if [[ "${RESTART_DAEMON}" == "true" ]]; then
  echo "--- [3/5] Restart daemon (jeedom2ha::deamon_start + boucle readiness MQTT)..."

  # 3a. Stop défensif AVANT start. deamon_start() échoue sur « address already in use »
  # si un daemon orphelin subsiste — PID file vidé (Jeedom le croit arrêté) mais process
  # toujours vivant tenant les ports API/socket. Cas observé 2026-06-19 : 1er restart
  # KO, entités discovery wipées et non republiées. On stoppe d'abord proprement via le
  # contrat plugin (PID file), puis on force-libère tout main.py résiduel (port-agnostic,
  # ne suppose pas la relation apiport/socketport). || true partout : best-effort, ne doit
  # jamais faire échouer le deploy si rien à tuer.
  ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
sudo -u www-data env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
require_once getenv("JEEDOM_ROOT") . "/plugins/jeedom2ha/core/class/jeedom2ha.class.php";
jeedom2ha::deamon_stop();
' || true
_orphans=\$(pgrep -f 'plugins/jeedom2ha/.*resources/daemon/main.py' 2>/dev/null || true)
if [[ -n "\${_orphans}" ]]; then
  echo "  Daemon orphelin résiduel (PID \${_orphans}) → SIGTERM"
  sudo kill \${_orphans} 2>/dev/null || true
  sleep 2
  _orphans=\$(pgrep -f 'plugins/jeedom2ha/.*resources/daemon/main.py' 2>/dev/null || true)
  if [[ -n "\${_orphans}" ]]; then
    echo "  Orphelin persistant → SIGKILL \${_orphans}"
    sudo kill -9 \${_orphans} 2>/dev/null || true
    sleep 1
  fi
fi
echo "  Stop défensif OK (ports daemon libérés)."
REMOTE

  # deamon_start() génère localSecret si absent — lire le secret APRÈS l'appel
  # set -e : fail-fast si deamon_start() retourne false ou si PHP fatal
  ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash <<REMOTE
set -e
sudo -u www-data env JEEDOM_ROOT="${JEEDOM_ROOT}" php -r '
require_once getenv("JEEDOM_ROOT") . "/core/php/core.inc.php";
require_once getenv("JEEDOM_ROOT") . "/plugins/jeedom2ha/core/class/jeedom2ha.class.php";
\$ok = jeedom2ha::deamon_start();
if (!\$ok) { fwrite(STDERR, "deamon_start() returned false\n"); exit(1); }
'
echo "  deamon_start() OK."
REMOTE
  # Démon relancé normalement : le trap de secours est désarmé.
  DAEMON_RESCUE_ARMED=0

  # Lire le secret généré/lu par deamon_start
  jeedom2ha_refresh_secret || _fail "localSecret toujours vide après deamon_start."

  echo "  Attente readiness daemon + MQTT (condition identique au protocole terrain 3.2b-A)..."
  _wait=0; _max=60
  _last_readiness_error=""
  while true; do
    if _readiness_raw=$(jeedom2ha_curl_with_secret "${DAEMON_API}/system/status" 3 GET 2>&1) \
      && printf '%s' "${_readiness_raw}" | jq -e \
        '.status == "ok" and .payload.mqtt.connected == true and .payload.mqtt.state == "connected"' \
        >/dev/null 2>&1; then
      break
    fi
    _last_readiness_error="${_readiness_raw:-aucune sortie du contrôle daemon}"
    sleep 1; _wait=$((_wait + 1))
    if [[ "${_wait}" -ge "${_max}" ]]; then
      printf '  Dernière erreur readiness: %s\n' "${_last_readiness_error}" >&2
      _fail "Timeout readiness (${_max}s). Consultez les logs Jeedom."
    fi
  done
  echo "  Daemon prêt, MQTT connecté (${_wait}s)."
  echo ""

fi

# =============================================================================
# STEP 4 — Healthcheck + Sync
# Utilise les primitives jeedom2ha_* calées sur le terrain doc.
# =============================================================================

if [[ "${SKIP_POST_DEPLOY}" == "true" ]]; then
  echo "--- [4/5] Post-deploy ignoré (--skip-post-deploy)."
else
  # Refresh secret sauf si déjà fait par l'étape restart
  if [[ -z "${LOCAL_SECRET}" ]]; then
    jeedom2ha_refresh_secret || {
      echo "WARNING: daemon inaccessible — post-deploy ignoré." >&2
      echo "         Démarrez le daemon depuis l'UI Jeedom ou utilisez --restart-daemon." >&2
      exit 0
    }
  fi
  echo "  daemonApiPort: ${DAEMON_PORT} | localSecret: ${#LOCAL_SECRET} chars"
  echo ""

  echo "--- [4a/5] Healthcheck (jeedom2ha_status)..."
  if ! _status_raw=$(jeedom2ha_status 2>&1); then
    _fail "Daemon injoignable sur ${DAEMON_API}: ${_status_raw:-aucune sortie}"
  fi
  _status_ok=$(echo "${_status_raw}" | jq -r '.status // empty' 2>/dev/null || echo "")
  [[ "${_status_ok}" != "ok" ]] && _fail "status != ok : ${_status_raw}"
  _mqtt_state=$(echo "${_status_raw}" | jq -r '.payload.mqtt.state // "unknown"')
  echo "  OK — mqtt.state=${_mqtt_state}"
  echo ""

  echo "--- [4b/5] Build sync body (jeedom2ha_build_sync_body)..."
  jeedom2ha_build_sync_body
  echo ""

  echo "--- [4c/5] Sync (jeedom2ha_sync)..."
  if ! _sync_raw=$(jeedom2ha_sync 2>&1); then
    _fail "Appel /action/sync échoué: ${_sync_raw:-aucune sortie}"
  fi
  _sync_ok=$(echo "${_sync_raw}" | jq -r '.status // empty' 2>/dev/null || echo "")
  if [[ "${_sync_ok}" != "ok" ]]; then
    echo "WARNING: sync status != ok : ${_sync_raw}" >&2
  else
    _summary=$(echo "${_sync_raw}" | jq -r '
      .payload |
      "total_eq=\(.total_eq_logics) eligible=\(.eligible_count) published=\(
        ([ (.mapping_summary // {}) | to_entries[] | select(.key | endswith("_published")) | .value | tonumber? ] | add // 0)
      )"' 2>/dev/null || echo "ok")
    echo "  OK — ${_summary}"
    # Sync republie les entités retained : l'inventaire « après » ne doit
    # être pris qu'une fois cet appel confirmé, sinon le diff est trompeur.
    if [[ "${RESTART_DAEMON}" == "true" ]]; then
      echo ""
      echo "--- Inventaire MQTT après sync confirmé..."
      _inv_after_output=$(jeedom2ha_inventory_discovery "after")
      echo "${_inv_after_output}"
      INVENTORY_AFTER_FILE=$(sed -n 's/^__JEEDOM2HA_INVENTORY_FILE__=//p' <<< "${_inv_after_output}")
      echo ""
      echo "--- Diff inventaire MQTT (avant/après)..."
      jeedom2ha_diff_topic_lists \
        "$(jeedom2ha_fetch_inventory_content "${INVENTORY_BEFORE_FILE}")" \
        "$(jeedom2ha_fetch_inventory_content "${INVENTORY_AFTER_FILE}")"
      echo ""
    fi
  fi
  echo ""
fi

# =============================================================================
# STEP 5 — Vérification discovery post-sync (si cleanup actif)
# =============================================================================

if [[ "${CLEANUP_DISCOVERY}" == "true" && "${SKIP_POST_DEPLOY}" == "false" \
      && -n "${_mqtt_host}" ]]; then
  echo "--- [5/5] Vérification topics discovery post-sync..."
  { printf 'MQTT_HOST=%q\nMQTT_PORT=%q\nset -euo pipefail\n' "${_mqtt_host}" "${_mqtt_port}"
    jeedom2ha_mqtt_auth_snippet
    cat <<'REMOTE'
_auth=(-h "${MQTT_HOST}" -p "${MQTT_PORT}")
command -v mosquitto_sub &>/dev/null || { echo "  mosquitto_sub absent — skip."; exit 0; }
FOUND=$(jeedom2ha_mqtt_run mosquitto_sub "${_auth[@]}" -W 2 \
  -t 'homeassistant/+/+/config' \
  -F '%t' 2>/dev/null || true)
FOUND=$(echo "${FOUND}" | grep '/jeedom2ha_' || true)
_n=$(echo "${FOUND}" | grep -c 'jeedom2ha_' 2>/dev/null || echo 0)
echo "  ${_n} topic(s) présent(s) sur le broker après sync."
echo "${FOUND}" | while IFS= read -r _t; do [[ -n "${_t}" ]] && echo "    + ${_t}"; done
REMOTE
  } | ssh "${SSH_OPTS[@]}" "${SSH_TARGET}" bash -s
  echo ""
fi

# Second passage : couvre aussi le redémarrage du démon et la synchro.
jeedom2ha_remote_verify_plugin "fin de déploiement"

if [[ "${SKIP_POST_DEPLOY}" == "true" ]]; then
  echo "WARNING: aucun tag de déploiement créé : --skip-post-deploy ne confirme pas le healthcheck." >&2
else
  jeedom2ha_create_and_push_deploy_tag "${_deploy_sha}" "${_deploy_ts}"
fi
echo ""
echo "  Commande de rollback prête :"
printf '    ./scripts/deploy-to-box.sh --sha "$(git rev-parse HEAD)" --rollback %q\n' "${BACKUP_ARCHIVE}"
echo "======================================================================="
echo "  Deploy complete."
echo "======================================================================="
