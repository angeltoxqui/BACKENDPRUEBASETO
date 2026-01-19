import sys
import types
from io import BytesIO


from app.services.qr import generate_qr_image, upload_qr_to_storage


class _FakeBucket:
    def __init__(self):
        self.upload_called = False

    def upload(self, path, file, options):
        # storage3 should receive bytes for our normalization
        assert isinstance(file, (bytes, bytearray)), "expected bytes passed to upload"
        self.upload_called = True
        return {"message": "ok"}

    def get_public_url(self, path):
        return {"publicURL": f"https://fake.storage/{path}"}

    def create_signed_url(self, path, expires):
        return {"signedURL": f"https://fake.signed/{path}"}


class _FakeClient:
    def __init__(self, bucket):
        self.storage = types.SimpleNamespace(from_=lambda b: bucket)


def test_upload_accepts_bytesio(monkeypatch):
    # Provide required env vars
    monkeypatch.setenv("SUPABASE_URL", "https://example")
    monkeypatch.setenv("SUPABASE_SERVICE_ROLE_KEY", "fake-key")
    monkeypatch.setenv("QR_BUCKET", "tenant-qrs")

    # Prepare fake supabase module and client
    bucket = _FakeBucket()

    def _fake_create_client(url, key):
        return _FakeClient(bucket)

    fake_supabase = types.SimpleNamespace(create_client=_fake_create_client)
    monkeypatch.setitem(sys.modules, "supabase", fake_supabase)

    token = "unit-test-token"
    png_bytes = generate_qr_image(token)

    # Also support passing BytesIO
    png_buf = BytesIO(png_bytes)

    url = upload_qr_to_storage("000001", "emp-test", png_buf)
    assert url.startswith("https://fake.storage/")
    assert bucket.upload_called
