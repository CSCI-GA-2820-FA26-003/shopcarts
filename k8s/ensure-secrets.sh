#!/usr/bin/env bash
set -euo pipefail

context=${1:?Kubernetes context is required}
namespace=${2:?Kubernetes namespace is required}
kubectl_cmd=(kubectl --context "$context" --namespace "$namespace")

# A missing Secret produces empty output. Other kubectl errors stop deployment.
pg_state=$("${kubectl_cmd[@]}" get secret postgres-credentials \
  --ignore-not-found \
  -o go-template='{{if index .data "password"}}ready{{else}}incomplete{{end}}')

app_state=$("${kubectl_cmd[@]}" get secret shopcarts-db-connection \
  --ignore-not-found \
  -o go-template='{{if index .data "DATABASE_URI"}}ready{{else}}incomplete{{end}}')

if [[ "$pg_state" == ready && "$app_state" == ready ]]; then
  echo "Reusing existing database Secrets in $namespace."
  exit 0
fi

if [[ -n "$pg_state" || -n "$app_state" ]]; then
  echo "Database credentials are incomplete in $namespace:" >&2
  echo "  postgres-credentials/password: ${pg_state:-missing}" >&2
  echo "  shopcarts-db-connection/DATABASE_URI: ${app_state:-missing}" >&2
  echo "Restore the missing credential using the existing database password." >&2
  exit 1
fi

# The PostgreSQL StatefulSet stores its data in this PVC.
pg_volume=$("${kubectl_cmd[@]}" get pvc postgres-data-postgres-0 \
  --ignore-not-found -o name)

if [[ -n "$pg_volume" ]]; then
  echo "Found $pg_volume in $namespace, but both database Secrets are missing." >&2
  echo "Restore the original database credentials before deploying." >&2
  exit 1
fi

db_password=$(python3 -c 'import secrets; print(secrets.token_hex(32))')
db_uri="postgresql+psycopg://postgres:${db_password}@postgres:5432/shopcarts"

printf '%s' "$db_password" |
  "${kubectl_cmd[@]}" create secret generic postgres-credentials \
    --from-file=password=/dev/stdin

printf '%s' "$db_uri" |
  "${kubectl_cmd[@]}" create secret generic shopcarts-db-connection \
    --from-file=DATABASE_URI=/dev/stdin
