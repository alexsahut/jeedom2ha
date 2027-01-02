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

/* * ***************************Includes********************************* */
require_once __DIR__  . '/../../../../core/php/core.inc.php';
require_once __DIR__  . '/../php/jeedom2ha_state_listeners.php';
require_once __DIR__  . '/../php/jeedom2ha_homekit_exposure.php';
require_once __DIR__  . '/../php/jeedom2ha_reevaluation.php';
require_once __DIR__  . '/../php/jeedom2ha_command_bounds.php'; // correctif fix/daemon-sync-body-limit
require_once __DIR__  . '/../php/jeedom2ha_command_links.php'; // fix/switch-appariement-etat — info reliée à une action
require_once __DIR__  . '/../php/jeedom2ha_scenario_publication.php'; // front v3 (Lot 4a) — publication des scénarios
require_once __DIR__  . '/../php/jeedom2ha_system_health.php'; // story/system-health — appareil « Santé de Jeedom »
require_once __DIR__  . '/../php/jeedom2ha_alarm.php'; // FR49 (CC-64) — modes et code de désarmement de l'alarme

class jeedom2ha extends eqLogic {
  /*     * *************************Attributs****************************** */

  /*
  * Permet de définir les possibilités de personnalisation du widget (en cas d'utilisation de la fonction 'toHtml' par exemple)
  * Tableau multidimensionnel - exemple: array('custom' => true, 'custom::layout' => false)
  public static $_widgetPossibility = array();
  */

  /**
   * Raison du dernier échec d'auto-détection MQTT Manager.
   * Valeurs possibles : 'plugin_inactive', 'keys_not_found', 'unknown'
   * Mis à jour par getMqttManagerConfig() avant chaque retour null.
   */
  public static $_lastDetectionReason = 'unknown';

  /*     * ***********************Methode static*************************** */

  /**
   * Appelé automatiquement par Jeedom après la sauvegarde de la configuration plugin.
   * Chiffre le mot de passe MQTT via utils::encrypt().
   * Ne remplace le secret existant que si une nouvelle valeur non vide est fournie.
   */
  public static function postSaveConfiguration() {
    // story/system-health — la case « Santé de Jeedom » prend effet tout de suite (publication ou purge), sans
    // attendre le prochain passage du cron ; jamais bloquant pour l'enregistrement.
    try {
      self::systemHealthTick();
    } catch (\Throwable $e) {
      log::add(__CLASS__, 'debug', '[SYSTEM_HEALTH] Relevé après enregistrement non envoyé : ' . $e->getMessage());
    }
    $password = init('mqttPassword');
    if ($password === null || $password === '') {
      return;
    }
    config::save('mqttPassword', utils::encrypt($password), __CLASS__);
  }

  /**
   * FR49 (CC-64) — appelé par le cœur (config::save) avant d'enregistrer le code de désarmement :
   * le code (4 à 8 chiffres, espaces de début et de fin retirés) est stocké chiffré ; une saisie vide
   * garde le code actuel ; un autre code est refusé (exception au message clair, affichée par le cœur).
   */
  public static function preConfig_alarmDisarmCode($_value) {
    return jeedom2ha_alarm_code_to_store($_value, config::byKey(JEEDOM2HA_ALARM_CODE_KEY, __CLASS__, ''), function ($code) {
      return utils::encrypt($code);
    });
  }

  /**
   * FR49 (CC-64) — case « Retirer le code » : efface le code enregistré, puis se décoche.
   */
  public static function preConfig_alarmDisarmCodeClear($_value) {
    if (jeedom2ha_alarm_code_clear_requested($_value)) {
      config::remove(JEEDOM2HA_ALARM_CODE_KEY, __CLASS__);
      log::add(__CLASS__, 'info', '[ALARM] Code de désarmement retiré (pris en compte au prochain démarrage du démon)');
    }
    return '0';
  }

  /**
   * Auto-détection best effort de la configuration MQTT Manager (mqtt2).
   * Retourne un tableau [host, port, user, password, tls, source] ou null si indisponible.
   * Ne lève jamais d'exception — log un warning et retourne null en cas d'échec.
   * En cas d'échec, $_lastDetectionReason indique la cause ('plugin_inactive', 'keys_not_found', 'unknown').
   *
   * Clés réelles utilisées par mqtt2 (Mips2648) :
   *   mode          : 'local' | 'remote' | 'docker'
   *   remote::ip    : adresse IP/hostname du broker distant (mode remote uniquement)
   *   remote::port  : port du broker distant (mode remote uniquement)
   *   remote::protocol : 'mqtt' | 'mqtts' (TLS en mode remote)
   *   mqtt::password : credentials au format "user:password\n..." (première ligne utilisée)
   */
  public static function getMqttManagerConfig(): ?array {
    try {
      if (!class_exists('plugin')) {
        log::add(__CLASS__, 'debug', '[MQTT] Classe plugin indisponible — configuration manuelle requise');
        self::$_lastDetectionReason = 'plugin_inactive';
        return null;
      }
      $mqtt2Plugin = plugin::byId('mqtt2');
      if (!is_object($mqtt2Plugin) || !$mqtt2Plugin->isActive()) {
        log::add(__CLASS__, 'debug', '[MQTT] mqtt2 absent ou inactif — configuration manuelle requise');
        self::$_lastDetectionReason = 'plugin_inactive';
        return null;
      }

      // Détecter le mode mqtt2 : 'local', 'remote' ou 'docker'
      $mode = config::byKey('mode', 'mqtt2', 'local');

      if ($mode === 'remote') {
        $host = config::byKey('remote::ip', 'mqtt2', '');
        $port = intval(config::byKey('remote::port', 'mqtt2', 1883));
        $protocol = config::byKey('remote::protocol', 'mqtt2', 'mqtt');
        $tls = ($protocol === 'mqtts');
      } else {
        // Mode local ou docker : broker Mosquitto interne sur 127.0.0.1:1883
        $host = '127.0.0.1';
        $port = 1883;
        $tls = false;
      }

      if ($host === '' || $host === null) {
        log::add(__CLASS__, 'debug', '[MQTT] Auto-détection mqtt2 : hôte non trouvé (mode=' . $mode . ')');
        self::$_lastDetectionReason = 'keys_not_found';
        return null;
      }

      // Filtrage de sécurité : ports internes connus de MQTT Manager
      // 55035 = socket interne jeedomdaemon, 1885 = port Mosquitto interne
      $internalPorts = array(55035, 1885);
      if (in_array($port, $internalPorts)) {
        log::add(__CLASS__, 'info', '[MQTT] Auto-détection mqtt2 : port interne détecté (' . $port . '), repli sur 1883');
        $port = 1883;
      }

      // Authentification : clé 'mqtt::password' au format "user:password" (première ligne)
      $user = '';
      $pass = '';
      $authRaw = config::byKey('mqtt::password', 'mqtt2', '');
      if ($authRaw !== '' && $authRaw !== null) {
        $firstLine = explode("\n", $authRaw)[0];
        if (strpos($firstLine, ':') !== false) {
          list($user, $pass) = explode(':', $firstLine, 2);
        } else {
          $user = $firstLine;
        }
      }

      log::add(__CLASS__, 'info', '[MQTT] Auto-détection mqtt2 : host=' . $host . ' port=' . $port . ' mode=' . $mode . ' tls=' . ($tls ? 'true' : 'false'));
      return array(
        'host'     => $host,
        'port'     => $port,
        'user'     => $user,
        'password' => $pass,
        'tls'      => $tls,
        'source'   => 'mqtt2',
      );
    } catch (\Throwable $e) {
      log::add(__CLASS__, 'warning', '[MQTT] Auto-détection mqtt2 : exception → ' . $e->getMessage());
      self::$_lastDetectionReason = 'unknown';
      return null;
    }
  }

  public static function deamon_info() {
    $return = array();
    $return['log'] = __CLASS__;
    $return['launchable'] = 'ok';
    $return['state'] = 'nok';

    // Check Python3 availability
    $pythonPath = system::getCmdPython3(__CLASS__);
    if ($pythonPath === '') {
      $return['launchable'] = 'nok';
      message::add(__CLASS__, __('Python3 introuvable pour le plugin', __FILE__));
      return $return;
    }

    // Check if daemon process is running via PID
    $pid_file = jeedom::getTmpFolder(__CLASS__) . '/deamon.pid';
    if (file_exists($pid_file)) {
      $pid = intval(trim(file_get_contents($pid_file)));
      if ($pid > 0 && posix_kill($pid, 0)) {
        $return['state'] = 'ok';
      }
    }

    // Healthcheck via HTTP if process is running
    if ($return['state'] === 'ok') {
      $status = self::callDaemon('/system/status');
      if ($status === null || !isset($status['status']) || $status['status'] !== 'ok') {
        $return['state'] = 'nok';
      }
    }

    return $return;
  }

