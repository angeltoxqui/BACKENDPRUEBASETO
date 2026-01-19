from __future__ import annotations

import atexit
import os
import sys
from pathlib import Path

import glob

import sqlalchemy

REPO_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = REPO_ROOT / "backend"


def _bootstrap_import_path() -> None:
    if str(BACKEND_DIR) not in sys.path:
        sys.path.insert(0, str(BACKEND_DIR))


def main() -> int:
    """Smoke test de Cloud SQL Python Connector.

    Usa Settings del backend para leer variables `GCLOUD_*` desde `.env`.

    Requisitos:
    - `GCLOUD_SQL_USE_CONNECTOR=true`
    - `GCLOUD_SQL_INSTANCE_CONNECTION_NAME=project:region:instance`
    - `GCLOUD_POSTGRESSQL_INSTANCE_USER=...`
    - `GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD=...` (si no usas IAM DB auth)
    - `GCLOUD_POSTGRES_DB=...`

    Nota:
    - Requiere ADC: `gcloud auth application-default login`
    """

    _bootstrap_import_path()

    try:
        from app.core.config import get_settings
        from app.utils.cloudsql import create_cloudsql_engine

        settings = get_settings()
        # --- ADC / Service Account handling ---
        # Prefer explicit GOOGLE_APPLICATION_CREDENTIALS if already set.
        # Else accept JSON content in GCLOUD_SERVICE_ACCOUNT_KEY_JSON.
        # Else try auto-detect a JSON file under credentials/cloud_sql/*.json.
        gac = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
        sa_key_json = os.environ.get("GCLOUD_SERVICE_ACCOUNT_KEY_JSON")
        sa_key_file = os.environ.get("GCLOUD_SERVICE_ACCOUNT_KEY_FILE")

        if not gac:
            if sa_key_file and Path(sa_key_file).exists():
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = sa_key_file
                print(
                    "Using service account key file from "
                    "GCLOUD_SERVICE_ACCOUNT_KEY_FILE"
                )
            elif sa_key_json:
                import tempfile

                tf = tempfile.NamedTemporaryFile(delete=False, suffix=".json")
                tf.write(sa_key_json.encode("utf-8"))
                tf.flush()
                tf.close()
                os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = tf.name

                def _cleanup_sa(path: str) -> None:
                    if os.path.exists(path):
                        os.remove(path)

                atexit.register(_cleanup_sa, tf.name)
                print(
                    "Using service account key from " "GCLOUD_SERVICE_ACCOUNT_KEY_JSON"
                )
            else:
                candidates = sorted(
                    glob.glob(str(REPO_ROOT / "credentials" / "cloud_sql" / "*.json"))
                )
                if candidates:
                    candidate0 = candidates[0]
                    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = candidate0
                    print(
                        "Using service account key auto-detected at "
                        f"credentials/cloud_sql/{Path(candidate0).name}"
                    )
                else:
                    sa_email = getattr(
                        settings,
                        "GCLOUD_POSTGRESSQL_INSTANCE_SERVICE_ACCOUNT",
                        None,
                    )
                    if sa_email:
                        print(
                            "Note: service account email present but no ADC "
                            "or key JSON found."
                        )
                        print(
                            "Set GOOGLE_APPLICATION_CREDENTIALS, "
                            "GCLOUD_SERVICE_ACCOUNT_KEY_FILE, "
                            "GCLOUD_SERVICE_ACCOUNT_KEY_JSON, or run "
                            "'gcloud auth application-default login'."
                        )

        # --- Print quick env summary for debugging ---
        required = [
            "GCLOUD_SQL_USE_CONNECTOR",
            "GCLOUD_POSTGRES_DB",
            "GCLOUD_POSTGRESSQL_INSTANCE_USER",
            "GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD",
        ]
        instance_name = (
            settings.GCLOUD_SQL_INSTANCE_CONNECTION_NAME
            or settings.GCLOUD_POSTGRESSQL_INSTANCE_NAME_CONECTION
        )
        found = 0
        total = len(required) + 1
        missing: list[str] = []
        for name in required:
            val = getattr(settings, name, None)
            ok = val is not None and (not isinstance(val, str) or val.strip() != "")
            if ok:
                found += 1
            else:
                missing.append(name)
        if instance_name:
            found += 1
        else:
            missing.append(
                "GCLOUD_SQL_INSTANCE_CONNECTION_NAME "
                "(or GCLOUD_POSTGRESSQL_INSTANCE_NAME_CONECTION)"
            )

        print(f"CLOUDSQL ENV FOUND: {found}/{total}")
        print("CLOUDSQL ENV VALUES:")
        print(f"- GCLOUD_SQL_USE_CONNECTOR={settings.GCLOUD_SQL_USE_CONNECTOR}")
        print(f"- GCLOUD_SQL_IP_TYPE={settings.GCLOUD_SQL_IP_TYPE}")
        print(f"- GCLOUD_POSTGRES_DB=" f"{settings.GCLOUD_POSTGRES_DB or '<missing>'}")
        print(
            "- GCLOUD_POSTGRESSQL_INSTANCE_USER="
            f"{settings.GCLOUD_POSTGRESSQL_INSTANCE_USER or '<missing>'}"
        )
        pw_set = "<missing>"
        if settings.GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD:
            pw_set = "<set>"
        print("- GCLOUD_POSTGRESSQL_INSTANCE_PASSWORD=" f"{pw_set}")
        print(f"- INSTANCE_CONNECTION_NAME={instance_name or '<missing>'}")
        if missing:
            print("CLOUDSQL ENV MISSING:")
            for name in missing:
                print(f"- {name}")

        if not settings.GCLOUD_SQL_USE_CONNECTOR:
            print("CLOUDSQL CHECK FAIL: GCLOUD_SQL_USE_CONNECTOR=false")
            return 2

        engine = create_cloudsql_engine(settings)
        with engine.connect() as conn:
            value = conn.execute(sqlalchemy.text("SELECT 1")).scalar_one()
        engine.dispose()

        print(f"CLOUDSQL CHECK OK: SELECT 1 -> {value}")
        return 0
    except Exception as exc:
        print("CLOUDSQL CHECK FAIL")
        print(exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
