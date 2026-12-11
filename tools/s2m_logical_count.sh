#!/bin/bash
# usage: lcount.sh MAP_UNDER_DOCUMENTS "state1,state2" ...  prints the Objects collected counts for each state (one editor session per call)
cd ~/git/personal/settler2-10y-mapgenerator
python3 tools/s2m_wine.py stop >/dev/null 2>&1; sleep 1
MAPREL="$1"; shift
M='C:\users\'$USER'\My Documents\'"$MAPREL"
steps=(waitmain:90 cmd:32843 sleep:2)
for i in 1 2 3 4 5; do steps+=("lbsel:Logical+Editor:GridState" "click:Remove"); done
for st in "$@"; do
  steps+=("click:Add..." sleep:2 "lbsel:Select+Object:GridState" "click:OK" sleep:2)
  IFS=',' read -ra S <<< "$st"
  for s in "${S[@]}"; do steps+=("check:${s// /+}:1"); done
  steps+=("idok:Window" sleep:1 "lb:Logical+Editor" "click:Collect" sleep:3 "echo:COUNT $st")
  steps+=(dump "click:Remove" sleep:1)
done
timeout 300 python3 tools/s2m_wine.py drive --warmup 10 --dtimeout 250 --desktop 1280x800 --out /tmp/lcount_run --editor-arg "$M" -- steps "${steps[@]}" 2>&1
python3 tools/s2m_wine.py stop >/dev/null 2>&1