  public static function deamon_start() {
    self::deamon_stop();
    // story/system-health — le démon repart sans état : le prochain relevé « Santé de Jeedom » sera renvoyé.
    jeedom2ha_system_health_invalidate(function (string $fingerprint) {
      config::save(JEEDOM2HA_SYSTEM_HEALTH_FINGERPRINT_KEY, $fingerprint, __CLASS__);
    });
    log::add(__CLASS__, 'info', '[DAEMON] Starting daemon...');

    $daemonDir = __DIR__ . '/../../resources/daemon';
    $pythonPath = system::getCmdPython3(__CLASS__);

    // Generate local_secret if not yet stored
    $localSecret = config::byKey('localSecret', __CLASS__);
    if ($localSecret === '' || $localSecret === null) {
      $localSecret = bin2hex(random_bytes(16));
      config::save('localSecret', $localSecret, __CLASS__);
      log::add(__CLASS__, 'info', '[DAEMON] Generated new local_secret');
    }

    $apiPort = config::byKey('daemonApiPort', __CLASS__, '55080');

    $pidFile = jeedom::getTmpFolder(__CLASS__) . '/deamon.pid';
    $callbackUrl = network::getNetworkAccess('internal', 'proto:127.0.0.1:port:comp') . '/plugins/jeedom2ha/core/php/jeedom2ha.php';
    $apiKey = jeedom::getApiKey(__CLASS__);
    $jeedomCoreApiKey = config::byKey('api');
    $socketPort = config::byKey('socketport', __CLASS__, '55081');
    $logLevel = log::convertLogLevel(log::getLogLevel(__CLASS__));

    // CC-08 hygiène des clés : apikey/localsecret/jeedomcoreapikey ne sont jamais passés en
    // argv (visible via ps aux / /proc/<pid>/cmdline). Ils sont écrits dans un fichier 0600,
    // hors de l'arborescence versionnée/packagée du plugin (jeedom::getTmpFolder, même
    // convention que deamon.pid), et seul son chemin (non sensible) est passé en argv.
    // umask(0077) le temps de l'écriture évite la fenêtre où le fichier existe avec les
    // droits par défaut (potentiellement lisibles) avant le chmod ; le chmod 0600 reste en
    // ceinture pour les cas où umask n'est pas honoré (ex. filesystem particulier).
    $secretsFile = jeedom::getTmpFolder(__CLASS__) . '/daemon.secrets';
    $secretsContent = 'apikey=' . $apiKey . "\n"
      . 'localsecret=' . $localSecret . "\n"
      . 'jeedomcoreapikey=' . (string) $jeedomCoreApiKey . "\n";
    // Supprime un éventuel fichier laissé par un autre utilisateur (ex. root) : sinon
    // file_put_contents() échoue à le réécrire (droits du propriétaire existant).
    @unlink($secretsFile);
    $previousUmask = umask(0077);
    file_put_contents($secretsFile, $secretsContent);
    umask($previousUmask);
    chmod($secretsFile, 0600);

    $cmd = $pythonPath . ' ' . $daemonDir . '/main.py';
    $cmd .= ' --loglevel ' . $logLevel;
    $cmd .= ' --sockethost 127.0.0.1';
    $cmd .= ' --socketport ' . $socketPort;
    $cmd .= ' --callback ' . $callbackUrl;
    $cmd .= ' --secretsfile ' . escapeshellarg($secretsFile);
    $cmd .= ' --pid ' . $pidFile;
    $cmd .= ' --apiport ' . $apiPort;

    log::add(__CLASS__, 'info', '[DAEMON] Launching: ' . $cmd);
    $result = exec($cmd . ' >> ' . log::getPathToLog(__CLASS__ . '_daemon') . ' 2>&1 &');
    // Use wall-clock deadline: callDaemon has a 3s timeout per attempt (2 attempts for GET),
    // so each deamon_info() call can take up to ~7s. The deadline enforces a real 20s limit.
    $deadline = time() + 20;
    $deamon_info = array('state' => 'nok');
    while (time() < $deadline) {
      $deamon_info = self::deamon_info();
      if ($deamon_info['state'] === 'ok') {
        break;
      }
      if (time() + 1 < $deadline) {
        sleep(1);
      }
    }
    if ($deamon_info['state'] !== 'ok') {
      log::add(__CLASS__, 'error', '[DAEMON] Failed to start daemon within 20s — check logs');
      return false;
    }
    log::add(__CLASS__, 'info', '[DAEMON] Daemon started successfully');

    // Send MQTT config to daemon (non-blocking — connect_async on daemon side)
    $mqttHost = config::byKey('mqttHost', __CLASS__, '');
    if ($mqttHost !== '') {
      $mqttConfig = array(
        'host'       => $mqttHost,
        'port'       => intval(config::byKey('mqttPort', __CLASS__, 1883)),
        'user'       => config::byKey('mqttUser', __CLASS__, ''),
        'password'   => utils::decrypt(config::byKey('mqttPassword', __CLASS__, '')),
        'tls'        => config::byKey('mqttTls', __CLASS__, '0') === '1',
        'tls_verify' => config::byKey('mqttTlsVerify', __CLASS__, '1') === '1',
      );
      // FR49 (CC-64) — code de désarmement de l'alarme : dans ce corps HTTP local (secret local), jamais
      // en ligne de commande ni dans un journal ; absent quand aucun code n'est configuré.
      // Revue de 12.4 : code enregistré mais illisible -> indicateur seul (jamais de valeur), le démon
      // refuse alors tout désarmement venant de HA et la discovery exige toujours le code.
      $alarmFields = jeedom2ha_alarm_code_daemon_fields(config::byKey(JEEDOM2HA_ALARM_CODE_KEY, __CLASS__, ''), function ($stored) {
        return utils::decrypt($stored);
      });
      if (!empty($alarmFields['alarm_disarm_code_unreadable'])) {
        log::add(__CLASS__, 'warning', '[ALARM] Code de désarmement enregistré mais illisible (déchiffrement en échec) : tout désarmement depuis Home Assistant sera refusé. Ressaisissez le code dans la configuration du plugin.');
      }
      $mqttConfig = array_merge($mqttConfig, $alarmFields);
      log::add(__CLASS__, 'info', '[MQTT] Connexion MQTT initiée vers ' . $mqttHost . ':' . $mqttConfig['port'] . ' (user=' . ($mqttConfig['user'] !== '' ? $mqttConfig['user'] : 'anonymous') . ' tls=' . ($mqttConfig['tls'] ? 'true' : 'false') . ')');
      $result = self::callDaemon('/action/mqtt_connect', $mqttConfig, 'POST');
      if ($result === null || !isset($result['status']) || $result['status'] !== 'ok') {
        log::add(__CLASS__, 'warning', '[MQTT] Échec initiation MQTT — le démon reste actif sans broker');
      } else {
        self::bootstrapRuntimeAfterDaemonStart();
      }
    } else {
      log::add(__CLASS__, 'info', '[DAEMON] Pas de configuration MQTT, connexion différée');
    }

    return true;
  }

  public static function isDaemonMqttReady(?array $_status): bool {
    if (!is_array($_status) || ($_status['status'] ?? null) !== 'ok') {
      return false;
    }

    $payload = $_status['payload'] ?? null;
    if (!is_array($payload)) {
      return false;
    }

    $mqtt = $payload['mqtt'] ?? null;
    if (!is_array($mqtt)) {
      return false;
    }

    return ($mqtt['connected'] ?? false) === true && ($mqtt['state'] ?? null) === 'connected';
  }

