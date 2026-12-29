<?php
// Cases de la page de configuration : la valeur affichée sans rien d'enregistré est celle que le code applique, et le premier
// enregistrement ne la change pas. Valeurs par défaut lues par le cœur dans core/config/jeedom2ha.config.ini.
// Faux `config` : mêmes règles que le cœur 4.4.20, 4.5.3 et 4.6.1 (byKey, byKeys, save), base en mémoire.
// Exécution : php tests/test_php_config_defaults.php

$root = dirname(__DIR__);
$failed = 0;
$passed = 0;
function check($label, $condition) {
    global $failed, $passed;
    echo ($condition ? '  ✔ ' : '  ✖ ') . $label . "\n";
    $condition ? $passed++ : $failed++;
}

class config {
    public static $db = array();
    public static function defaults() {
        $file = dirname(__DIR__) . '/core/config/jeedom2ha.config.ini';
        $ini = file_exists($file) ? parse_ini_file($file, true) : array();
        return isset($ini['jeedom2ha']) ? $ini['jeedom2ha'] : array();
    }
    public static function byKey($key, $plugin = 'core', $default = '') {
        if (isset(self::$db[$key]) && self::$db[$key] !== '') {
            return self::$db[$key];
        }
        $defaults = self::defaults();
        return isset($defaults[$key]) ? $defaults[$key] : $default;
    }
    public static function byKeys($keys) { // lecture faite par la page (jeedom.config.load)
        $defaults = self::defaults();
        $out = array();
        foreach ($keys as $key) {
            $out[$key] = isset(self::$db[$key]) ? self::$db[$key] : (isset($defaults[$key]) ? $defaults[$key] : '');
        }
        return $out;
    }
    public static function save($key, $value) {
        $defaults = self::defaults();
        if (isset($defaults[$key]) && $value == $defaults[$key]) {
            unset(self::$db[$key]);
            return;
        }
        self::$db[$key] = $value;
    }
}

$page = file_get_contents($root . '/plugin_info/configuration.php');
preg_match_all('/<input type="checkbox" class="configKey" data-l1key="([A-Za-z]+)"/', $page, $m);
$boxes = $m[1];
sort($boxes);
check('cases de la page : ' . implode(', ', $boxes), $boxes === array('alarmDisarmCodeClear', 'mqttTls', 'mqttTlsVerify', 'publishSystemHealth'));

// Valeur appliquée par le code : troisième argument de config::byKey dans la classe du plugin.
$class = file_get_contents($root . '/core/class/jeedom2ha.class.php');
$codeDefault = array('alarmDisarmCodeClear' => '0'); // action ponctuelle : jamais lue comme un réglage
foreach (array('mqttTls' => "'mqttTls'", 'mqttTlsVerify' => "'mqttTlsVerify'", 'publishSystemHealth' => 'JEEDOM2HA_SYSTEM_HEALTH_ENABLED_KEY') as $key => $source) {
    check("défaut du code trouvé : {$key}", preg_match('/config::byKey\(' . $source . ", __CLASS__, '([01])'\)/", $class, $d) === 1);
    $codeDefault[$key] = isset($d[1]) ? $d[1] : null;
}
$shown = function ($values, $key) { return $values[$key] == '1' ? '1' : '0'; }; // setJeeValues : cochée si 1
$applied = function ($key) use ($codeDefault) { return (string) config::byKey($key, 'jeedom2ha', $codeDefault[$key]); };

foreach ($boxes as $key) {
    config::$db = array();
    $display = $shown(config::byKeys($boxes), $key);
    check("installation neuve, {$key} : case affichée = valeur appliquée ({$codeDefault[$key]})", $display === $applied($key));
    config::save($key, $display); // « Sauvegarder » et le bouton guidé enregistrent la case telle qu'affichée
    check("premier enregistrement, {$key} : valeur appliquée inchangée", $applied($key) === $codeDefault[$key]);
}
foreach (array('0', '1') as $stored) {
    config::$db = array('mqttTlsVerify' => $stored);
    check("valeur déjà enregistrée {$stored} : affichée et appliquée telle quelle", $shown(config::byKeys($boxes), 'mqttTlsVerify') === $stored && $applied('mqttTlsVerify') === $stored);
    config::save('mqttTlsVerify', $stored);
    check("valeur déjà enregistrée {$stored} : inchangée après un nouvel enregistrement", $applied('mqttTlsVerify') === $stored);
}
config::$db = array();
config::save('mqttTlsVerify', '0');
check('case décochée volontairement : 0 enregistré et appliqué', $applied('mqttTlsVerify') === '0');

// L'import depuis MQTT Manager n'écrit pas cette clé : la valeur en place reste.
$ajax = file_get_contents($root . '/core/ajax/jeedom2ha.ajax.php');
check('import MQTT Manager : mqttTlsVerify jamais écrit', strpos($ajax, 'mqttTlsVerify') === false);

echo "\n{$passed} réussis, {$failed} échoués\n";
exit($failed === 0 ? 0 : 1);
