"""Version du plugin : définition unique, lue dans ``plugin_info/info.json`` (``pluginVersion``).

Utilisée par le journal de démarrage, l'appareil du pont, le champ ``origin`` de chaque entité publiée et
``/system/status``. Une valeur illisible donne ``UNKNOWN_VERSION`` : le démon démarre toujours.
"""

import json
import os

# plugin_info/info.json est à la racine du plugin (resources/daemon/models/ → trois niveaux au-dessus).
PLUGIN_INFO_PATH = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "plugin_info", "info.json")
)

UNKNOWN_VERSION = "inconnu"


def read_plugin_version(info_json_path: str = PLUGIN_INFO_PATH) -> str:
    """Read ``pluginVersion`` from plugin_info/info.json.

    Falls back to ``UNKNOWN_VERSION`` if the file is absent, unreadable, not valid JSON, valid JSON whose root is not
    an object, or if ``pluginVersion`` is not a non-empty string — the daemon must never crash on a bad file.
    """
    try:
        with open(info_json_path, "r", encoding="utf-8") as fh:
            info = json.load(fh)
    except (OSError, ValueError):
        return UNKNOWN_VERSION
    version = info.get("pluginVersion") if isinstance(info, dict) else None
    if not isinstance(version, str) or not version.strip():
        return UNKNOWN_VERSION
    return version.strip()


PLUGIN_VERSION = read_plugin_version()
