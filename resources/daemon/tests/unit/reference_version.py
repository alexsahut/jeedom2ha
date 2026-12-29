"""Références de projection : ``origin.sw_version`` suit info.json, sans épingler de version dans les fichiers.

Les fichiers de référence ont été capturés avec « 0.2.0 » ; à la lecture, ce seul champ prend la version courante.
"""

import json
import re

from models.plugin_version import PLUGIN_VERSION

# Champ JSON, direct ou échappé dans une chaîne (payload MQTT sérialisé).
_SW_VERSION_FIELD = re.compile(r'(sw_version\\?": \\?")0\.2\.0(?=\\?")')


def load_reference(path):
    text = path.read_text(encoding="utf-8")
    return json.loads(_SW_VERSION_FIELD.sub(lambda m: m.group(1) + PLUGIN_VERSION, text))
