#!/usr/bin/env bash
set -euo pipefail

# Provision an isolated standalone Suryasakti Solar Frappe v16 bench + site on a client server.
# Usage:
#   ./deploy/install_client_server.sh <site_name> [bench_dir]
# Example:
#   ./deploy/install_client_server.sh erp.clientsolar.com /opt/frappe/suryasakti-bench

SITE_NAME="${1:?Usage: $0 <site_name> [bench_dir]}"
BENCH_DIR="${2:-$HOME/suryasakti-bench}"
FRAPPE_BRANCH="${FRAPPE_BRANCH:-version-16}"
SURYASAKTI_REPO="${SURYASAKTI_REPO:-https://github.com/ishapragyan/suryashaktisolar.git}"
SURYASAKTI_BRANCH="${SURYASAKTI_BRANCH:-version-16}"

if ! command -v bench >/dev/null 2>&1; then
  echo "Error: 'bench' CLI is not installed. Install frappe-bench and system prerequisites first (see deploy/SERVER_SETUP.md)." >&2
  exit 1
fi

if [ ! -d "$BENCH_DIR" ]; then
  echo "==> Initializing Frappe bench ($FRAPPE_BRANCH) at $BENCH_DIR"
  bench init --frappe-branch "$FRAPPE_BRANCH" "$BENCH_DIR"
fi

cd "$BENCH_DIR"

if [ ! -d "apps/erpnext" ]; then
  echo "==> Fetching ERPNext ($FRAPPE_BRANCH)"
  bench get-app --branch "$FRAPPE_BRANCH" erpnext
fi

if [ ! -d "apps/india_compliance" ]; then
  echo "==> Fetching India Compliance ($FRAPPE_BRANCH)"
  bench get-app --branch "$FRAPPE_BRANCH" https://github.com/resilient-tech/india-compliance.git
fi

if [ ! -d "apps/suryasakti_solar" ]; then
  echo "==> Fetching Suryasakti Solar ($SURYASAKTI_BRANCH)"
  bench get-app --branch "$SURYASAKTI_BRANCH" "$SURYASAKTI_REPO"
fi

if [ ! -d "sites/$SITE_NAME" ]; then
  echo "==> Creating isolated site: $SITE_NAME"
  NEW_SITE_ARGS=()
  if [ -n "${DB_ROOT_PASSWORD:-}" ]; then
    NEW_SITE_ARGS+=(--db-root-password "$DB_ROOT_PASSWORD")
  fi
  if [ -n "${ADMIN_PASSWORD:-}" ]; then
    NEW_SITE_ARGS+=(--admin-password "$ADMIN_PASSWORD")
  fi
  bench new-site "$SITE_NAME" "${NEW_SITE_ARGS[@]}"
fi

echo "==> Installing apps on $SITE_NAME"
bench --site "$SITE_NAME" install-app erpnext || true
bench --site "$SITE_NAME" install-app india_compliance || true
bench --site "$SITE_NAME" install-app suryasakti_solar || true
bench --site "$SITE_NAME" migrate

echo "==> Building Suryasakti Solar frontend bundles"
bench build --app suryasakti_solar
bench --site "$SITE_NAME" clear-cache

echo ""
echo "Standalone site '$SITE_NAME' is ready!"
echo "Next steps:"
echo "  1. Open http://<server-ip>:8000 (or configure Nginx/Supervisor via 'sudo bench setup production <user>')."
echo "  2. Complete the ERPNext Setup Wizard for this client's own Company."
echo "  3. Optional demo data: bench --site $SITE_NAME execute suryasakti_solar.setup.demo_data.seed_demo_data"
echo "  4. Run verification tests: bench --site $SITE_NAME run-tests --app suryasakti_solar"