  public static function bootstrapRuntimeAfterDaemonStart(
    float $_timeoutSeconds = 10.0,
    int $_pollIntervalMillis = 500,
    ?callable $_statusFetcher = null,
    ?callable $_topologyFetcher = null,
    ?callable $_syncCaller = null
  ): array {
    $statusFetcher = $_statusFetcher ?: function() {
      return self::callDaemon('/system/status');
    };
    $topologyFetcher = $_topologyFetcher ?: function() {
      return self::getFullTopology();
    };
    $syncCaller = $_syncCaller ?: function(array $topology) {
      // Story 24.14 (AC9) — origine `boot` portée par l'en-tête de mode de synchro.
      return self::callDaemon('/action/sync', $topology, 'POST', 15, null, array('X-Jeedom2ha-Sync-Mode' => 'boot'));
    };

    $timeoutSeconds = max(0.0, $_timeoutSeconds);
    $pollMicros = max(1, $_pollIntervalMillis) * 1000;
    $deadline = microtime(true) + $timeoutSeconds;

    log::add(__CLASS__, 'info', '[DAEMON] Runtime bootstrap startup: waiting for MQTT readiness');

    while (true) {
      try {
        $status = $statusFetcher();
      } catch (\Throwable $e) {
        log::add(__CLASS__, 'warning', '[DAEMON] Runtime bootstrap failed (reason=status_request_failed): ' . $e->getMessage());
        return array('status' => 'failed', 'reason' => 'status_request_failed');
      }

      if (!is_array($status)) {
        log::add(__CLASS__, 'warning', '[DAEMON] Runtime bootstrap failed (reason=status_request_failed): /system/status returned no usable payload');
        return array('status' => 'failed', 'reason' => 'status_request_failed');
      }

      if (self::isDaemonMqttReady($status)) {
        // Story 24.14 (D2 A) — empreinte lue AVANT la topologie (chemin réel seulement), mémorisée si
        // la synchro réussit : la tâche périodique ne relance alors rien tant que l'état ne change pas.
        $bootFingerprint = ($_topologyFetcher === null) ? self::safeDecisionFingerprint() : null;
        // Story 5.1 — Task 6.1: retry backoff borné 5s pour getFullTopology() (NFR2)
        // Budget total : 5s. Tentatives : 2 retries avec attente 1s puis 2s.
        $topologyBudgetSec = 5.0;
        $topologyDeadline = microtime(true) + $topologyBudgetSec;
        $topologyRetryDelays = array(1, 2); // secondes (backoff exponentiel borné)
        $topologyAttempt = 0;
        $topology = null;

        while (true) {
          try {
            $topology = $topologyFetcher();
          } catch (\Throwable $e) {
            log::add(__CLASS__, 'warning', '[BOOTSTRAP] Jeedom API indisponible — retry dans ' . ($topologyRetryDelays[$topologyAttempt] ?? 'N') . 's : ' . $e->getMessage());
            $topology = null;
          }

          if (is_array($topology)) {
            break; // Succès — topologie valide (peut être vide si aucun équipement)
          }

          $remaining = $topologyDeadline - microtime(true);
          if ($topologyAttempt >= count($topologyRetryDelays) || $remaining <= 0) {
            $elapsed = round($topologyBudgetSec - max(0.0, $remaining), 1);
            log::add(__CLASS__, 'warning', '[BOOTSTRAP] Jeedom API indisponible après ' . $elapsed . 's — bootstrap différé au prochain cycle Jeedom');
            return array('status' => 'skipped', 'reason' => 'topology_unavailable');
          }

          $delay = min($topologyRetryDelays[$topologyAttempt], $remaining);
          log::add(__CLASS__, 'warning', '[BOOTSTRAP] Jeedom API indisponible — retry dans ' . $delay . 's');
          sleep((int) ceil($delay));
          $topologyAttempt++;
        }

        // Task 6.3: topologie invalide → ne pas appeler /action/sync
        if (!is_array($topology)) {
          log::add(__CLASS__, 'warning', '[BOOTSTRAP] Jeedom API indisponible après retries — bootstrap différé au prochain cycle Jeedom');
          return array('status' => 'skipped', 'reason' => 'topology_unavailable');
        }

        if ($_topologyFetcher === null) {
          // Revue P2 (5e passe) — mémorisable seulement si l'état n'a pas bougé pendant l'extraction.
          $bootFingerprint = jeedom2ha_reevaluation_stable_fingerprint($bootFingerprint, self::safeDecisionFingerprint());
          self::invalidateDecisionFingerprintBeforeSync();
        }
        try {
          $syncResult = $syncCaller($topology);
        } catch (\Throwable $e) {
          log::add(__CLASS__, 'warning', '[SYNC] Runtime bootstrap failed (reason=sync_failed): ' . $e->getMessage());
          return array('status' => 'failed', 'reason' => 'sync_failed');
        }

        if (!is_array($syncResult) || ($syncResult['status'] ?? null) !== 'ok') {
          $message = is_array($syncResult) ? ($syncResult['message'] ?? 'unexpected sync response') : 'no response from /action/sync';
          log::add(__CLASS__, 'warning', '[SYNC] Runtime bootstrap failed (reason=sync_failed): ' . $message);
          return array('status' => 'failed', 'reason' => 'sync_failed');
        }

        log::add(__CLASS__, 'info', '[SYNC] Runtime bootstrap startup sync succeeded');
        self::rememberDecisionFingerprintAfterSync($bootFingerprint, $syncResult);
        // Story 12.1 — (ré)enregistre les listeners de streaming d'état sur le périmètre publié.
        try {
          self::syncStateListeners();
        } catch (\Throwable $e) {
          log::add(__CLASS__, 'warning', '[STATE-LISTENER] Enregistrement post-bootstrap échoué : ' . $e->getMessage());
        }
        return array('status' => 'success', 'reason' => 'sync_completed');
      }

      $remainingMicros = (int) round(($deadline - microtime(true)) * 1000000);
      if ($remainingMicros <= 0) {
        log::add(__CLASS__, 'warning', '[DAEMON] Runtime bootstrap skipped (reason=mqtt_not_ready_timeout): MQTT readiness window expired');
        return array('status' => 'skipped', 'reason' => 'mqtt_not_ready_timeout');
      }

      usleep(min($pollMicros, $remainingMicros));
    }
  }

  /**
   * Story 24.14 (D2 A) — tâche périodique du plugin (toutes les 5 minutes).
   *
   * Jeedom 4.5 appelle `cron5()` de la classe du plugin dès qu'elle existe et que le plugin est actif ; la
   * fonctionnalité apparaît dans la page du plugin (« Fonctionnalités ») et peut y être désactivée. Aucune entrée
   * dans plugin_info/info.json n'est nécessaire. Le pas est léger : deux requêtes en base (`eqLogic`, `scenario`)
   * et aucun appel au démon tant que l'empreinte ne change pas.
   */
  public static function cron5() {
    try {
      self::reevaluateDecisionsIfChanged();
    } catch (\Throwable $e) {
      log::add(__CLASS__, 'warning', '[REEVAL] Réévaluation périodique échouée : ' . $e->getMessage());
    }
    // story/system-health — relevé « Santé de Jeedom » (désactivé par défaut : rien n'est lu ni envoyé).
    try {
      self::systemHealthTick();
    } catch (\Throwable $e) {
      log::add(__CLASS__, 'warning', '[SYSTEM_HEALTH] Relevé périodique échoué : ' . $e->getMessage());
    }
  }

  /**
   * story/system-health — un pas du relevé « Santé de Jeedom » (logique dans jeedom2ha_system_health_tick(), fonction
   * pure testée sans le cœur). Case décochée et rien de publié : aucune lecture, aucun appel au démon.
   */
  public static function systemHealthTick(): array {
    return jeedom2ha_system_health_tick(array(
      'enabled' => function () {
        return jeedom2ha_system_health_enabled(config::byKey(JEEDOM2HA_SYSTEM_HEALTH_ENABLED_KEY, __CLASS__, '0'));
      },
      'published' => function () {
        return (string) config::byKey(JEEDOM2HA_SYSTEM_HEALTH_PUBLISHED_KEY, __CLASS__, '') === '1';
      },
      'set_published' => function (bool $published) {
        config::save(JEEDOM2HA_SYSTEM_HEALTH_PUBLISHED_KEY, $published ? '1' : '', __CLASS__);
      },
      'stored' => function () {
        return (string) config::byKey(JEEDOM2HA_SYSTEM_HEALTH_FINGERPRINT_KEY, __CLASS__, '');
      },
      'store' => function (string $fingerprint) {
        config::save(JEEDOM2HA_SYSTEM_HEALTH_FINGERPRINT_KEY, $fingerprint, __CLASS__);
      },
      'snapshot' => function () {
        return self::readSystemHealthSnapshot();
      },
      'send' => function (array $payload) {
        return self::callDaemon(JEEDOM2HA_SYSTEM_HEALTH_ROUTE, $payload, 'POST', JEEDOM2HA_SYSTEM_HEALTH_TIMEOUT_S, 1);
      },
      'log' => function (string $level, string $message) {
        log::add(__CLASS__, $level, $message);
      },
    ));
  }

