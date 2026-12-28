#!/usr/bin/env bash
set -euo pipefail

if command -v cargo >/dev/null 2>&1; then
  cargo build --release --manifest-path rust/Cargo.toml
fi

python3 -m pip install --no-build-isolation --no-deps -e .
pause-effect sample --json >/dev/null
echo "pause-effect v2.0.0 installed successfully."
