#!/bin/sh
set -eu

/opt/keycloak/bin/kc.sh start-dev --import-realm &
KC_PID=$!

# In local dev some browser/proxy setups reach Keycloak as an external IP,
# so the default EXTERNAL SSL policy blocks both admin login and realm login.
until /opt/keycloak/bin/kcadm.sh config credentials \
  --server http://localhost:8080 \
  --realm master \
  --user "$KEYCLOAK_ADMIN" \
  --password "$KEYCLOAK_ADMIN_PASSWORD" >/dev/null 2>&1
do
  sleep 2
done

/opt/keycloak/bin/kcadm.sh update realms/master -s sslRequired=NONE >/dev/null
/opt/keycloak/bin/kcadm.sh update realms/reports-realm -s sslRequired=NONE >/dev/null || true

wait "$KC_PID"
