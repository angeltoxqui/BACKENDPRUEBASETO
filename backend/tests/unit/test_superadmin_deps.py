import pytest
from fastapi import HTTPException

from app.core.security.deps import get_current_superadmin
from app.models.superadmin import SuperAdmin


def _cleanup(master_db_session, user_id: str) -> None:
    master_db_session.query(SuperAdmin).filter(SuperAdmin.user_id == user_id).delete()
    master_db_session.commit()


def test_get_current_superadmin_active(master_db_session):
    claims = {"sub": "33333333-3333-3333-3333-333333333333"}
    _cleanup(master_db_session, claims["sub"])

    admin = SuperAdmin(
        user_id=claims["sub"], email="active@example.com", is_active=True
    )
    master_db_session.add(admin)
    master_db_session.commit()

    result = get_current_superadmin(claims, master_db_session)
    assert result == claims


def test_get_current_superadmin_inactive(master_db_session):
    claims = {"sub": "44444444-4444-4444-4444-444444444444"}
    _cleanup(master_db_session, claims["sub"])

    admin = SuperAdmin(
        user_id=claims["sub"], email="inactive@example.com", is_active=False
    )
    master_db_session.add(admin)
    master_db_session.commit()

    with pytest.raises(HTTPException) as exc:
        get_current_superadmin(claims, master_db_session)

    assert exc.value.status_code == 403