  /**
   * story/system-health — relevé : démons des plugins actifs, mises à jour, nombre de messages (jamais leur texte),
   * version du cœur. Chaque lecture est gardée (classe et méthode présentes, exception) : Jeedom 4.4, 4.5 et 4.6.
   */
  public static function readSystemHealthSnapshot(): array {
    return jeedom2ha_system_health_snapshot(array(
      'plugins' => function () {
        return (class_exists('plugin') && method_exists('plugin', 'listPlugin')) ? plugin::listPlugin(true) : array();
      },
      'updates' => function () {
        return (class_exists('update') && method_exists('update', 'nbNeedUpdate')) ? update::nbNeedUpdate() : null;
      },
      'messages' => function () {
        return (class_exists('message') && method_exists('message', 'nbMessage')) ? message::nbMessage() : null;
      },
      'core_version' => function () {
        return (class_exists('jeedom') && method_exists('jeedom', 'version')) ? jeedom::version() : null;
      },
    ), __CLASS__);
  }

  /**
   * Story 24.14 (D2 A) — synchro de service seulement si l'état qui pilote les décisions a changé.
   * Logique dans jeedom2ha_reevaluation_tick() (fonction pure, testée sans le cœur).
   */
  public static function reevaluateDecisionsIfChanged(): array {
    return jeedom2ha_reevaluation_tick(array(
      'fingerprint' => function () {
        // Story 24.18 — composite et états de tous les scénarios, lus ensemble (une seule lecture de la base).
        return self::readDecisionFingerprintParts();
      },
      'stored' => function () {
        return (string) config::byKey(JEEDOM2HA_REEVALUATION_FINGERPRINT_KEY, __CLASS__, '');
      },
      'store' => function (string $fingerprint) {
        config::save(JEEDOM2HA_REEVALUATION_FINGERPRINT_KEY, $fingerprint, __CLASS__);
      },
      'ready' => function () {
        return self::isDaemonMqttReady(self::callDaemon('/system/status', null, 'GET', 3, 1));
      },
      'topology' => function () {
        return self::getFullTopology();
      },
      'sync' => function (array $topology) {
        return self::callDaemon('/action/sync', $topology, 'POST', JEEDOM2HA_REEVALUATION_SYNC_TIMEOUT_S, null,
          array('X-Jeedom2ha-Sync-Mode' => 'service'));
      },
      // Story 24.18 — synchro légère : seule l'activation de scénarios a changé (aucun listener réaligné).
      'light' => function (array $states) {
        return self::callDaemon('/action/scenario_activation', array('scenarios' => $states), 'POST', 15, 1);
      },
      'listeners' => function () {
        self::syncStateListeners();
      },
      'log' => function (string $level, string $message) {
        log::add(__CLASS__, $level, $message);
      },
    ));
  }

  /**
   * Story 24.14 (D2 A) — empreinte courante : deux requêtes minimales, aucun nom lu.
   * La configuration JSON d'un équipement n'est rapatriée que si elle cite la clé d'exclusion du plugin
   * (sinon NULL) : le pas reste léger même quand d'autres plugins stockent une configuration volumineuse.
   */
  public static function readDecisionFingerprint(): string {
    // Story 24.18 — composite `v2:<structurelle>:<activation>` (une seule clé mémorisée pour les deux parties).
    return self::readDecisionFingerprintParts()['fingerprint'];
  }

  /**
   * Story 24.18 — empreinte en deux parties (structurelle / activation des scénarios) et états de tous les
   * scénarios, depuis les mêmes deux requêtes que 24.14 (aucun nom lu).
   */
  public static function readDecisionFingerprintParts(): array {
    $eqRows = DB::Prepare(
      "SELECT `id`, `isEnable`, `eqType_name`, `object_id`, IF(`configuration` LIKE '%jeedom2ha_excluded%', `configuration`, NULL) AS `configuration` FROM `eqLogic`",
      array(), DB::FETCH_TYPE_ALL);
    $scenarioRows = class_exists('scenario')
      ? DB::Prepare('SELECT `id`, `isActive` FROM `scenario`', array(), DB::FETCH_TYPE_ALL)
      : array();
    return jeedom2ha_decision_fingerprint_parts(
      is_array($eqRows) ? $eqRows : array(),
      is_array($scenarioRows) ? $scenarioRows : array(),
      array(
        'excludedPlugins' => config::byKey('excludedPlugins', __CLASS__, ''),
        'excludedObjects' => config::byKey('excludedObjects', __CLASS__, ''),
        // Front v3 (Lot 4a) — choix de publication des scénarios : un changement relance la synchro de service.
        'publishedScenarios' => config::byKey('publishedScenarios', __CLASS__, ''),
        'knownScenarioIds' => config::byKey('knownScenarioIds', __CLASS__, ''),
      ),
      __CLASS__
    );
  }

  /**
   * Story 24.14 (revue P2) — après une synchro complète (démarrage, « Relire Jeedom »), mémorise l'empreinte lue
   * avant la topologie si la synchro a abouti sans bouton ni disponibilité de scénario manquant : la tâche
   * périodique ne relance alors rien tant que l'état ne change pas.
   */
  /**
   * Story 24.14 (revue P2, 3e passe) — invalide l'empreinte mémorisée avant d'envoyer une synchro (démarrage,
   * « Relire Jeedom ») : seule une synchro complète en remémorise une ; sinon le pas suivant du cron resynchronise.
   */
  public static function invalidateDecisionFingerprintBeforeSync(): void {
    jeedom2ha_reevaluation_invalidate_before_sync(function (string $fingerprint) {
      config::save(JEEDOM2HA_REEVALUATION_FINGERPRINT_KEY, $fingerprint, __CLASS__);
    });
  }

  public static function rememberDecisionFingerprintAfterSync(?string $_fingerprint, $_syncResult): bool {
    return jeedom2ha_reevaluation_remember_after_sync($_fingerprint, $_syncResult, function (string $fingerprint) {
      config::save(JEEDOM2HA_REEVALUATION_FINGERPRINT_KEY, $fingerprint, __CLASS__);
    });
  }

  /** Story 24.14 (D2 A) — empreinte courante, ou null si illisible (n'empêche jamais le démarrage ni la relecture). */
  public static function safeDecisionFingerprint(): ?string {
    try {
      return self::readDecisionFingerprint();
    } catch (\Throwable $e) {
      log::add(__CLASS__, 'debug', '[REEVAL] Empreinte illisible au démarrage : ' . $e->getMessage());
      return null;
    }
  }

