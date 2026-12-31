#!/bin/bash
# Build nuflow.blend and render it on purah, then copy the .blend and the PNG files back.
#
#   render/render_purah.sh                       build, then render every view at full size
#   render/render_purah.sh --preview front rear  build, then render two half-size previews
#   render/render_purah.sh --no-build front      render from the .blend already on purah
#
# Run make.sh first. This script uses its files in meshes/.
# Everything on purah stays in /tmp/nuflow. A lock there allows one render at a time.
set -euo pipefail
cd "$(dirname "$0")/.."
HOST=purah
DEST=/tmp/nuflow/enclosure          # Blender saves this path in the .blend, so it is not a home folder
build=1 args=()
for a in "$@"; do
  if [ "$a" = --no-build ]; then build=; else args+=("$a"); fi
done

# The display must show the rows that docs/firmware.md defines.
python3 - <<'PY'
import pathlib, sys
sys.path.insert(0, ".")
sys.dont_write_bytecode = True
import params
text = pathlib.Path("../docs/firmware.md").read_text().splitlines()
rows = params.DISPLAY_TEXT
if not any(tuple(text[i:i + 2]) == rows and all(len(r) == 40 for r in rows) for i in range(len(text))):
    sys.exit(f"these display rows are not in docs/firmware.md: {rows}")
PY

ssh "$HOST" "mkdir -p $DEST/renders/preview"
rsync -a --delete --exclude __pycache__ --exclude textures render "$HOST:$DEST/"
rsync -a --delete meshes "$HOST:$DEST/"
rsync -aR vendor/gaggiaboard_v3.stl params.py measured.json "$HOST:$DEST/"
# awk keeps the useful lines of Blender's long log. pipefail keeps Blender's exit code.
run="set -eo pipefail; cd $DEST; exec 9>../render.lock; flock 9
blend() { HOME=/tmp/nuflow blender -b --factory-startup --python-exit-code 1 \"\$@\" 2>&1 | awk '/Error|error|Traceback|File \"|devices:|wrote|saved|unknown|no OptiX/ {print; fflush()}'; }"
if [ -n "$build" ]; then
  run+="
blend --python render/build_blend.py"
fi
run+="
(for i in {1..900}; do sleep 1; nvidia-smi --query-gpu=index,utilization.gpu --format=csv,noheader,nounits; done) >gpu.log 2>&1 &
watch=\$!
blend nuflow.blend --python render/render.py -- ${args[*]:-}
kill \$watch || true
awk -F, '\$2 > max[\$1] {max[\$1] = \$2} END {for (g in max) print \"gpu \" g \" peak use:\" max[g] \" %\"}' gpu.log"
ssh "$HOST" bash -s <<<"$run"
rsync -a "$HOST:$DEST/nuflow.blend" ./
mkdir -p renders
rsync -a "$HOST:$DEST/renders/" renders/
