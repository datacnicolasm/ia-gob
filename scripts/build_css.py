"""Compila `static/app.css` con el binario autónomo de Tailwind, sin Node.js ni npm.

Uso: `python scripts/build_css.py [--watch]`
"""

from __future__ import annotations

import hashlib
import platform
import subprocess
import sys
import urllib.request
from pathlib import Path

TAILWIND_VERSION = "3.4.17"
RELEASE_URL = f"https://github.com/tailwindlabs/tailwindcss/releases/download/v{TAILWIND_VERSION}"
CHECKSUMS: dict[str, str] = {
    "linux-arm64": "69b1378b8133192d7d2feb12a116fa12d035594f58db3eff215879e4ad8cf39b",
    "linux-x64": "7d24f7fa191d2193b78cd5f5a42a6093e14409521908529f42d80b11fde1f1d4",
    "macos-arm64": "a1d0c7985759accca0bf12e51ac1dcbf0f6cf2fffb62e6e0f62d091c477a10a3",
    "macos-x64": "6cbdad74be776c087ffa5e9a057512c54898f9fe8828d3362212dfe32fc933a3",
    "windows-arm64.exe": "76f516476784c00f1562160b5758e3d8f0e6c48957efb26b5b50fbdfd76aa382",
    "windows-x64.exe": "67f1c5e3f5a03406a7bf5badf5ada09b79f3ae78ec43450c15f7e983068da346",
}

ROOT = Path(__file__).resolve().parent.parent
TOOLS_DIR = ROOT / ".tools"


def get_target() -> str:
    """Devuelve el sufijo del binario para este sistema operativo y procesador."""
    system = {"Darwin": "macos"}.get(platform.system(), platform.system().lower())
    arch = "arm64" if platform.machine().lower() in {"arm64", "aarch64"} else "x64"
    target = f"{system}-{arch}" + (".exe" if system == "windows" else "")
    if target not in CHECKSUMS:
        raise SystemExit(f"No hay binario de Tailwind para {target}.")
    return target


def ensure_binary() -> Path:
    """Descarga el binario la primera vez y verifica su checksum."""
    target = get_target()
    binary = TOOLS_DIR / f"tailwindcss-{TAILWIND_VERSION}-{target}"
    if binary.exists():
        return binary
    print(f"Descargando Tailwind {TAILWIND_VERSION} ({target})...")
    try:
        with urllib.request.urlopen(f"{RELEASE_URL}/tailwindcss-{target}", timeout=120) as response:
            content = response.read()
    except OSError as exc:
        raise SystemExit(f"No se pudo descargar Tailwind: {exc}") from exc
    if hashlib.sha256(content).hexdigest() != CHECKSUMS[target]:
        raise SystemExit("El checksum de Tailwind no coincide; no se usará la descarga.")
    TOOLS_DIR.mkdir(exist_ok=True)
    binary.write_bytes(content)
    binary.chmod(0o755)
    return binary


def main() -> int:
    """Genera el CSS y devuelve el código de salida de Tailwind."""
    command = [
        str(ensure_binary()),
        "--config", str(ROOT / "styles" / "tailwind.config.js"),
        "--input", str(ROOT / "styles" / "app.css"),
        "--output", str(ROOT / "static" / "app.css"),
        "--minify",
        *sys.argv[1:],
    ]
    return subprocess.run(command, cwd=ROOT, check=False).returncode


if __name__ == "__main__":
    raise SystemExit(main())