  /**
   * Story 12.1 (vague 1, R1) — (ré)enregistre les listeners Jeedom de streaming d'état.
   *
   * Source autoritative : le daemon (/system/state_listeners) renvoie l'ensemble exact
   * des cmds info sensor/binary_sensor publiées en discovery. On écoute UNIQUEMENT
   * celles-ci (state ⊆ discovery, AC#5) : un listener par cmd, callback stateListener().
   * Story 12.6 (CC-45) : recalage PAR DIFFÉRENCE — les listeners encore voulus et bien formés
   * sont conservés (même identifiant), seuls les manquants sont créés et seuls les indésirables
   * (plus voulus, doublons, mal formés) supprimés. À appeler après chaque sync OK.
   *
   * @return int nombre de listeners en place pour le parc publié (conservés + créés)
   */
  public static function syncStateListeners(?callable $_targetsFetcher = null, int $_timeout = 15, ?int $_maxAttempts = null): int {
    // Story 19.5 (AC11) — ordre récupérer -> valider -> créer -> purger, délégué à une
    // fonction pure testée en CI (core/php/jeedom2ha_state_listeners.php) : sur échec ou
    // réponse invalide, les listeners existants sont CONSERVÉS ; aucune commande ne reste
    // sans écouteur si la création ou la purge échoue en cours de route. Budget par défaut inchangé
    // (15 s, tentatives par défaut de callDaemon) pour le sync et le démarrage ; « Publier »
    // passe 3 s et une seule tentative (jeedom2ha_realign_after_action).
    $fetcher = $_targetsFetcher ?: function () use ($_timeout, $_maxAttempts) {
      return self::callDaemon('/system/state_listeners', null, 'GET', $_timeout, $_maxAttempts);
    };

    // Story 12.6 (revue 7) — un seul réalignement à la fois (cron5 et un clic, par exemple) : verrou `flock` sur un
    // fichier du dossier temporaire du plugin. Il est rendu à la fermeture de la poignée : fin de cette fonction (y compris
    // sur exception, la variable locale étant libérée) ou mort du processus : jamais de blocage permanent. Attente bornée
    // au budget de l'appelant ; à l'échéance, rien n'est touché et le réalignement suivant recale.
    $lockHandle = null;
    if (!jeedom2ha_state_listener_acquire_lock(
      function () use (&$lockHandle) {
        if ($lockHandle === null) {
          $handle = fopen(jeedom::getTmpFolder(__CLASS__) . '/state_listeners.lock', 'c');
          if ($handle === false) {
            throw new Exception('fichier de verrou impossible à ouvrir');
          }
          $lockHandle = $handle;
        }
        return flock($lockHandle, LOCK_EX | LOCK_NB);
      },
      function (float $seconds) {
        usleep((int) round($seconds * 1000000));
      },
      function () {
        return microtime(true);
      },
      (float) $_timeout,
      function (string $message) {
        log::add(__CLASS__, 'warning', $message);
      }
    )) {
      return 0;
    }

    $stats = null;
    $count = jeedom2ha_realign_state_listeners(
      $fetcher,
      function () {
        $existing = [];
        foreach (listener::byClass(__CLASS__) as $listener) {
          if ($listener->getFunction() === 'stateListener') {
            $existing[] = $listener;
          }
        }
        // Story 12.6 (revue 5) — identifiants croissants : le plus ancien d'un groupe de doublons est celui conservé.
        usort($existing, function ($a, $b) {
          return intval($a->getId()) <=> intval($b->getId());
        });
        return $existing;
      },
      function ($listener) {
        $listener->remove();
      },
      function (int $eqId, int $cmdId) {
        $listener = new listener();
        $listener->setClass(__CLASS__);
        $listener->setFunction('stateListener');
        $listener->setOption('eq_id', $eqId);
        $listener->setOption('cmd_id', $cmdId);
        $listener->addEvent($cmdId);
        $listener->save();
      },
      function (string $message) {
        log::add(__CLASS__, 'warning', $message);
      },
      // Story 12.6 (CC-45) — description lue sans écriture : recalage par différence, les listeners encore voulus
      // gardent leur identifiant (plus de « Listener non trouvé » pendant une resynchronisation).
      function ($listener) {
        return array(
          'id' => $listener->getId(),
          'eq_id' => $listener->getOption('eq_id'),
          'cmd_id' => $listener->getOption('cmd_id'),
          'events' => $listener->getEvent(),
        );
      },
      $stats
    );
    flock($lockHandle, LOCK_UN);
    fclose($lockHandle);
    if ($count === null) {
      return 0; // rien appliqué : avertissement déjà journalisé, listeners existants conservés
    }

    $changed = ($stats['created'] ?? 0) > 0 || ($stats['removed'] ?? 0) > 0;
    log::add(__CLASS__, $changed ? 'info' : 'debug', '[STATE-LISTENER] ' . $count . ' listener(s) état en place ('
      . ($stats['kept'] ?? 0) . ' conservé(s), ' . ($stats['created'] ?? 0) . ' créé(s), '
      . ($stats['removed'] ?? 0) . ' supprimé(s))');
    return $count;
  }

  /**
   * Story 12.1 (vague 1) — callback listener : pousse la nouvelle valeur d'une cmd info
   * publiée vers le daemon (/action/state_update), qui la republie sur le state_topic
   * déclaré en discovery. Aucune reconstruction de topic ici : le daemon est autoritatif.
   *
   * $_options : fourni par le core Jeedom — event_id (= cmd_id), value, plus nos options
   * custom eq_id/cmd_id posées à l'enregistrement.
   */
  public static function stateListener($_options) {
    $cmd_id = intval($_options['cmd_id'] ?? ($_options['event_id'] ?? 0));
    if ($cmd_id <= 0) {
      return;
    }
    $eq_id = intval($_options['eq_id'] ?? 0);
    if ($eq_id <= 0) {
      $cmd = cmd::byId($cmd_id);
      if (is_object($cmd)) {
        $eq_id = intval($cmd->getEqLogic_id());
      }
    }
    if ($eq_id <= 0) {
      return;
    }
    $value = array_key_exists('value', $_options) ? $_options['value'] : null;

    self::callDaemon('/action/state_update', array(
      'eq_id'  => $eq_id,
      'cmd_id' => $cmd_id,
      'value'  => $value,
    ), 'POST');
  }

  public static function deamon_stop() {
    log::add(__CLASS__, 'info', '[DAEMON] Stopping daemon...');
    $pid_file = jeedom::getTmpFolder(__CLASS__) . '/deamon.pid';
    if (file_exists($pid_file)) {
      $pid = intval(trim(file_get_contents($pid_file)));
      if ($pid > 0) {
        posix_kill($pid, 15); // SIGTERM
        $i = 0;
        while ($i < 10) {
          if (!posix_kill($pid, 0)) {
            break;
          }
          sleep(1);
          $i++;
        }
        if ($i >= 10) {
          posix_kill($pid, 9); // SIGKILL as last resort
          log::add(__CLASS__, 'warning', '[DAEMON] Daemon did not stop gracefully, sent SIGKILL');
        }
      }
      if (file_exists($pid_file)) {
        unlink($pid_file);
      }
    }
    log::add(__CLASS__, 'info', '[DAEMON] Daemon stopped');
  }

  public static function callDaemon($_endpoint, $_payload = array(), $_method = 'GET', $_timeout = 3, $_maxAttempts = null, $_headers = array()) {
    $apiPort = config::byKey('daemonApiPort', __CLASS__, '55080');
    $localSecret = config::byKey('localSecret', __CLASS__);
    $url = 'http://127.0.0.1:' . $apiPort . $_endpoint;

    $extraHeaders = '';
    foreach ($_headers as $name => $value) {
      $extraHeaders .= $name . ': ' . $value . "\r\n";
    }
    $opts = array(
      'http' => array(
        'method' => $_method,
        'header' => "X-Local-Secret: " . $localSecret . "\r\n" .
                    "Content-Type: application/json\r\n" . $extraHeaders,
        'timeout' => $_timeout,
        'ignore_errors' => true,
      ),
    );

    if ($_method === 'POST' && !empty($_payload)) {
      $action = ltrim($_endpoint, '/');
      $action = str_replace('action/', '', $action);
      $action = str_replace('/', '.', $action);
      
      $wrappedPayload = array(
        'action' => $action,
        'payload' => $_payload,
        'request_id' => bin2hex(random_bytes(8)),
        'timestamp' => date('c'),
      );
      $opts['http']['content'] = json_encode($wrappedPayload);
    }

    $context = stream_context_create($opts);

    // Retry only for idempotent GET requests. Story 19.5 (AC11) — $_maxAttempts
    // permet d'imposer 1 seule tentative (budget serré post-Publier) sans changer
    // le comportement par défaut des autres appelants.
    $maxAttempts = $_maxAttempts !== null ? max(1, (int)$_maxAttempts) : (($_method === 'GET') ? 2 : 1);
    $lastError = null;

    for ($attempt = 1; $attempt <= $maxAttempts; $attempt++) {
      $result = @file_get_contents($url, false, $context);
      if ($result !== false) {
        $data = json_decode($result, true);
        if (is_array($data)) {
          return $data;
        }
        log::add(__CLASS__, 'warning', '[API] Invalid JSON response from daemon: ' . $result);
        return null;
      }
      $lastError = error_get_last();
      if ($attempt < $maxAttempts) {
        sleep(1); // 1s between retries per architecture spec
      }
    }

    log::add(__CLASS__, 'debug', '[API] Daemon unreachable at ' . $url . ': ' . ($lastError['message'] ?? 'unknown error'));
    return null;
  }

