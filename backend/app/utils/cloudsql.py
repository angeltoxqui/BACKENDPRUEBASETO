from __future__ import annotations

from dataclasses import dataclass

import sqlalchemy

from typing import TYPE_CHECKING

from backend.app.core.config import Settings

if TYPE_CHECKING:  # pragma: no cover
    from google.cloud.sql.connector import IPTypes


@dataclass(frozen=True)
class CloudSQLConfig:
    instance_connection_name: str
    user: str
    password: str | None
    database: str
    ip_type: IPTypes


def _parse_ip_type(value: str | None) -> IPTypes:
    from google.cloud.sql.connector import IPTypes

    if not value:
        return IPTypes.PUBLIC

    normalized = value.strip().lower()
    mapping: dict[str, IPTypes] = {
        "public": IPTypes.PUBLIC,
        "private": IPTypes.PRIVATE,
        "psc": IPTypes.PSC,
    }
    if normalized not in mapping:
        raise ValueError(
            "GCLOUD_SQL_IP_TYPE inválido. Usa: 'public', 'private' o 'psc'."
        )
    return mapping[normalized]


def _build_cloudsql_config(settings: Settings) -> CloudSQLConfig:
    missing: list[str] = []

    instance_connection_name = (
        settings.GCLOUD_SQL_INSTANCE_CONNECTION_NAME
        or settings.GCLOUD_POSTGRESSQL_INSTANCE_NAME_CONECTION
    )

    if not instance_connection_name:
        missing.append("GCLOUD_SQL_INSTANCE_CONNECTION_NAME")
    if not settings.GCLOUD_POSTGRESSQL_INSTANCE_USER:
        missing.append("GCLOUD_POSTGRESSQL_INSTANCE_USER")
    if not settings.GCLOUD_POSTGRES_DB:
        missing.append("GCLOUD_POSTGRES_DB")

    if missing:
        raise ValueError(
            "Faltan variables para Cloud SQL Connector: " + ", ".join(missing)
        )

    user = settings.GCLOUD_POSTGRESSQL_INSTANCE_USER
    database = settings.GCLOUD_POSTGRES_DB
    assert instance_connection_name is not None
    assert user is not None
    assert database is not None

    return CloudSQLConfig(
        instance_connection_name=instance_connection_name,
        user=user,
        password=settings.GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD,
        database=database,
        ip_type=_parse_ip_type(settings.GCLOUD_SQL_IP_TYPE),
    )


def create_cloudsql_engine(settings: Settings) -> sqlalchemy.Engine:
    """Crea un Engine de SQLAlchemy usando Cloud SQL Python Connector.

    Nota:
    - Usa el driver pg8000 (recomendado en los ejemplos oficiales).
    - El conector usa ADC (Application Default Credentials) para autenticación.

    Requisitos:
    - instalar `cloud-sql-python-connector[pg8000]`
        - credenciales ADC configuradas (p.ej.
            `gcloud auth application-default login`)
    """

    from google.cloud.sql.connector import Connector

    config = _build_cloudsql_config(settings)

    connector = Connector()

    def getconn():
        return connector.connect(
            config.instance_connection_name,
            "pg8000",
            user=config.user,
            password=config.password,
            db=config.database,
            ip_type=config.ip_type,
        )

    # SQLAlchemy requiere un URI, pero con `creator=` el host/user/pass
    # se ignoran.
    # Mantenerlo vacío evita duplicar secretos en strings.
    engine = sqlalchemy.create_engine(
        "postgresql+pg8000://",
        creator=getconn,
        pool_pre_ping=True,
    )

    return engine
