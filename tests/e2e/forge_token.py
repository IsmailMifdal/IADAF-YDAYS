"""Jetons internes forgés pour la suite de bout en bout — bibliothèque standard et openssl.

    python tests/e2e/forge_token.py <alg> <émetteur> <répertoire>

alg : HS256 (signé avec INTERNAL_JWT_SECRET, lu dans l'environnement), RS256
(signé avec une clé RSA jetable écrite dans <répertoire>) ou none. Affiche le
jeton. Ne jamais utiliser le secret de production sur un poste de travail.
"""

import base64
import hashlib
import hmac
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def b64(data: bytes) -> str:
    """Encodage base64url sans remplissage, celui des JWT."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def forge(alg: str, issuer: str, directory: Path) -> str:
    """Jeton signé avec ``alg`` pour l'émetteur ``issuer``, valable une minute.

    La clé RSA est créée une fois dans ``directory`` : elle n'est publiée par
    aucun JWKS, donc aucun service ne doit accepter ce qu'elle signe.
    """
    now = int(time.time())
    header = b64(json.dumps({"alg": alg, "typ": "JWT"}).encode())
    claims = b64(json.dumps({"iss": issuer, "aud": "iadaf-backend", "sub": "e2e-forged",
                             "iat": now, "exp": now + 60}).encode())
    signing_input = f"{header}.{claims}".encode()
    if alg == "HS256":
        secret = os.environ.get("INTERNAL_JWT_SECRET", "").encode()
        if len(secret) < 32:
            raise SystemExit("INTERNAL_JWT_SECRET manquant ou trop court (32 octets minimum)")
        signature = hmac.new(secret, signing_input, hashlib.sha256).digest()
    elif alg == "RS256":
        key = directory / "forged-rsa.pem"
        if not key.exists():
            subprocess.run(["openssl", "genpkey", "-algorithm", "RSA", "-pkeyopt", "rsa_keygen_bits:2048",
                            "-out", str(key)], check=True, capture_output=True)
        signature = subprocess.run(["openssl", "dgst", "-sha256", "-sign", str(key)], input=signing_input,
                                   check=True, capture_output=True).stdout
    elif alg == "none":
        signature = b""
    else:
        raise SystemExit(f"alg inconnu : {alg}")
    return f"{header}.{claims}.{b64(signature)}"


if __name__ == "__main__":
    # Sans fin de ligne : sous Git Bash (Windows), print ajouterait un \r au jeton.
    sys.stdout.write(forge(sys.argv[1], sys.argv[2], Path(sys.argv[3])))
