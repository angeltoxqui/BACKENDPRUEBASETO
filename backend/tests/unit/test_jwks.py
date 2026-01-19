from jwt import ExpiredSignatureError
import jwt

from fastapi import HTTPException

from app.core import security


class _FakeSigningKey:
    def __init__(self, key: str):
        self.key = key


class _FakeManager:
    def __init__(self, signing_key: _FakeSigningKey):
        self._signing_key = signing_key

    def get_signing_key_from_jwt(self, token: str):
        return self._signing_key


def test_decode_supabase_token_success(monkeypatch):
    fake_key = _FakeSigningKey("PUBLIC_KEY")
    monkeypatch.setattr(security, "jwks_manager", _FakeManager(fake_key))

    # Force jwt.decode to return a predictable claims dict
    monkeypatch.setattr(
        jwt, "decode", lambda token, **kwargs: {"sub": "user:1", "email": "a@b.com"}
    )

    claims = security.decode_supabase_token("dummy-token")
    assert isinstance(claims, dict)
    assert claims["sub"] == "user:1"


def test_decode_supabase_token_no_jwks(monkeypatch):
    monkeypatch.setattr(security, "jwks_manager", None)

    try:
        security.decode_supabase_token("x")
        assert False, "Expected HTTPException"
    except HTTPException as exc:
        assert exc.status_code == 503


def test_decode_supabase_token_expired(monkeypatch):
    fake_key = _FakeSigningKey("PUBLIC_KEY")
    monkeypatch.setattr(security, "jwks_manager", _FakeManager(fake_key))

    def _raise(token, **kwargs):
        raise ExpiredSignatureError()

    monkeypatch.setattr(jwt, "decode", _raise)

    try:
        security.decode_supabase_token("dummy")
        assert False, "Expected HTTPException for expired token"
    except HTTPException as exc:
        assert exc.status_code == 401