  /**
   * Story 1.2 — relai de lecture du contrat published_scope pour l'UI Jeedom.
   * Le contrat backend est renvoyé tel quel: aucun recalcul métier ici.
   */
  public static function getPublishedScopeForConsole(?callable $_daemonFetcher = null): array {
    $daemonFetcher = $_daemonFetcher ?: function() {
      return self::callDaemon('/system/published_scope', null, 'GET', 15);
    };

    try {
      $response = $daemonFetcher();
    } catch (\Throwable $e) {
      log::add(__CLASS__, 'warning', '[SCOPE] Lecture contrat published_scope impossible: ' . $e->getMessage());
      return array(
        'status' => 'unavailable',
        'message' => 'Contrat published_scope indisponible : lancez une synchronisation.',
      );
    }

    if (!is_array($response)) {
      return array(
        'status' => 'unavailable',
        'message' => 'Contrat published_scope indisponible : lancez une synchronisation.',
      );
    }

    if (($response['status'] ?? null) !== 'ok') {
      return array(
        'status' => 'unavailable',
        'message' => strval($response['message'] ?? 'Contrat published_scope indisponible : lancez une synchronisation.'),
      );
    }

    $payload = $response['payload'] ?? null;
    if (!is_array($payload)) {
      return array(
        'status' => 'unavailable',
        'message' => 'Contrat published_scope invalide : relancez une synchronisation.',
      );
    }

    return array(
      'status' => 'ok',
      'published_scope' => $payload,
    );
  }

  private static function _scopeRawStateToString($_value): string {
    if ($_value === null) {
      return '';
    }
    if (is_bool($_value)) {
      return $_value ? '1' : '0';
    }
    if (is_scalar($_value)) {
      return trim(strval($_value));
    }
    return '';
  }

  private static function _decodeScopeStateMap($_raw): array {
    if (!is_string($_raw) || trim($_raw) === '') {
      return array();
    }

    $decoded = json_decode($_raw, true);
    if (!is_array($decoded)) {
      return array();
    }

    $result = array();
    foreach ($decoded as $id => $state) {
      if (!is_scalar($state) && $state !== null) {
        continue;
      }
      $result[strval($id)] = self::_scopeRawStateToString($state);
    }
    return $result;
  }


  /**
   * Story 21.1 — normalise les scénarios Jeedom et dit si la lecture est complète.
   *
   * @param iterable|null $_scenarios scénarios (scenario::all()), null si la classe scenario est absente
   * @return array{scenarios: array, complete: bool} complete=false si la source est absente
   *         ou si au moins un scénario n'a pas pu être lu.
   */
  public static function buildScenariosPayload($_scenarios): array {
    $payload = array('scenarios' => array(), 'complete' => false);
    if ($_scenarios === null) {
      return $payload;
    }
    $payload['complete'] = true;
    foreach ($_scenarios as $sc) {
      try {
        // Story 24.1 AC6 — signal d'exposition HomeKit du scénario (lecture seule).
        $homekit = jeedom2ha_homekit_scenario_exposure(function () use ($sc) {
          if (!method_exists($sc, 'getConfiguration')) {
            throw new RuntimeException('configuration illisible');
          }
          return $sc->getConfiguration();
        });
        $payload['scenarios'][] = array(
          'id'        => intval($sc->getId()),
          'name'      => $sc->getName(),
          'is_active' => (bool)$sc->getIsActive(),
          'homekit_exposed'        => $homekit['exposed'],
          'homekit_exposed_source' => $homekit['source'],
        );
      } catch (Throwable $e) {
        // Scénario non lisible — ignoré, mais la liste n'est plus complète
        $payload['complete'] = false;
      }
    }
    return $payload;
  }

  /**
   * Front v3 (Lot 4a) — groupe et mode de lancement d'un scénario (scenario::getGroup/getMode/getTrigger/getSchedule).
   * Ne lève jamais : une valeur illisible vaut null.
   */
  public static function readScenarioLaunchInfo($_scenario): array {
    $info = array('group' => null, 'mode' => null, 'has_trigger' => null, 'has_schedule' => null, 'manual' => null);
    if (!is_object($_scenario)) {
      return $info;
    }
    try {
      if (method_exists($_scenario, 'getGroup')) {
        $group = $_scenario->getGroup();
        $info['group'] = is_string($group) ? $group : null;
      }
    } catch (Throwable $e) {
    }
    try {
      if (method_exists($_scenario, 'getMode')) {
        $info = array_merge($info, jeedom2ha_scenario_launch_info(
          $_scenario->getMode(),
          method_exists($_scenario, 'getTrigger') ? $_scenario->getTrigger() : null,
          method_exists($_scenario, 'getSchedule') ? $_scenario->getSchedule() : null
        ));
      }
    } catch (Throwable $e) {
    }
    return $info;
  }

  /**
   * Front v3 (Lot 4a) — ajoute groupe et mode de lancement aux lignes de buildScenariosPayload (qui reste inchangé,
   * garde 21-1 / 24-1). Lecture seule ; une valeur illisible vaut null et ne rend jamais la liste incomplète (la
   * purge des boutons n'en dépend pas). Un scénario absent de `$_scenarios` garde des valeurs nulles.
   *
   * @param iterable|null $_scenarios scénarios (scenario::all())
   */
  public static function applyScenarioLaunchInfo(array $_rows, $_scenarios): array {
    $byId = array();
    foreach (is_iterable($_scenarios) ? $_scenarios : array() as $sc) {
      try {
        $byId[intval($sc->getId())] = self::readScenarioLaunchInfo($sc);
      } catch (Throwable $e) {
      }
    }
    foreach ($_rows as $index => $row) {
      $id = is_array($row) && isset($row['id']) ? intval($row['id']) : 0;
      $launch = isset($byId[$id]) ? $byId[$id] : self::readScenarioLaunchInfo(null);
      $_rows[$index] = array_merge($row, $launch);
    }
    return $_rows;
  }

  /**
   * Front v3 (Lot 4a) — ajoute `published` / `is_new` d'après `publishedScenarios` et `knownScenarioIds`.
   * Clé `publishedScenarios` absente (migration pas encore faite) : lignes inchangées, le démon publie comme avant.
   */
  public static function applyScenarioPublication(array $_rows): array {
    return jeedom2ha_scenario_publication_rows(
      $_rows,
      jeedom2ha_scenario_id_list(config::byKey(JEEDOM2HA_PUBLISHED_SCENARIOS_KEY, __CLASS__, '', true)),
      jeedom2ha_scenario_id_list(config::byKey(JEEDOM2HA_KNOWN_SCENARIOS_KEY, __CLASS__, '', true))
    );
  }

  /**
   * Front v3 (Lot 4a) — identifiants des scénarios lisibles, ou null si la lecture est incomplète (migration reportée).
   */
  public static function readableScenarioIds(): ?array {
    $payload = self::buildScenariosPayload(class_exists('scenario') ? scenario::all() : null);
    if ($payload['complete'] !== true) {
      return null;
    }
    return array_map(function ($row) {
      return (int) $row['id'];
    }, $payload['scenarios']);
  }

  /**
   * Front v3 (Lot 4a) — dépendances des fonctions pures de jeedom2ha_scenario_publication.php (configuration réelle).
   */
  public static function scenarioPublicationDeps(?callable $_isFresh = null): array {
    return array(
      'read' => function (string $key) {
        return config::byKey($key, __CLASS__, '', true);
      },
      'save' => function (string $key, string $value) {
        config::save($key, $value, __CLASS__);
      },
      'readableIds' => function () {
        return self::readableScenarioIds();
      },
      'isFresh' => $_isFresh !== null ? $_isFresh : function () {
        return false;
      },
      'log' => function (string $level, string $message) {
        log::add(__CLASS__, $level, $message);
      },
    );
  }

