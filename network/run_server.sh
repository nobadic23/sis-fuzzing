#!/bin/bash
# Pokrece tcp_server u petlji: nakon rusenja se sam ponovno digne, a rusenje ostaje u logu.
# Koristenje: ./run_server.sh [ime_binarke]   (zadano ./tcp_server)
cd "$(dirname "$0")" || exit 1
BIN="${1:-./tcp_server}"
LOG="server.log"
export ASAN_OPTIONS="abort_on_error=0:detect_leaks=0"

while true; do
    echo "$(date '+%F %T') [run_server] pokrecem $BIN" | tee -a "$LOG"
    "$BIN" >> "$LOG" 2>&1
    code=$?
    echo "$(date '+%F %T') [run_server] posluzitelj zavrsio, exit=$code (>128 = signal $((code-128)))" | tee -a "$LOG"
    sleep 0.5
done
