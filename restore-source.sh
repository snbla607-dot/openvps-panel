#!/usr/bin/env bash
set -Eeuo pipefail

ROOT="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
SOURCE_COMMIT="b4d91cc282b914e8a6d1dcd2038a7409d14aba0b"
TMP_DIR="$(mktemp -d)"
trap 'rm -rf "${TMP_DIR}"' EXIT

if ! command -v git >/dev/null 2>&1 || ! command -v python3 >/dev/null 2>&1; then
  echo "ERROR: git and python3 are required." >&2
  exit 1
fi

if [[ -f "${ROOT}/app/main.py" && -f "${ROOT}/node/agent.py" ]]; then
  echo "Panel and node source files are already present; nothing to restore."
  exit 0
fi

echo "Recovering app/ and node/ from the original source archive in Git history..."
git -C "${ROOT}" show "${SOURCE_COMMIT}:openvps-panel-v0.2.0.zip" > "${TMP_DIR}/source.zip"

python3 - "${TMP_DIR}/source.zip" "${ROOT}" <<'PY'
import pathlib
import sys
import zipfile

archive = pathlib.Path(sys.argv[1])
root = pathlib.Path(sys.argv[2]).resolve()
allowed = ("openvps-panel/app/", "openvps-panel/node/")

with zipfile.ZipFile(archive) as zf:
    for info in zf.infolist():
        name = info.filename
        if not name.startswith(allowed):
            continue
        relative = pathlib.PurePosixPath(name).relative_to("openvps-panel")
        if "__pycache__" in relative.parts or relative.suffix == ".pyc":
            continue
        target = (root / pathlib.Path(*relative.parts)).resolve()
        if root not in target.parents and target != root:
            raise SystemExit(f"Refusing unsafe archive path: {name}")
        if info.is_dir():
            target.mkdir(parents=True, exist_ok=True)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(zf.read(info))

required = (root / "app/main.py", root / "app/db.py",
            root / "app/static/index.html", root / "node/agent.py")
missing = [str(p.relative_to(root)) for p in required if not p.is_file()]
if missing:
    raise SystemExit("Archive recovery incomplete; missing: " + ", ".join(missing))
print("Source restored successfully.")
PY
