import os
from pathlib import Path
import pytest
import sys
import subprocess


@pytest.mark.integration
def test_create_tenant_script_smoke():
    """Prueba rápida para `scripts/create_tenant_schema.py`.

    Comportamiento:
    - Si `SB_LOCAL_URL_DB` (preferido) o `MASTER_DATABASE_URL` no está definido, la prueba se omite.
    - Si `RUN_CREATE_TENANT_SCRIPT=1` en el entorno, la prueba ejecutará el script contra la DB indicada
        (usar solo con la instancia local de Supabase/Postgres).

    Seguridad: la ejecución real del script es opt-in. Por defecto solo se verifica que el script existe.
    """
    # Priorizar los tests locales
    db_url = os.environ.get("SB_LOCAL_URL_DB") or os.environ.get("MASTER_DATABASE_URL")
    if not db_url:
        pytest.skip(
            "SB_LOCAL_URL_DB / MASTER_DATABASE_URL not set; skipping tenant creation smoke test"
        )

    repo_root = Path(__file__).resolve().parents[3]
    script = repo_root / "scripts" / "create_tenant_schema.py"
    assert script.exists(), f"Script not found: {script}"

    # Opt-in to actually run the script (dangerous by default)
    run_flag = os.environ.get("RUN_CREATE_TENANT_SCRIPT") == "1"
    if not run_flag:
        pytest.skip("RUN_CREATE_TENANT_SCRIPT not set to 1; skipping actual execution")

    # If opted-in, run the script with a high tenant id (developer chooses safe id)
    tenant_id = os.environ.get("TEST_TENANT_ID", "999999")
    proc = subprocess.run(
        [
            sys.executable,
            str(script),
            "--tenant-id",
            str(tenant_id),
            "--master-db-url",
            db_url,
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0, (
        f"Script failed: {proc.returncode}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    )
