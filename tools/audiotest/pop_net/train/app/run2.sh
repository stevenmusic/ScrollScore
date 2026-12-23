#!/bin/bash
# run2.sh list variants.json [procs] : removes the old dumps of these labels first, so stale results can never be scored
N=${3:-2}; for l in $(python3 -c "import json,sys;print(*json.load(open(sys.argv[1])))" $2); do rm -rf "nn/$l"; done
P=(); for ((k=0;k<N;k++)); do node dump_nn.mjs $1 $2 $k/$N > d_$k.log 2>&1 & P+=($!); done; wait "${P[@]}"; grep -h "ERR\|timeout\|Error" d_?.log | head; for l in $(python3 -c "import json,sys;print(*json.load(open(sys.argv[1])))" $2); do echo $l $(ls nn/$l | wc -l); done
