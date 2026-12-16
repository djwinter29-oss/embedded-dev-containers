#!/usr/bin/env bash
set -euo pipefail

skopeo copy --format oci \
  --dest-authfile "${DOCKER_CONFIG:-$HOME/.docker}/config.json" \
  "docker-daemon:$1" "docker://$2"
