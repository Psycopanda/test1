#!/usr/bin/env python3
"""test1 — « J'ai réussi ! »

Petit script de démonstration livré avec le dépôt `test1`.
Il porte le message attendu et sait vérifier que le README.md
(local et distant) le contient *exactement*, octet pour octet.

Usage :
    python3 main.py                 # affiche le message + vérifie le README local
    python3 main.py --remote        # vérifie aussi le README sur GitHub (via gh CLI)
    python3 main.py --message       # affiche seulement le message (sortie brute)
"""

from __future__ import annotations

import argparse
import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path

# Message exact attendu dans README.md (contenu octet pour octet, sans \n final).
MESSAGE = "J'ai réussi !"
EXPECTED = MESSAGE.encode("utf-8")

REPO = "Psycopanda/test1"
BRANCH = "main"
README_NAME = "README.md"

HERE = Path(__file__).resolve().parent
README_PATH = HERE / README_NAME


# --------------------------------------------------------------------------- #
# Lecture / vérification locale
# --------------------------------------------------------------------------- #
def read_local_readme() -> bytes:
    """Retourne le contenu brut du README.md local (bytes, aucun décodage)."""
    return README_PATH.read_bytes()


def verify_local() -> bool:
    """True si README.md local contient exactement MESSAGE."""
    if not README_PATH.is_file():
        print(f"[KO] {README_PATH} est absent.")
        return False
    raw = read_local_readme()
    if raw == EXPECTED:
        print(f"[OK] README.md local = {raw!r} ({len(raw)} octets)")
        return True
    print(f"[KO] README.md local = {raw!r}")
    print(f"     attendu          = {EXPECTED!r}")
    return False


# --------------------------------------------------------------------------- #
# Lecture / vérification distante (GitHub API via gh CLI ou GITHUB_TOKEN)
# --------------------------------------------------------------------------- #
def _gh_available() -> bool:
    return shutil.which("gh") is not None


def fetch_remote_readme() -> bytes | None:
    """Récupère le README.md distant en base64 via l'API GitHub.

    Deux stratégies :
      1. `gh api` (authentification déjà configurée sur le Pi) ;
      2. sinon, appel HTTP avec GITHUB_TOKEN.
    Retourne None si aucun moyen d'authentification n'est disponible.
    """
    endpoint = f"repos/{REPO}/contents/{README_NAME}?ref={BRANCH}"

    if _gh_available():
        proc = subprocess.run(
            ["gh", "api", endpoint, "--jq", ".content"],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            print(f"[KO] gh api a échoué : {proc.stderr.strip()}", file=sys.stderr)
            return None
        payload = proc.stdout
    else:
        import os
        import urllib.error
        import urllib.request

        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            print(
                "[KO] Ni `gh` ni GITHUB_TOKEN disponible pour interroger GitHub.",
                file=sys.stderr,
            )
            return None
        req = urllib.request.Request(
            f"https://api.github.com/{endpoint}",
            headers={
                "Authorization": f"token {token}",
                "Accept": "application/vnd.github+json",
                "User-Agent": "test1-verifier",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                payload = json.load(resp)["content"]
        except (urllib.error.URLError, KeyError, json.JSONDecodeError) as exc:
            print(f"[KO] Appel API GitHub impossible : {exc}", file=sys.stderr)
            return None

    # L'API renvoie du base64 avec des retours à la ligne : on les ignore.
    return base64.b64decode("".join(payload.split()))


def verify_remote() -> bool:
    """True si le README.md sur GitHub contient exactement MESSAGE."""
    raw = fetch_remote_readme()
    if raw is None:
        return False
    if raw == EXPECTED:
        print(f"[OK] README distant ({REPO}@{BRANCH}) = {raw!r} ({len(raw)} octets)")
        return True
    print(f"[KO] README distant = {raw!r}")
    print(f"     attendu        = {EXPECTED!r}")
    return False


# --------------------------------------------------------------------------- #
# Point d'entrée
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Affiche « J'ai réussi ! » et vérifie le README.md du dépôt test1."
    )
    parser.add_argument(
        "--message",
        action="store_true",
        help="affiche uniquement le message (sortie brute, sans vérification)",
    )
    parser.add_argument(
        "--remote",
        action="store_true",
        help="vérifie en plus le README.md publié sur GitHub",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.message:
        print(MESSAGE)
        return 0

    print(f"Dépôt   : {REPO} (branche {BRANCH})")
    print(f"Message : {MESSAGE}")
    print("-" * 52)

    ok = verify_local()
    if args.remote:
        ok = verify_remote() and ok

    print("-" * 52)
    if ok:
        print("Résultat : tout est conforme. J'ai réussi !")
        return 0
    print("Résultat : ÉCHEC de la vérification.", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
