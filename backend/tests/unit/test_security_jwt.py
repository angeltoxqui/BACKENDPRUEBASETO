from types import SimpleNamespace
import datetime

import jwt
import pytest
from fastapi import HTTPException
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives import serialization

import app.core.security as security


def _generate_rsa_keypair() -> tuple[bytes, bytes]:
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    priv_pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    pub_pem = priv.public_key().public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    return priv_pem, pub_pem


def test_decode_supabase_token_valid(monkeypatch):
    priv_pem, pub_pem = _generate_rsa_keypair()
    token = jwt.encode({"sub": "test-user"}, priv_pem, algorithm="RS256")

    fake_jwks = SimpleNamespace(
        get_signing_key_from_jwt=lambda t: SimpleNamespace(key=pub_pem)
    )
    monkeypatch.setattr(security, "jwks_manager", fake_jwks)

    claims = security.decode_supabase_token(token)
    assert claims.get("sub") == "test-user"


def test_decode_supabase_token_expired(monkeypatch):
    priv_pem, pub_pem = _generate_rsa_keypair()
    exp = datetime.datetime.utcnow() - datetime.timedelta(seconds=5)
    token = jwt.encode({"sub": "test-user", "exp": exp}, priv_pem, algorithm="RS256")

    fake_jwks = SimpleNamespace(
        get_signing_key_from_jwt=lambda t: SimpleNamespace(key=pub_pem)
    )
    monkeypatch.setattr(security, "jwks_manager", fake_jwks)

    with pytest.raises(HTTPException) as excinfo:
        security.decode_supabase_token(token)
    assert excinfo.value.status_code == 401