  /**
   * Story 24.1 — contexte de lecture (LECTURE SEULE) de la règle d'exposition HomeKit.
   * N'appelle jamais le plugin Homebridge : lit l'installation/activation du plugin, sa clé
   * `sendToHomebridgeDefault` (config::byKey) et la liste des plugins actifs.
   *
   * @param array $_roomRaw [id de pièce => valeur brute de configuration.sendToHomebridge]
   */
  public static function buildHomekitExposureContext(array $_roomRaw): array {
    $ctx = array(
      'homebridge'          => 'unreadable',
      'default'             => null,
      'active_plugins'      => null,
      'rooms'               => $_roomRaw,
    );
    if (!class_exists('plugin')) {
      return $ctx;
    }
    $homebridge = null;
    try {
      $homebridge = plugin::byId('homebridge');
    } catch (Throwable $e) {
      $ctx['homebridge'] = 'absent'; // plugin::byId lève une exception si le plugin n'est pas installé
    }
    if (is_object($homebridge)) {
      try {
        $ctx['homebridge'] = (intval($homebridge->isActive()) === 1) ? 'present' : 'absent';
      } catch (Throwable $e) {
        $ctx['homebridge'] = 'unreadable'; // plugin installé mais état illisible : jamais « absent »
      }
    }
    if ($ctx['homebridge'] !== 'present') {
      return $ctx;
    }
    try {
      $ctx['default'] = config::byKey('sendToHomebridgeDefault', 'homebridge', 1, true);
    } catch (Throwable $e) {
      $ctx['default'] = JEEDOM2HA_HOMEKIT_UNREADABLE; // illisible : jamais false par défaut
    }
    try {
      $ctx['active_plugins'] = jeedom2ha_homekit_normalize_active_plugins(plugin::listPlugin(true, false, true, true));
    } catch (Throwable $e) {
      $ctx['active_plugins'] = null;
    }
    return $ctx;
  }

  /**
   * Extrait la topologie complète de Jeedom pour synchronisation daemon.
   * Strictement Read-Only : utilise le cache pour les valeurs, jamais execCmd.
   */
  public static function getFullTopology(): array {
    // Heure relevée AVANT toute lecture : le démon garde les événements reçus pendant la lecture (plus récents que
    // les valeurs ci-dessous), au lieu de les écraser par une valeur périmée.
    $result = array('topology_read_at' => microtime(true), 'objects' => array(), 'eq_logics' => array());

    // 1. Objects Jeedom (contexte spatial / suggested_area)
    $homekitRoomRaw = array(); // Story 24.1 — configuration.sendToHomebridge brute par pièce (lecture seule)
    foreach (jeeObject::all() as $obj) {
      try {
        $homekitRoomRaw[intval($obj->getId())] = $obj->getConfiguration('sendToHomebridge', 0);
      } catch (Throwable $e) {
        $homekitRoomRaw[intval($obj->getId())] = JEEDOM2HA_HOMEKIT_UNREADABLE;
      }
      $result['objects'][] = array(
        'id'        => intval($obj->getId()),
        'name'      => $obj->getName(),
        'father_id' => ($obj->getFather_id() !== null) ? intval($obj->getFather_id()) : null,
        'isVisible' => (bool)$obj->getIsVisible(),
      );
    }

    // Filtrage multicritères (Story 4.3) — lire la config avant la boucle eqLogic
    $excludedPlugins = array_filter(array_unique(array_map('trim', explode(',', config::byKey('excludedPlugins', __CLASS__, '')))));
    $excludedObjectsRaw = array_filter(array_unique(array_map('trim', explode(',', config::byKey('excludedObjects', __CLASS__, '')))), 'is_numeric');
    $excludedObjects = array_map('intval', $excludedObjectsRaw);
    $confidencePolicy = config::byKey('confidencePolicy', __CLASS__, 'sure_probable');
    if (!in_array($confidencePolicy, ['sure_only', 'sure_probable'])) {
      $confidencePolicy = 'sure_probable';
    }

    // Story 1.1 — Scope canonique brut (la normalisation métier reste backend-only, côté daemon).
    $globalScopeRaw = self::_scopeRawStateToString(config::byKey('publishedScopeGlobalState', __CLASS__, 'inherit'));
    $scopeObjectsRawMap = self::_decodeScopeStateMap(config::byKey('publishedScopeObjectsStates', __CLASS__, '{}'));
    $scopeEqLogicsRawMap = self::_decodeScopeStateMap(config::byKey('publishedScopeEqLogicsStates', __CLASS__, '{}'));
    $publishedScope = array(
      'global' => array(
        'raw_state' => ($globalScopeRaw !== '') ? $globalScopeRaw : 'inherit',
        'source' => 'config_scope_global',
      ),
      'pieces' => array(),
      'equipements' => array(),
    );

    foreach ($result['objects'] as $objData) {
      $objectId = intval($objData['id']);
      $pieceKey = strval($objectId);
      $pieceRawState = 'inherit';
      $pieceSource = 'default_inherit';
      if (array_key_exists($pieceKey, $scopeObjectsRawMap) && $scopeObjectsRawMap[$pieceKey] !== '') {
        $pieceRawState = $scopeObjectsRawMap[$pieceKey];
        $pieceSource = 'config_scope_piece';
      }
      $publishedScope['pieces'][$pieceKey] = array(
        'raw_state' => $pieceRawState,
        'source' => $pieceSource,
      );
    }

    // Story 24.1 — contexte de la règle d'exposition HomeKit (lu une fois, lecture seule)
    $homekitContext = self::buildHomekitExposureContext($homekitRoomRaw);

    // 2. EqLogics (équipements)
    foreach (eqLogic::all() as $eq) {
      // Exclure les équipements de ce plugin
      if ($eq->getEqType_name() === __CLASS__) {
        continue;
      }

      $status = array();
      if (method_exists($eq, 'getStatus')) {
        $timeout = $eq->getStatus('timeout', null);
        if ($timeout !== null && $timeout !== '') {
          $status['timeout'] = $timeout;
        }

        $lastCommunication = $eq->getStatus('lastCommunication', null);
        if ($lastCommunication !== null && $lastCommunication !== '') {
          $status['lastCommunication'] = strval($lastCommunication);
        }
      }

      $cmds = array();
      foreach (cmd::byEqLogicId($eq->getId()) as $cmd) {
        $cmds[] = array(
          'id'            => intval($cmd->getId()),
          'name'          => $cmd->getName(),
          'generic_type'  => $cmd->getGeneric_type() ?: null,
          'type'          => $cmd->getType(),
          'sub_type'      => $cmd->getSubType(),
          'current_value' => $cmd->getCache('value', null),
          'unit'          => $cmd->getUnite() ?: null,
          'is_visible'    => (bool)$cmd->getIsVisible(),
          'is_historized' => (bool)$cmd->getIsHistorized(),
          'logical_id'    => jeedom2ha_normalize_logical_id(method_exists($cmd, 'getLogicalId') ? $cmd->getLogicalId() : null),
          // Story 24.8 — option d'affichage « Inverser » (lue par le démon pour l'état d'une vanne)
          'invert_binary' => method_exists($cmd, 'getDisplay') ? (bool)$cmd->getDisplay('invertBinary', 0) : false,
          // Story 24.8 (D2) — info liée d'une action (« Valeur » du cœur : id de la commande d'état), pour apparier les vannes
          'linked_value'  => ($cmd->getType() === 'action' && method_exists($cmd, 'getValue')) ? (string)$cmd->getValue() : null,
          // Story 24.15 (D3) — bornes d'une action (configuration minValue / maxValue du cœur), pour la consigne d'un thermostat
          'min_value'     => ($cmd->getType() === 'action' && method_exists($cmd, 'getConfiguration')) ? $cmd->getConfiguration('minValue', null) : null,
          'max_value'     => ($cmd->getType() === 'action' && method_exists($cmd, 'getConfiguration')) ? $cmd->getConfiguration('maxValue', null) : null,
        );
        // Correctif fix/daemon-sync-body-limit — pas de clé de borne vide sur chaque commande (payload de synchro allégé).
        $cmds[count($cmds) - 1] = jeedom2ha_drop_empty_bounds($cmds[count($cmds) - 1]);
        // fix/switch-appariement-etat — info reliée à l'action (updateCmdId du cœur, infoId du plugin virtual),
        // ajoutée seulement si renseignée.
        $cmds[count($cmds) - 1] += jeedom2ha_action_links(
          strval($cmd->getType()),
          strval($eq->getEqType_name()),
          function (string $key) use ($cmd) {
            return method_exists($cmd, 'getConfiguration') ? $cmd->getConfiguration($key, null) : null;
          }
        );
      }

      // Calcul de l'exclusion avec priorité : eqlogic > plugin > object (Story 4.3)
      $isExcluded = false;
      $exclusionSource = null;
      if (method_exists($eq, 'getConfiguration') && (bool)$eq->getConfiguration('jeedom2ha_excluded', false)) {
        $isExcluded = true;
        $exclusionSource = 'eqlogic'; // Priorité 1 — exclusion individuelle
      } elseif (!empty($excludedPlugins) && method_exists($eq, 'getEqType_name') && in_array($eq->getEqType_name(), $excludedPlugins)) {
        $isExcluded = true;
        $exclusionSource = 'plugin'; // Priorité 2 — exclusion par plugin
      } elseif (!empty($excludedObjects) && method_exists($eq, 'getObject_id') && $eq->getObject_id() !== null && in_array((int)$eq->getObject_id(), $excludedObjects)) {
        $isExcluded = true;
        $exclusionSource = 'object'; // Priorité 3 — exclusion par pièce
      }

      // Story 24.1 — signal d'exposition HomeKit (tri-état, lecture seule, sans effet sur les décisions)
      // Tableau brut de configuration, comme Homebridge (isset sur la clé, pas de valeur par défaut).
      try {
        $homekitEqConf = method_exists($eq, 'getConfiguration') ? $eq->getConfiguration() : array();
      } catch (Throwable $e) {
        $homekitEqConf = JEEDOM2HA_HOMEKIT_UNREADABLE;
      }
      try {
        $homekit = jeedom2ha_homekit_eq_exposure(
          method_exists($eq, 'getEqType_name') ? strval($eq->getEqType_name()) : '',
          method_exists($eq, 'getObject_id') ? $eq->getObject_id() : null,
          $homekitEqConf,
          $homekitContext
        );
      } catch (Throwable $e) {
        $homekit = jeedom2ha_homekit_result(null, 'illisible');
      }

      $eqData = array(
        'id'           => intval($eq->getId()),
        'name'         => $eq->getName(),
        'object_id'    => (method_exists($eq, 'getObject_id') && $eq->getObject_id() !== null) ? intval($eq->getObject_id()) : null,
        'is_enable'    => method_exists($eq, 'getIsEnable') ? (bool)$eq->getIsEnable() : true, // Actif par défaut si on ne peut pas savoir
        'is_visible'   => method_exists($eq, 'getIsVisible') ? (bool)$eq->getIsVisible() : true,
        'eq_type'      => method_exists($eq, 'getEqType_name') ? $eq->getEqType_name() : 'unknown',
        'generic_type' => method_exists($eq, 'getGeneric_type') ? ($eq->getGeneric_type() ?: null) : null,
        'is_excluded'  => $isExcluded,
        'status'       => $status,
        'cmds'         => $cmds,
        'logical_id'   => jeedom2ha_normalize_logical_id(method_exists($eq, 'getLogicalId') ? $eq->getLogicalId() : null),
        'homekit_exposed'        => $homekit['exposed'],
        'homekit_exposed_source' => $homekit['source'],
      );
      // Ajouter exclusion_source uniquement si exclu (ne pas polluer le payload)
      if ($isExcluded) {
        $eqData['exclusion_source'] = $exclusionSource;
      }
      // FR49 (CC-64) — clés de mode d'une alarme (Homebridge), lecture seule, ajoutées seulement si présentes.
      $alarmModeConfig = jeedom2ha_alarm_mode_config(
        array_map(function ($c) { return $c['generic_type'] ?? null; }, $cmds),
        function (string $key) use ($eq) {
          return method_exists($eq, 'getConfiguration') ? $eq->getConfiguration($key, null) : null;
        }
      );
      if (!empty($alarmModeConfig)) {
        $eqData['alarm_mode_config'] = $alarmModeConfig;
      }
      $result['eq_logics'][] = $eqData;

      // Scope équipement brut (sans normalisation métier ici).
      $eqId = intval($eq->getId());
      $eqKey = strval($eqId);
      $eqScopeRawState = null;
      $eqScopeSource = 'default_inherit';
      if (method_exists($eq, 'getConfiguration')) {
        $eqScopeRawState = self::_scopeRawStateToString($eq->getConfiguration('jeedom2ha_scope_state', null));
        if ($eqScopeRawState !== '') {
          $eqScopeSource = 'config_scope_equipement';
        }
      }
      if (($eqScopeRawState === null || $eqScopeRawState === '') && array_key_exists($eqKey, $scopeEqLogicsRawMap) && $scopeEqLogicsRawMap[$eqKey] !== '') {
        $eqScopeRawState = $scopeEqLogicsRawMap[$eqKey];
        $eqScopeSource = 'config_scope_equipement_map';
      }
      if ($eqScopeRawState === null || $eqScopeRawState === '') {
        $eqScopeRawState = 'inherit';
      }
      $publishedScope['equipements'][$eqKey] = array(
        'raw_state' => $eqScopeRawState,
        'source' => $eqScopeSource,
      );
    }

    // 3. Scenarios Jeedom (Story 10.1 — publiés comme HA button)
    $scenariosPayload = self::buildScenariosPayload(class_exists('scenario') ? scenario::all() : null);
    // Front v3 (Lot 4a) — groupe et mode de lancement, lus à part (buildScenariosPayload reste inchangé).
    $scenariosPayload['scenarios'] = self::applyScenarioLaunchInfo($scenariosPayload['scenarios'], class_exists('scenario') ? scenario::all() : null);
    // Front v3 (Lot 4a, option B) — publication choisie par l'utilisateur (`published`, `is_new`), additive.
    $scenariosPayload['scenarios'] = self::applyScenarioPublication($scenariosPayload['scenarios']);
    $result['scenarios'] = $scenariosPayload['scenarios'];
    // Story 21.1 — le démon ne purge les boutons de scénarios que si la lecture est complète.
    $result['scenarios_complete'] = $scenariosPayload['complete'];

    // Ajout de sync_config pour la politique de confiance (Story 4.3)
    // Story 24.2 — réglages de filtrage (identifiants seulement) pour l'export de décision.
    $result['sync_config'] = array(
      'confidence_policy' => $confidencePolicy,
      'excluded_plugins' => array_values($excludedPlugins),
      'excluded_piece_ids' => array_values($excludedObjects),
    );
    $result['published_scope'] = $publishedScope;

    log::add(__CLASS__, 'info', '[TOPOLOGY] Scan complet : ' . count($result['objects']) . ' objets, ' . count($result['eq_logics']) . ' eqLogics, ' . count($result['scenarios']) . ' scénarios');
    return $result;
  }

