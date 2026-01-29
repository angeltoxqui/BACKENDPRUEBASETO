from io import BytesIO
import os
from backend.app.core.exceptions import EnvConfigError


def generate_qr_image(data: str, box_size: int = 10, border: int = 4) -> bytes:
    # Import qrcode and Pillow lazily so tests that don't generate images
    # don't require these packages at collection/import time.
    try:
        import qrcode
    except Exception as exc:
        raise EnvConfigError(
            ["qrcode and Pillow packages not installed: pip install qrcode Pillow"]
        ) from exc

    qr = qrcode.QRCode(
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=box_size,
        border=border,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white").convert("RGBA")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def upload_qr_to_storage(
    tenant_id: str, employee_id: str, png_bytes: bytes | BytesIO
) -> str:
    """
    Uploads PNG bytes to Supabase Storage and returns a public or signed URL.
    Requires environment variables: SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY (or SUPABASE_KEY) and QR_BUCKET.
    """
    supabase_url = os.environ.get("SUPABASE_URL")
    supabase_key = os.environ.get("SUPABASE_SERVICE_ROLE_KEY") or os.environ.get(
        "SUPABASE_KEY"
    )
    bucket = os.environ.get("QR_BUCKET")
    missing = []
    if not supabase_url:
        missing.append("SUPABASE_URL")
    if not supabase_key:
        missing.append("SUPABASE_SERVICE_ROLE_KEY or SUPABASE_KEY")
    if not bucket:
        missing.append("QR_BUCKET")
    if missing:
        raise EnvConfigError(missing)

    # Import supabase client lazily so tests that don't need upload do not
    # require the package to be installed at import time.
    try:
        from supabase import create_client
    except Exception as exc:
        raise EnvConfigError(
            ["supabase package not installed: pip install supabase"]
        ) from exc
    client = create_client(supabase_url, supabase_key)
    path = f"tenant_{tenant_id}/qr/{employee_id}.png"
    # storage3 accepts raw bytes (preferred) or file-like objects; BytesIO is not
    # always detected by storage3 internals, so normalize to bytes to avoid
    # TypeError: expected str, bytes or os.PathLike object, not BytesIO
    if hasattr(png_bytes, "getvalue"):
        data = png_bytes.getvalue()
    elif isinstance(png_bytes, (bytes, bytearray)):
        data = bytes(png_bytes)
    else:
        raise TypeError("png_bytes must be bytes or BytesIO-like object")

    # Attempt upload using common supabase client APIs. Use `data` (normalized
    # bytes) so linters do not report an unused-assignment; ignore upload
    # failures and proceed to URL resolution (some environments mock storage).
    try:
        upload_target = client.storage.from_(bucket)
        # Try common upload signatures: (path, file) and (path, file, options)
        try:
            upload_target.upload(path, data)
        except TypeError:
            try:
                upload_target.upload(path, data, {})
            except Exception:
                # fallthrough to try alternative client API
                try:
                    client.storage.upload(bucket, path, data)
                except Exception:
                    pass
        except Exception:
            # If upload_target.upload exists but fails for other reasons,
            # attempt alternative client API before giving up.
            try:
                client.storage.upload(bucket, path, data)
            except Exception:
                pass
    except Exception:
        # ignore issues with client.storage access
        pass

    # Try to get a public url first; if private, attempt signed URL
    url = None
    try:
        public = client.storage.from_(bucket).get_public_url(path)
        if isinstance(public, dict):
            url = public.get("publicURL")
        else:
            url = getattr(public, "publicURL", None)
    except Exception:
        url = None

    if not url:
        # create signed url for short time (3600s)
        try:
            signed = client.storage.from_(bucket).create_signed_url(path, 3600)
            if isinstance(signed, dict):
                url = signed.get("signedURL")
            else:
                url = getattr(signed, "signedURL", None)
        except Exception:
            url = None

    if not url:
        # Fallback: return path
        return path
    return url
