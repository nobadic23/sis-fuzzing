#!/usr/bin/env bash
# retest.sh - ponovno testiranje parsera nakon ispravka gresaka
#
# 1. kompajlira buggy i fixed verziju (s ASan-om)
# 2. pokrece funkcionalne testove nad fixed verzijom
# 3. kontrola: ulazi koji su rusili parser moraju srusiti buggy verziju
# 4. isti ulazi ne smiju srusiti fixed verziju
# Izlazni kod: 0 = sve proslo, 1 = nesto je palo

cd "$(dirname "$0")/.." || exit 1

FIXED="parser/parser_cli_fixed_asan"
BUGGY="parser/parser_cli_asan"
greske=0

export ASAN_OPTIONS="detect_leaks=0:exitcode=86"
shopt -s nullglob

ulazi=(
    results/evidence/*
    network/ulazi/crash_*
    results/afl_*/default/crashes/id:*
    generators/runs/*/crashes/*
)

# provjeri_ulaze <program> - pusti sve ulaze kroz program i prebroji rusenja
provjeri_ulaze() {
    local bin="$1"
    local f kod
    broj=0
    rusenja=0
    for f in "${ulazi[@]}"; do
        [ -f "$f" ] || continue
        timeout 5 "$bin" "$f" > /dev/null 2>&1
        kod=$?
        broj=$((broj + 1))
        if [ "$kod" -eq 86 ] || [ "$kod" -ge 124 ]; then
            rusenja=$((rusenja + 1))
            echo "  rusenje: $f (izlazni kod $kod)"
        fi
    done
}

echo "=== 1. Kompajliranje ==="
make -s -C parser parser_cli_asan parser_cli_fixed_asan || exit 1
echo "OK: $BUGGY, $FIXED"

echo
echo "=== 2. Funkcionalni testovi (fixed) ==="
if bash parser/test_basic.sh "$FIXED"; then
    echo "-> funkcionalni testovi: PROSLI"
else
    echo "-> funkcionalni testovi: PALI"
    greske=$((greske + 1))
fi

echo
echo "=== 3. Kontrola: ulazi na buggy verziji (moraju srusiti) ==="
provjeri_ulaze "$BUGGY"
echo "Testirano ulaza: $broj, rusenja: $rusenja"
if [ "$broj" -eq 0 ]; then
    echo "-> nema ulaza za testiranje"
    greske=$((greske + 1))
elif [ "$rusenja" -ne "$broj" ]; then
    echo "-> KONTROLA PALA: neki ulazi ne ruse buggy verziju"
    greske=$((greske + 1))
else
    echo "-> kontrola OK: svi ulazi ruse buggy verziju"
fi

echo
echo "=== 4. Isti ulazi na fixed verziji (ne smiju srusiti) ==="
provjeri_ulaze "$FIXED"
echo "Testirano ulaza: $broj, rusenja: $rusenja"
if [ "$rusenja" -gt 0 ]; then
    echo "-> rusenja: PALO"
    greske=$((greske + 1))
else
    echo "-> rusenja: NEMA"
fi

echo
echo "=== SAZETAK ==="
if [ "$greske" -eq 0 ]; then
    echo "SVE PROSLO: ispravak drzi"
    exit 0
else
    echo "PALO dijelova: $greske"
    exit 1
fi