  /*     * *********************Méthodes d'instance************************* */

  // Fonction exécutée automatiquement avant la création de l'équipement
  public function preInsert() {
  }

  // Fonction exécutée automatiquement après la création de l'équipement
  public function postInsert() {
  }

  // Fonction exécutée automatiquement avant la mise à jour de l'équipement
  public function preUpdate() {
  }

  // Fonction exécutée automatiquement après la mise à jour de l'équipement
  public function postUpdate() {
  }

  // Fonction exécutée automatiquement avant la sauvegarde (création ou mise à jour) de l'équipement
  public function preSave() {
  }

  // Fonction exécutée automatiquement après la sauvegarde (création ou mise à jour) de l'équipement
  public function postSave() {
  }

  // Fonction exécutée automatiquement avant la suppression de l'équipement
  public function preRemove() {
  }

  // Fonction exécutée automatiquement après la suppression de l'équipement
  public function postRemove() {
  }

  /*
  * Permet de crypter/décrypter automatiquement des champs de configuration des équipements
  * Exemple avec le champ "Mot de passe" (password)
  public function decrypt() {
    $this->setConfiguration('password', utils::decrypt($this->getConfiguration('password')));
  }
  public function encrypt() {
    $this->setConfiguration('password', utils::encrypt($this->getConfiguration('password')));
  }
  */

  /*
  * Permet de modifier l'affichage du widget (également utilisable par les commandes)
  public function toHtml($_version = 'dashboard') {}
  */

  /*     * **********************Getteur Setteur*************************** */
}

class jeedom2haCmd extends cmd {
  /*     * *************************Attributs****************************** */

  /*
  public static $_widgetPossibility = array();
  */

  /*     * ***********************Methode static*************************** */


  /*     * *********************Methode d'instance************************* */

  /*
  * Permet d'empêcher la suppression des commandes même si elles ne sont pas dans la nouvelle configuration de l'équipement envoyé en JS
  public function dontRemoveCmd() {
    return true;
  }
  */

  // Exécution d'une commande
  public function execute($_options = array()) {
  }

  /*     * **********************Getteur Setteur*************************** */
}
