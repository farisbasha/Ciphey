#!/bin/bash
# On the runner: master's binaries are in $PWD, the branch's come from another run's artifact.
for _ in $(seq 60); do
  gh run download "$(cat "$TMPD/other_run")" -R bee-san/Ciphey -n ciphey -D other && break
  sleep 20
done
chmod 755 other/* ciphey-*; ls -la other
A=$PWD/ciphey-$(cat tmp/name); B=$PWD/$(ls other/ciphey-branch* | grep -v mcp)
AM=$PWD/ciphey-mcp-$(cat tmp/name); BM=$PWD/$(ls other/ciphey-mcp-*)
O=$PWD/out
cd "$TMPD" || exit 1
python3 several_eval.py "$O/several.json" "$AM" "$BM" forms60.json none.json 2>&1 | tee "$O/several.txt"
for x in none pairs; do
  for s in A B; do
    python3 ciphey_search_ab.py $x.json "$O/$x-$s.json" "${!s}" 2>&1 | tee "$O/$x-$s.txt" | tail -15
  done
done
python3 "$CLONE/benches/e2e/run.py" --category no_answer --check "master=$A" "pr=$B" 2>&1 | tee "$O/no_answer.txt" | tail -40
true
