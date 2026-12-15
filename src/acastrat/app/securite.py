"""Codes d'équipe, jetons signés, mot de passe de la console (ADR-006).

Aucune dépendance : HMAC-SHA256 pour les jetons, scrypt pour le mot de passe, `secrets` pour les codes.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from collections import defaultdict, deque
from typing import Any

ALPHABET_CODE = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # sans 0/O, 1/I/L
LONGUEUR_CODE = 8


def nouveau_code() -> str:
    return "".join(secrets.choice(ALPHABET_CODE) for _ in range(LONGUEUR_CODE))


def normaliser_code(code: str) -> str:
    return "".join(c for c in code.upper() if c.isalnum())


def nouveau_secret() -> str:
    return secrets.token_hex(32)


def _b64(octets: bytes) -> str:
    return base64.urlsafe_b64encode(octets).decode().rstrip("=")


def _deb64(texte: str) -> bytes:
    return base64.urlsafe_b64decode(texte + "=" * (-len(texte) % 4))


def signer(secret: str, charge: dict[str, Any]) -> str:
    corps = _b64(json.dumps(charge, sort_keys=True, separators=(",", ":")).encode())
    signature = _b64(hmac.new(secret.encode(), corps.encode(), hashlib.sha256).digest())
    return f"{corps}.{signature}"


def verifier(secret: str, jeton: str | None) -> dict[str, Any] | None:
    if not jeton or "." not in jeton:
        return None
    corps, signature = jeton.rsplit(".", 1)
    attendue = _b64(hmac.new(secret.encode(), corps.encode(), hashlib.sha256).digest())
    if not hmac.compare_digest(signature, attendue):
        return None
    try:
        return json.loads(_deb64(corps))
    except (ValueError, json.JSONDecodeError):
        return None


def empreinte_code(code: str) -> str:
    """Lie un jeton d'équipe à son code : renouveler le code invalide les jetons existants."""
    return hashlib.sha256(code.encode()).hexdigest()[:16]


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    sel = secrets.token_bytes(16)
    h = hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1)
    return f"scrypt${_b64(sel)}${_b64(h)}"


def verifier_mot_de_passe(mot_de_passe: str, stocke: str | None) -> bool:
    if not stocke:
        return False
    _, sel, h = stocke.split("$")
    calcule = hashlib.scrypt(mot_de_passe.encode(), salt=_deb64(sel), n=2**14, r=8, p=1)
    return hmac.compare_digest(_b64(calcule), h)


class LimiteTentatives:
    """Au plus `maximum` échecs par client sur `fenetre` secondes."""

    def __init__(self, maximum: int = 10, fenetre: float = 60.0):
        self.maximum, self.fenetre = maximum, fenetre
        self.echecs: dict[str, deque[float]] = defaultdict(deque)

    def bloque(self, client: str) -> bool:
        maintenant = time.monotonic()
        file = self.echecs[client]
        while file and maintenant - file[0] > self.fenetre:
            file.popleft()
        return len(file) >= self.maximum

    def echec(self, client: str) -> None:
        self.echecs[client].append(time.monotonic())
