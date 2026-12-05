#!/usr/bin/env python3
"""Copie du flux RSS de CowcotLand en UTF-8 (via wreq).

Usage : cd /_/Fondation/py && python3 cowcotland.py
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from datetime import timedelta
from pathlib import Path

import wreq
from wreq.blocking import Client

URL = "https://www.cowcotland.com/backend.php"
DEST = Path("/_/Fondation/autres/cowcotland.xml")
OWNER = "caddy"
GROUP = "caddy"
MODE = 0o664


def fetch() -> bytes:
    client = Client(emulation=wreq.Emulation.Chrome154, timeout=timedelta(seconds=30))
    resp = client.get(URL)
    data = bytes(resp.bytes())
    code = int(str(resp.status).split()[0]) if not isinstance(resp.status, int) else resp.status
    if code != 200:
        raise RuntimeError(f"HTTP {code} ({len(data)} octets)")
    if b"<rss" not in data[:2048] and b"<?xml" not in data[:100]:
        raise RuntimeError("Réponse reçue mais ce n'est pas du XML (page Cloudflare ?)")
    declaration = b'<?xml version="1.0" encoding="ISO-8859-1"?>'
    if data.startswith(declaration):
        data = data.replace(declaration, b'<?xml version="1.0" encoding="UTF-8"?>', 1)
        data = data.decode("cp1252").encode("utf-8")
    else:
        data.decode("utf-8")
    return data


def save(data: bytes) -> None:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    # Écriture atomique : le serveur web ne lit jamais un fichier à moitié écrit
    fd, tmp = tempfile.mkstemp(dir=DEST.parent, prefix=".cowcotland-")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        shutil.chown(tmp, OWNER, GROUP)
        os.chmod(tmp, MODE)
        os.replace(tmp, DEST)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def main() -> int:
    try:
        data = fetch()
        save(data)
    except Exception as exc:
        print(f"Erreur : {exc}", file=sys.stderr)
        return 1
    print(f"OK : {len(data)} octets -> {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
