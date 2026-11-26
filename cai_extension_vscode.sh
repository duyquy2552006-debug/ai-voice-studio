#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

if [ -x ".venv_unix/bin/python" ]; then
  .venv_unix/bin/python scripts/build_vsix.py
else
  python3 scripts/build_vsix.py
fi

if command -v code >/dev/null 2>&1; then
  code --install-extension ai-voice-studio-vscode.vsix --force
  echo "[HOAN TAT] Da cai Extension AI Voice Studio vao VS Code!"
else
  echo "Hay mo VS Code -> Ctrl/Cmd+Shift+P -> Extensions: Install from VSIX -> chon ai-voice-studio-vscode.vsix"
fi
