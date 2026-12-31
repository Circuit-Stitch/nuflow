#!/bin/bash
# Build and check the whole enclosure.
#
#   ./make.sh           layout checks, unit tests, model, templates, model checks
#   ./make.sh --quick   the same without the unit tests and the per-module files
#   ./make.sh --color   also color nuflow.FCStd. This step runs on purah
#   ./make.sh --render  also build nuflow.blend and render every view. This step runs on purah
#
# FC names the freecadcmd program. NUFLOW_OUT and NUFLOW_MEASURED work as in params.py.
# The script stops at the first failure. No window opens.
# Blender never runs on this computer. render/render_purah.sh renders single views and previews.
set -euo pipefail
cd "$(dirname "$0")"
FC=${FC:-/Applications/FreeCAD.app/Contents/Resources/bin/freecadcmd}
OUT=${NUFLOW_OUT:-$PWD}
quick= color= render=
for a in "$@"; do
  case $a in
    --quick) quick=1 ;;
    --color) color=1 ;;
    --render) render=1 ;;
    *) echo "unknown option $a" >&2; exit 2 ;;
  esac
done

echo "== layout checks"
python3 params.py > "$OUT/.layout.tmp" || { grep -v '^PASS' "$OUT/.layout.tmp"; rm "$OUT/.layout.tmp"; exit 1; }
grep -v '^PASS' "$OUT/.layout.tmp" || true
rm "$OUT/.layout.tmp"
if [ -z "$quick" ]; then
  for t in test_lib test_oven test_bay test_front_panel test_internals test_warning_plate; do
    echo "== $t"
    "$FC" "$t.py"
  done
  echo "== modules"
  "$FC" build_all.py
fi
echo "== assembly"
"$FC" assembly.py
python3 template.py
echo "== model checks"
"$FC" check.py
if [ -n "$color" ]; then
  echo "== colors, on purah"
  dest=circuits_build/nuflow/color
  ssh purah "mkdir -p $dest"
  inputs=(params.py color_model.py)
  if [ -f "${NUFLOW_MEASURED:-measured.json}" ]; then
    cp "${NUFLOW_MEASURED:-measured.json}" "$OUT/.measured.tmp"
    rsync -a "$OUT/.measured.tmp" "purah:$dest/measured.json"
    rm "$OUT/.measured.tmp"
  fi
  rsync -a "${inputs[@]}" "$OUT/nuflow.FCStd" "purah:$dest/"
  ssh purah "cd $dest && FREECAD_QT_QPA_PLATFORM=offscreen ~/circuits_build/fc color_model.py"
  rsync -a "purah:$dest/nuflow.FCStd" "$OUT/"
fi
if [ -n "$render" ]; then
  echo "== renders, on purah"
  if [ "$OUT" != "$PWD" ]; then
    echo "--render uses meshes/ in this folder. Unset NUFLOW_OUT" >&2
    exit 2
  fi
  render/render_purah.sh
fi
echo "== values to measure"
python3 measure_list.py
