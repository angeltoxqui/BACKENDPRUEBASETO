from fastapi import Request

from app import database


class _DummySession:
    def __init__(self) -> None:
        self.executed = []
        self.committed = False
        self.closed = False

    def execute(self, statement: object, params: dict | None = None) -> None:
        self.executed.append((statement, params))

    def commit(self) -> None:
        self.committed = True

    def close(self) -> None:
        self.closed = True


def _make_request(tenant_schema: str | None) -> Request:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "method": "GET",
        "path": "/",
        "headers": [],
    }
    request = Request(scope)
    if tenant_schema:
        request.state.tenant_schema = tenant_schema
    return request


def test_get_db_applies_search_path(monkeypatch) -> None:
    dummy = _DummySession()

    def fake_sessionmaker() -> _DummySession:
        return dummy

    monkeypatch.setattr(
        database, "_get_default_sessionmaker", lambda: fake_sessionmaker
    )

    request = _make_request("tenant_000123")
    gen = database.get_db(request)
    db = next(gen)

    assert db is dummy
    assert dummy.executed
    statement, params = dummy.executed[0]
    assert "set_config('search_path'" in str(statement)
    assert params == {"sp": "tenant_000123,public"}
    assert dummy.committed is True

    gen.close()
    assert dummy.closed is True


def test_get_db_without_tenant_schema(monkeypatch) -> None:
    dummy = _DummySession()

    def fake_sessionmaker() -> _DummySession:
        return dummy

    monkeypatch.setattr(
        database, "_get_default_sessionmaker", lambda: fake_sessionmaker
    )

    request = _make_request(None)
    gen = database.get_db(request)
    db = next(gen)

    assert db is dummy
    assert dummy.executed == []
    assert dummy.committed is False

    gen.close()
    assert dummy.closed is True
