#!/usr/bin/env bash
# Pull main and rebuild/restart the stack when something changed.
#   bash deploy/oracle/deploy.sh          # only if origin/main moved
#   bash deploy/oracle/deploy.sh --force  # rebuild regardless
set -euo pipefail

# Wrapped in a function so bash parses the whole script before git rewrites it.
main() {
  SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
  REPO_DIR="$(cd "$SCRIPT_DIR/../.." && pwd)"
  BRANCH="${DEPLOY_BRANCH:-main}"
  local FORCE="${1:-}"

  cd "$REPO_DIR"

  if [ ! -f "$SCRIPT_DIR/.env" ]; then
    echo "Missing $SCRIPT_DIR/.env (copy .env.example and fill it in)" >&2
    exit 1
  fi

  # Single-run lock so the timer never overlaps a manual deploy.
  exec 9>"/tmp/mallog24-deploy.lock"
  flock -n 9 || { echo "Another deploy is running"; exit 0; }

  git fetch --quiet origin "$BRANCH"
  LOCAL="$(git rev-parse HEAD)"
  REMOTE="$(git rev-parse "origin/$BRANCH")"

  if [ "$LOCAL" = "$REMOTE" ] && [ "$FORCE" != "--force" ]; then
    exit 0
  fi

  echo "$(date -Is) deploying ${REMOTE:0:7} (was ${LOCAL:0:7})"
  git merge --ff-only --quiet "origin/$BRANCH"

  cd "$SCRIPT_DIR"
  docker compose build --pull
  # Recreate api first; worker waits for api health via depends_on.
  docker compose up -d --remove-orphans
  docker image prune -f >/dev/null

  # Fail loudly if the API did not come back healthy.
  for _ in $(seq 1 30); do
    status="$(docker inspect -f '{{.State.Health.Status}}' "$(docker compose ps -q api)" 2>/dev/null || echo unknown)"
    if [ "$status" = "healthy" ]; then
      echo "$(date -Is) api healthy on ${REMOTE:0:7}"
      exit 0
    fi
    sleep 5
  done

  echo "$(date -Is) api did not become healthy; recent logs:" >&2
  docker compose logs --tail 80 api >&2
  exit 1
}

main "$@"
