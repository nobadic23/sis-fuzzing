set -u

if [ $# -ne 1 ]; then
    echo "Koristenje: $0 <mapa_s_ulazima>"
    exit 1
fi

ULAZI="$(cd "$1" 2>/dev/null && pwd)"
if [ -z "$ULAZI" ]; then
    echo "Mapa $1 ne postoji"
    exit 1
fi

cd "$(dirname "$0")/../parser" || exit 1

rm -f *.gcda *.gcov
make -s parser_cli_gcov || exit 1

broj=0
for f in "$ULAZI"/*; do
    [ -f "$f" ] || continue
    { timeout 5 ./parser_cli_gcov "$f" > /dev/null 2>&1; } 2>/dev/null
    broj=$((broj + 1))
done

if [ "$broj" -eq 0 ]; then
    echo "U mapi $ULAZI nema datoteka"
    exit 1
fi

izvjestaj=$(gcov -n parser_cli_gcov-parser_buggy.gcda 2>/dev/null \
            | grep -A1 "File 'parser_buggy.c'" | grep "Lines executed")

postotak=$(echo "$izvjestaj" | sed -E 's/Lines executed:([0-9.]+)% of ([0-9]+)/\1/')
ukupno=$(echo "$izvjestaj" | sed -E 's/Lines executed:([0-9.]+)% of ([0-9]+)/\2/')

if [ -z "$postotak" ]; then
    echo "Nema podataka o pokrivenosti (jesu li se svi ulazi srusili?)"
    exit 1
fi

echo "Ulaza:        $broj"
echo "Linija koda:  $ukupno (parser_buggy.c)"
echo "Pokrivenost:  $postotak %"