#!/usr/bin/env bash
set -euo pipefail

tag="$1.0"
docker run --rm --entrypoint python3 \
  --mount "type=bind,src=$PWD,dst=/project,readonly" \
  "ghcr.io/home-assistant/home-assistant:$tag" /project/tests/h11_integration.py
