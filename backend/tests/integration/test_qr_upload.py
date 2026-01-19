import os
import uuid
import pytest
import requests

from app.services.qr import generate_qr_image, upload_qr_to_storage


@pytest.mark.integration
def test_qr_upload_to_bucket_and_get_url():
    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get(
        "SUPABASE_KEY"
    )
    bucket = os.environ.get("QR_BUCKET")
    if not (supabase_url and supabase_key and bucket):
        pytest.skip(
            "SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_KEY) and QR_BUCKET must be set to run this integration test"
        )

    tenant_id = os.environ.get("TEST_TENANT_ID", "000001")
    employee_id = f"test-{uuid.uuid4().hex[:8]}"
    token = f"test-token-{uuid.uuid4().hex}"

    png = generate_qr_image(token)
    url = upload_qr_to_storage(tenant_id, employee_id, png)

    assert url, "upload did not return a URL or path"

    # Try to GET the URL if it's an http(s) URL
    if url.startswith("http"):
        resp = requests.get(url, timeout=15)
        assert resp.status_code == 200

    # Note: we intentionally do NOT delete the uploaded file — test leaves QR in bucket as requested.
