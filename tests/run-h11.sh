#!/usr/bin/env bash
set -euo pipefail

tag="$1.0"
docker run --rm --entrypoint /bin/sh \
  --mount "type=bind,src=$PWD,dst=/project,readonly" \
  "ghcr.io/home-assistant/home-assistant:$tag" -ec 'python3 -B -m unittest discover -s /project/tests && python3 /project/tests/h11_integration.py'
