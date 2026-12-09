#!/usr/bin/env bash
# Regenerates the FT-RL01 2D map (SVG) from its machine configuration (JSON)
# using the MachinesSVGMap tool published as @edt-edu/machines-svg-map.
# Requires access to the @edt-edu GitHub Packages registry (see README.adoc).
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p generated/img

npx --yes @edt-edu/machines-svg-map \
  resources/ft-rl01_machines_config.json \
  generated/img/ft-rl01_machines_config.svg
