"""Le dépôt est public : aucun fichier suivi ne porte de donnée de la maison (décision d'Alexandre du 25/12/2026).

Les mots interdits ne sont comparés que par empreinte sha256 de jetons en minuscules, jamais écrits en clair ; un échec ne
donne que le fichier et la ligne. Valeurs neutres : 192.0.2.x, example.org, /home/dev, /Users/dev, dev@, Nord, Sud, Ouest, Commune.
"""
import hashlib
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FORBIDDEN = frozenset((
    'befa156f0283eb0062beb9b86e16a413e1cf8c5135e5518d5c4fa321ce0c7b6b',
    '9525c464f53104d2fa0a3b3ed4b9769a1d1cb61c3f320588846feb2df7af2318',
    'dfef5e53f9848472560a3e680a310d097ecc75919740646df38d31cab7aa07ac',
    '1e6685ff0e8cfa483b7f496a60346c34631ff24e46a1efb7c1ae20b80cbc8d98',
    '8e0ae2c14daf913ac4405d97f722e3fbf76ea225e2f346433e1d99be82f2b29a',
    '936cc0e4bfc9646ef876184b20aca050f8f3432b6af06d5ce688a7d0670d2b07',
    '41ee187663f903e256bd2abeb70a0d73c69df9a09bb08c1a380d66a5aafede4c',
    '7b1f4a83186e0f50bcdbe1d0adcd48f4b1e654cf7b66633b385bda68b6fff52d',
    'e07114b87152804375fd7a55ab60c29f86e75abeedd21b2b421fa11b8a9e0250',
    '945e4caa5e9f1d116fb1aba233fd3fd2206a20a9b7fb1e5937c6ad6ad8c67140',
))
# Adresses privées en 192.168 admises comme exemples : aucune aujourd'hui (préférer 192.0.2.x, réservée à la documentation).
ALLOWED_ADDRESSES = frozenset()

ADDRESS = re.compile(r"(?<![\d.])192\.168\.(?:\d{1,3}|[xX*])\.(?:\d{1,3}|[xX*])(?!\d)")
ESCAPE = re.compile(r"\\u([0-9a-fA-F]{4})")
TOKENS = (
    re.compile(r"[^\W\d_]+"),  # mots
    re.compile(r"[A-Z]?[a-zà-öø-ÿ]+"),  # mots collés (casse mixte)
    re.compile(r"/(?:Users|home)/[A-Za-z0-9_-]+"),  # dossiers personnels
    re.compile(r"[A-Za-z0-9_-]+@"),  # comptes
    re.compile(r"[A-Za-z0-9-]+\.[A-Za-z]{2,}(?![A-Za-z0-9-])"),  # domaines (deux derniers niveaux)
)


def _digest(token):
    return hashlib.sha256(token.lower().encode("utf-8")).hexdigest()


def _tokens(text):
    text = unicodedata.normalize("NFC", ESCAPE.sub(lambda m: chr(int(m.group(1), 16)), text))
    return {token for pattern in TOKENS for token in pattern.findall(text)}


def _violations(text, forbidden=FORBIDDEN):
    """Numéros des lignes en faute."""
    # Un seul passage sur les jetons distincts du fichier ; le détail par ligne n'est calculé qu'en cas de faute.
    if not ADDRESS.search(text) and not any(_digest(t) in forbidden for t in _tokens(text)):
        return []
    return [
        number for number, line in enumerate(text.split("\n"), 1)
        if any(a not in ALLOWED_ADDRESSES for a in ADDRESS.findall(line)) or any(_digest(t) in forbidden for t in _tokens(line))
    ]


def _tracked_files():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True).stdout
    return [name for name in out.decode("utf-8").split("\0") if name]


def test_aucune_donnee_de_la_maison_dans_les_fichiers_suivis():
    files = _tracked_files()
    assert files
    found = []
    for name in files:
        if _violations(name):
            found.append(f"{name} (nom du fichier)")
        path = ROOT / name
        if path.is_symlink() or not path.is_file():
            continue
        data = path.read_bytes()
        if b"\0" in data:
            continue  # binaire
        found.extend(f"{name}:{number}" for number in _violations(data.decode("utf-8", "replace")))
    assert not found, "donnée de la maison dans un fichier suivi : " + ", ".join(found)


def test_le_controle_detecte_chaque_forme():
    ip = ".".join(("192", "168", "7", "9"))
    assert _violations(f"a\nhost={ip}:80") == [2]
    assert _violations("192.0.2.21 192.0.2.x") == []
    fake = frozenset(map(_digest, ("prénom", "maison-test.fr", "/home/untel", "untel@")))
    for text in ("[Prénom] volet", "chambre_prénom_2", "VoletPrénom", "Pr\\u00e9nom", "Pre\u0301nom", "https://box.maison-test.fr/x",
                 "cd /home/untel/x", "ssh untel@box"):
        assert _violations(text, fake) == [1], text
    for text in ("prénoms", "autreuntel@box", "/home/untel2", "maison-test.fr2"):
        assert _violations(text, fake) == [], text
