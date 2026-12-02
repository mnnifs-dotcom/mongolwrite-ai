#!/usr/bin/env bash
# Cheap Fly deploy: shared-cpu 512MB + auto-stop (idle ≈ $0).
# Do NOT use performance-* VMs.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

if [[ -z "${FLY_API_TOKEN:-}" ]]; then
  echo "FLY_API_TOKEN байхгүй."
  exit 1
fi

export PATH="${HOME}/.fly/bin:${PATH}"
if ! command -v flyctl >/dev/null 2>&1 && ! command -v fly >/dev/null 2>&1; then
  curl -fsSL https://fly.io/install.sh | sh
  export PATH="${HOME}/.fly/bin:${PATH}"
fi

FLY=(flyctl)
command -v flyctl >/dev/null 2>&1 || FLY=(fly)

"${FLY[@]}" auth whoami
"${FLY[@]}" deploy -a mongolwrite-ai --ha=false --yes
echo "Deploy OK → https://mongolwrite-ai.fly.dev/"
