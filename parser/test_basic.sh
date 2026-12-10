BIN="${1:-./parser_cli_fixed_asan}"

if [ ! -x "$BIN" ]; then
    echo "Program $BIN ne postoji. Prvo pokreni: make"
    exit 1
fi

export ASAN_OPTIONS="detect_leaks=0:exitcode=86"

pass=0
fail=0

# test_case <opis> <ocekivani kod> <ulaz>
test_case() {
    local opis="$1"
    local ocekivano="$2"
    local ulaz="$3"
    local dobiveno

    { printf '%b' "$ulaz" | "$BIN" > /dev/null 2>&1; } 2>/dev/null
    dobiveno=$?

    if [ "$dobiveno" -eq "$ocekivano" ]; then
        printf 'PASS  %-38s ocekivano %3s, dobiveno %3s\n' "$opis" "$ocekivano" "$dobiveno"
        pass=$((pass + 1))
    else
        printf 'FAIL  %-38s ocekivano %3s, dobiveno %3s\n' "$opis" "$ocekivano" "$dobiveno"
        fail=$((fail + 1))
    fi
}

IME32="AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"          
IME33="${IME32}A"                                 
MAIL64="$(printf 'a%.0s' $(seq 57))@foi.hr"     

echo "Testiram: $BIN"
echo

# --- Ispravni zapisi -> 0 ---
test_case "ispravan zapis"                0 'NAME:Ana Horvat\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "drugi redoslijed polja"        0 'ROLE:admin\nEMAIL:ana@foi.hr\nID:7\nNAME:Ana\n'
test_case "bez zadnjeg novog retka"       0 'NAME:Ana\nID:42\nEMAIL:ana@foi.hr\nROLE:guest'

# --- Rubne vrijednosti -> 0 ---
test_case "ID = 1 (donja granica)"        0 'NAME:Ana\nID:1\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ID = 9999 (gornja granica)"    0 'NAME:Ana\nID:9999\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ime od 1 znaka"                0 'NAME:A\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ime od 32 znaka (granica)"     0 "NAME:${IME32}\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n"
test_case "mail od 5 znakova (granica)"   0 'NAME:Ana\nID:42\nEMAIL:a@b.c\nROLE:user\n'
test_case "mail od 64 znaka (granica)"    0 "NAME:Ana\nID:42\nEMAIL:${MAIL64}\nROLE:user\n"

# --- Nedostaje polje -> 1 ---
test_case "prazan ulaz"                   1 ''
test_case "nedostaje EMAIL"               1 'NAME:Ana\nID:42\nROLE:user\n'
test_case "nedostaje ROLE"                1 'NAME:Ana\nID:42\nEMAIL:ana@foi.hr\n'

# --- Neispravna vrijednost -> 2 ---
test_case "prazno ime"                    2 'NAME:\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ime od 33 znaka"               2 "NAME:${IME33}\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n"
test_case "ime sa znamenkom"              2 'NAME:Ana1\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ID = 0"                        2 'NAME:Ana\nID:0\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ID = 10000"                    2 'NAME:Ana\nID:10000\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "ID nije broj"                  2 'NAME:Ana\nID:4x\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "mail bez @"                    2 'NAME:Ana\nID:42\nEMAIL:anafoi.hr\nROLE:user\n'
test_case "mail s dva @"                  2 'NAME:Ana\nID:42\nEMAIL:a@n@foi.hr\nROLE:user\n'
test_case "nepoznata uloga"               2 'NAME:Ana\nID:42\nEMAIL:ana@foi.hr\nROLE:boss\n'

# --- Neispravan format -> 3 ---
test_case "prazan redak u sredini"        3 'NAME:Ana\n\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "redak bez dvotocke"            3 'NAME Ana\nID:42\nEMAIL:ana@foi.hr\nROLE:user\n'

# --- Nepoznato ili duplicirano polje -> 4 ---
test_case "duplicirano polje ID"          4 'NAME:Ana\nID:42\nID:43\nEMAIL:ana@foi.hr\nROLE:user\n'
test_case "nepoznato polje AGE"           4 'NAME:Ana\nID:42\nAGE:22\nEMAIL:ana@foi.hr\nROLE:user\n'

echo
echo "Ukupno: $((pass + fail)), proslo: $pass, palo: $fail"

if [ "$fail" -eq 0 ]; then
    exit 0
else
    exit 1
fi