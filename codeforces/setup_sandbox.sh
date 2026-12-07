#!/usr/bin/env bash
# Run once per machine, as root: pinned Python for running solutions + the unprivileged sandbox user.
#   - /opt/cfpy: CPython 3.12 (uv-managed build), world-readable, used for every Python program (official, brute, generator, model answers)
#   - g++ (gnu++20, fallback gnu++17) for official C++ editorial solutions
#   - user `cfsandbox` with no home directory and no login shell: every untrusted program runs as this user
set -euo pipefail
PYV="${CF_PY_VERSION:-3.12}"
if [ ! -x /opt/cfpy/bin/python3.12 ]; then
  command -v uv >/dev/null || { curl -LsSf https://astral.sh/uv/install.sh | sh; export PATH="$HOME/.local/bin:$PATH"; }
  uv python install "$PYV"
  SRC=$(readlink -f "$(dirname "$(dirname "$(readlink -f "$(uv python find "$PYV")")")")")
  cp -a "$SRC/." /opt/cfpy/
fi
[ -L /opt/cfpy ] && { echo "/opt/cfpy must be a real directory (sandbox user cannot follow links into /root)"; exit 1; }
/opt/cfpy/bin/python3.12 -c "import numpy" 2>/dev/null || { /opt/cfpy/bin/python3.12 -m ensurepip -q && /opt/cfpy/bin/python3.12 -m pip install -q numpy; }   # Codeforces allows numpy
chmod -R a+rX /opt/cfpy
command -v g++ >/dev/null || { apt-get update -qq && apt-get install -y -qq g++; }
id cfsandbox >/dev/null 2>&1 || useradd --no-create-home --shell /usr/sbin/nologin cfsandbox
echo "python: $(/opt/cfpy/bin/python3.12 --version)  g++: $(g++ -dumpfullversion)  sandbox uid: $(id -u cfsandbox)"
/opt/cfpy/bin/python3.12 -c "import sys; assert sys.version_info >= (3, 12)"
