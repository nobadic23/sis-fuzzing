#!/bin/bash

for d in results/afl_20261211_*/default; do
	grep -q 'run_time *: *1800' "$d/fuzzer_stats" || continue
	echo "=== $d ==="
	for f in "$d"/crashes/id:*; do
		[ -f "$f" ] || continue
		echo "$f"
		parser/parser_cli_afl "$f" 2>&1 | grep -m1 'SUMMARY:'
		done
	done
