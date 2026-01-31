#!/usr/bin/env python3
"""Probe Supabase using credentials from .env in repo root.
This script DOES NOT print secrets. It prints status summaries and safe metadata.
"""

# TODO: Revisar y refactor este script para que use supabase-py si es posible.
import os
import json
from urllib import request, error

ENV_PATH = os.path.join(os.path.dirname(__file__), "..", ".env")


def load_env(path):
    vals = {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    k, v = line.split("=", 1)
                    k = k.strip()
                    v = v.strip().strip('"')
                    vals[k] = v
    except FileNotFoundError:
        print(f".env file not found at {path}")
    return vals


def safe_print_json_summary(j):
    if isinstance(j, list):
        print(f"Response is a list with {len(j)} items.")
        if len(j) > 0 and isinstance(j[0], dict):
            keys = list(j[0].keys())
            print(f"First item keys: {keys[:10]}")
    elif isinstance(j, dict):
        keys = list(j.keys())
        print(f"Response is an object with keys: {keys[:20]}")
    else:
        print(f"Response type: {type(j)}")


if __name__ == "__main__":
    env = load_env(ENV_PATH)
    SUPABASE_URL = env.get("SUPABASE_URL")
    JWKS_URL = env.get("SUPABASE_JWKS_URL")
    SERVICE_ROLE = env.get("SUPABASE_SERVICE_ROLE_KEY")

    if not SUPABASE_URL:
        print("SUPABASE_URL not found in .env; aborting.")
        raise SystemExit(1)

    print("Loaded SUPABASE_URL from .env (not printing value).")

    # 1) Fetch JWKS
    if JWKS_URL:
        print("\n1) Fetching JWKS...")
        try:
            with request.urlopen(JWKS_URL, timeout=10) as r:
                raw = r.read()
                js = json.loads(raw)
                keys = js.get("keys") if isinstance(js, dict) else None
                if keys is not None:
                    print(f"JWKS fetched: {len(keys)} keys present.")
                else:
                    print(
                        'JWKS fetched but "keys" key not present; printing top-level keys: '
                        + ",".join(list(js.keys()))
                    )
        except Exception as e:
            print("Failed to fetch JWKS:", str(e))
    else:
        print("SUPABASE_JWKS_URL not set in .env; skipping JWKS check.")

    # 2) Call /rest/v1/tenants via service role
    print("\n2) Calling /rest/v1/tenants via REST with service role (server-side)...")
    if not SERVICE_ROLE:
        print(
            "SUPABASE_SERVICE_ROLE_KEY not found in .env; cannot call REST endpoint with admin privileges."
        )
    else:
        tenants_url = SUPABASE_URL.rstrip("/") + "/rest/v1/tenants?select=*"
        req = request.Request(tenants_url, method="GET")
        # Add headers required by Supabase
        req.add_header("apikey", SERVICE_ROLE)
        req.add_header("Authorization", f"Bearer {SERVICE_ROLE}")
        req.add_header("Accept", "application/json")
        try:
            with request.urlopen(req, timeout=15) as r:
                raw = r.read()
                try:
                    js = json.loads(raw)
                    safe_print_json_summary(js)
                except Exception:
                    print("Received non-JSON or could not parse JSON. Len:", len(raw))
        except error.HTTPError as he:
            print(f"HTTP Error: {he.code} {he.reason}")
            try:
                body = he.read().decode("utf-8")
                print("Error body (truncated):", body[:800])
            except Exception:
                pass
        except Exception as e:
            print("Request failed:", str(e))

    print(
        "\nProbe complete. Recommendations will be shown in the calling assistant message."
    )
