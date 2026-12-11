#!/usr/bin/env bash
set -euo pipefail

SEEDS="${1:-afl/seeds_good}"
DURATION="${2:-60}"
OUTPUT="results/afl_$(date +%Y%m%d_%H%M%S)"
TARGET="${3:-parser/parser_cli_afl}"

if [ ! -f parser/parser_buggy.c ]; then
	echo "Parser nije spreman"
	exit 1
fi

if [ ! -d "$SEEDS" ]; then
	echo "Mapa sa seeds ne psotoji"
	exit 1
fi

AFL_USE_ASAN=1 make -B -C parser afl


mkdir -p "$OUTPUT"

echo "=== ALF++ FUZZING ==="
echo "Seedovi: $SEEDS"
echo "Trajanje: $DURATION"
echo "Rezultati: $OUTPUT"

if [ ! -x "$TARGET" ]; then
	echo "Izvrsni program nije spreman"
	exit 1
fi

echo "POkrecem AFL++ "
if [ "${4:-}" = "dict" ]; then  
	afl-fuzz -i "$SEEDS" -o "$OUTPUT" -x afl/dictionary.txt -V "$DURATION" -- "$TARGET" @@
else 
	afl-fuzz -i "$SEEDS" -o "$OUTPUT" -V "$DURATION" -- "$TARGET" @@
fi
