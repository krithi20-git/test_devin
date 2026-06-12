#!/usr/bin/env bash
# Run the Boomi verification collection with Newman.
# Usage:
#   ./run_newman.sh [path/to/environment.json]
# Secrets can be passed via --env-var to avoid committing them, e.g.:
#   newman run ... --env-var "boomi_password=$BOOMI_PASSWORD"
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
COLLECTION="$HERE/Boomi_Verification.postman_collection.json"
ENVFILE="${1:-$HERE/Boomi_Verification.postman_environment.json}"

if ! command -v newman >/dev/null 2>&1; then
  echo "newman not found. Install: npm install -g newman newman-reporter-htmlextra" >&2
  exit 127
fi

newman run "$COLLECTION" \
  -e "$ENVFILE" \
  --env-var "boomi_user=${BOOMI_USER:-}" \
  --env-var "boomi_password=${BOOMI_PASSWORD:-}" \
  --env-var "boomi_account=${BOOMI_ACCOUNT:-}" \
  --env-var "internal_api_key=${GATEWAY_INTERNAL_API_KEY:-}" \
  --env-var "external_api_key=${GATEWAY_EXTERNAL_API_KEY:-}" \
  --reporters cli,htmlextra \
  --reporter-htmlextra-export "$HERE/newman-report.html"
