<?php
// Test de connexion MQTT sans réponse du démon : arrêté, délai dépassé ou réponse inexploitable. Fonction pure, sans cœur Jeedom.
// Exécution : php tests/test_php_mqtt_test_failure.php

require_once dirname(__DIR__) . '/core/php/jeedom2ha_action_budget.php';

$failed = 0;
function check($label, $condition) {
    global $failed;
    echo ($condition ? '  ✔ ' : '  ✖ ') . $label . "\n";
    if (!$condition) {
        $failed++;
    }
}

$stopped = jeedom2ha_mqtt_test_failure(false, 0.01, 15);
check('démon arrêté : dit « arrêté », aucun délai annoncé', strpos($stopped['log'], 'arrêté') !== false
    && strpos($stopped['message'], 'arrêté') !== false && !preg_match('/timeout|délai|15/', $stopped['log'] . $stopped['message']));
check('démon arrêté : code lu par la page', $stopped['code'] === JEEDOM2HA_DAEMON_STOPPED_CODE);
check('code identique dans configuration.php', strpos(
    file_get_contents(dirname(__DIR__) . '/plugin_info/configuration.php'),
    'var J2HA_DAEMON_STOPPED_CODE = ' . JEEDOM2HA_DAEMON_STOPPED_CODE . ';') !== false);
$late = jeedom2ha_mqtt_test_failure(true, 15.02, 15);
check('délai réellement dépassé : annoncé', strpos($late['log'], 'délai de 15 s dépassé') !== false && $late['code'] === 0);
$bad = jeedom2ha_mqtt_test_failure(true, 0.2, 15);
check('réponse inexploitable : ni « arrêté » ni délai', !preg_match('/arrêté|délai|timeout/', $bad['log'] . $bad['message']) && $bad['code'] === 0);

echo $failed === 0 ? "\n5 réussis, 0 échoués\n" : "\n{$failed} échoués\n";
exit($failed === 0 ? 0 : 1);
