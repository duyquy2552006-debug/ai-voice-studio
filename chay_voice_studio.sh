#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"
export PYTHONUTF8=1

if [ -d "$SCRIPT_DIR/bin" ]; then
  export PATH="$SCRIPT_DIR/bin:$PATH"
fi

VENV_DIR=".venv_unix"
VENV_PY="$VENV_DIR/bin/python"

if [ -x "$VENV_PY" ]; then
  if ! "$VENV_PY" -c "import sys" >/dev/null 2>&1; then
    echo "[AI Voice Studio] $VENV_DIR khong hop le tren may nay, dang tao lai..."
    rm -rf "$VENV_DIR"
  fi
fi

if [ ! -x "$VENV_PY" ]; then
  BASE_PY=""
  for cand in python3 python; do
    if command -v "$cand" >/dev/null 2>&1; then
      if "$cand" -c "import sys, venv; sys.exit(0 if sys.version_info[0] >= 3 else 1)" >/dev/null 2>&1; then
        BASE_PY="$cand"
        break
      fi
    fi
  done

  if [ -z "$BASE_PY" ]; then
    echo "[LOI] Khong tim thay Python 3. Hay cai Python 3.10+ roi thu lai."
    exit 1
  fi

  echo "[AI Voice Studio] Dang tao moi truong $VENV_DIR bang $BASE_PY..."
  "$BASE_PY" -m venv "$VENV_DIR"
fi

if ! "$VENV_PY" -c "import fastapi, uvicorn, httpx" >/dev/null 2>&1; then
  echo "[AI Voice Studio] Dang cai dat cac thu vien..."
  "$VENV_PY" -m pip install --upgrade pip >/dev/null 2>&1 || true
  "$VENV_PY" -m pip install -r requirements.txt
fi

if ! command -v ffmpeg >/dev/null 2>&1; then
  echo "[CANH BAO] Chua tim thay ffmpeg (Mac: brew install ffmpeg | Ubuntu: sudo apt install ffmpeg)."
fi

# May chu cu dang doc giong tra phi hoac xuat video thi khong tat, chi mo trang (/api/health -> busy)
# 0 = dang ban, 1 = ranh hoac chua chay, 2 = qua gio khong tra loi
BAN=0
"$VENV_PY" - >/dev/null 2>&1 <<'PY' || BAN=$?
import json, sys, urllib.request as u
try:
    busy = json.load(u.build_opener(u.ProxyHandler({})).open("http://127.0.0.1:8765/api/health", timeout=15)).get("busy")
except Exception as exc:
    sys.exit(2 if isinstance(getattr(exc, "reason", exc), TimeoutError) else 1)
sys.exit(0 if busy else 1)
PY
if [ "$BAN" = 2 ]; then
  echo "[AI Voice Studio] May chu cu khong tra loi, khong biet co dang doc giong hoac xuat video khong."
  read -r -p "Khoi dong lai luc do la mat phan dang lam. Van khoi dong lai? (c/K) " TL || TL=""
  case "$TL" in c|C) ;; *) exit 0 ;; esac
fi
if [ "$BAN" = 0 ]; then
  echo "[AI Voice Studio] App dang doc giong hoac xuat video nen khong khoi dong lai, chi mo trang."
  echo "Xong viec do, chay lai file nay de app nhan ban moi."
  if command -v open >/dev/null 2>&1; then
    open "http://127.0.0.1:8765/video.html" >/dev/null 2>&1 || true
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "http://127.0.0.1:8765/video.html" >/dev/null 2>&1 || true
  fi
  exit 0
fi

pkill -f "uvicorn server:app.*8765" >/dev/null 2>&1 || true

(
  sleep 2
  if command -v open >/dev/null 2>&1; then
    open "http://127.0.0.1:8765/video.html" >/dev/null 2>&1 || true
  elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "http://127.0.0.1:8765/video.html" >/dev/null 2>&1 || true
  fi
) &

echo "[AI Voice Studio] Dang khoi dong tai http://127.0.0.1:8765 ..."
exec "$VENV_PY" -m uvicorn server:app --host 127.0.0.1 --port 8765
