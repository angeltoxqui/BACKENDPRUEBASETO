"""
TODO: Necesito verificar que tan necesario estes modulo

Test para validar la nueva estructura modular de los tests de autenticación.
"""

import subprocess
import sys
from pathlib import Path


# Test structure validation script
def test_modular_auth_structure():
    """Test that our new modular auth test structure works."""

    repo_root = Path(__file__).parent

    # Test only the auth unit tests to verify structure
    cmd = [
        sys.executable,
        "-m",
        "pytest",
        str(repo_root / "backend/tests/public/authentication/test_auth_unit.py"),
        "-v",
        "--tb=short",
    ]

    print(f"Running: {' '.join(cmd)}")
    print("-" * 50)

    result = subprocess.run(cmd, cwd=repo_root, capture_output=True, text=True)

    print("STDOUT:")
    print(result.stdout)
    print("\nSTDERR:")
    print(result.stderr)
    print(f"\nReturn code: {result.returncode}")

    return result.returncode == 0


if __name__ == "__main__":
    success = test_modular_auth_structure()
    sys.exit(0 if success else 1)
