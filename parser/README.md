# Parser zapisa

C parser koji provjerava zapise korisnika. Postoje dvije verzije: `parser_buggy.c` s dvije
namjerne greške (meta fuzzinga) i `parser_fixed.c` s ispravcima.

## Format zapisa

Četiri retka `KLJUČ:vrijednost`, bilo kojim redom, bez dodatnih polja i praznih redaka:

| Polje | Pravilo |
|---|---|
| `NAME` | 1–32 znaka, samo slova i razmak |
| `ID` | cijeli broj 1–9999 |
| `EMAIL` | 5–64 znaka, točno jedan `@` |
| `ROLE` | `admin`, `user` ili `guest` |

Primjer:

    NAME:Ana Horvat
    ID:42
    EMAIL:ana@foi.hr
    ROLE:user

## Povratni kodovi

| Kod | Značenje |
|---|---|
| 0 | `PARSE_OK` – zapis je ispravan |
| 1 | `PARSE_MISSING_FIELD` – nedostaje polje ili je ulaz prazan |
| 2 | `PARSE_INVALID_VALUE` – neispravna vrijednost polja |
| 3 | `PARSE_BAD_FORMAT` – prazan redak, redak bez `:`, znak `\0` ili ulaz > 4096 B |
| 4 | `PARSE_UNKNOWN_OR_DUPLICATE` – nepoznat ili dupliciran ključ |

Kod 86 nije kod parsera: tako završava program kad AddressSanitizer otkrije grešku
(`ASAN_OPTIONS=exitcode=86`).

## Datoteke

- `parser.h` – format zapisa, ograničenja i sučelje `parse_record()`
- `parser_buggy.c` – verzija s dvije namjerne greške
- `parser_fixed.c` – ispravljena verzija
- `parser_cli.c` – čita zapis iz datoteke ili sa stdin (najviše 4096 B), poziva parser i vraća njegov kod
- `test_basic.sh` – 25 funkcionalnih testova (ispravni zapisi, rubne vrijednosti, sve vrste grešaka)

## Kompajliranje

    make              # sve verzije ispod
    make afl          # parser_cli_afl (buggy) za AFL++
    make afl_fixed    # parser_cli_fixed_afl (fixed) za AFL++
    make clean

| Program | Parser | Namjena |
|---|---|---|
| `parser_cli_buggy` | buggy | obično pokretanje |
| `parser_cli_fixed` | fixed | obično pokretanje |
| `parser_cli_asan` | buggy | s AddressSanitizerom, prikazuje greške |
| `parser_cli_fixed_asan` | fixed | s AddressSanitizerom, provjera ispravka |
| `parser_cli_gcov` | buggy | mjerenje pokrivenosti (`scripts/coverage.sh`) |
| `parser_cli_afl`, `parser_cli_fixed_afl` | buggy, fixed | AFL++ (`AFL_USE_ASAN=1 make afl`) |

## Namjerne greške i ispravci

**Greška 1 – stack buffer overflow (NAME)**
Polje `NAME` kopira se sa `strcpy` u `char name[32]`, a duljina se provjerava tek nakon kopiranja.
Ime od 32 ili više znakova, zajedno sa završnim `\0`, piše izvan polja.
ASan: `stack-buffer-overflow ... in strcpy`, `parser_buggy.c:159`.
*Ispravak:* polje je `char name[NAME_MAX_LEN + 1]`, a `name_ok()` se poziva prije kopiranja.

**Greška 2 – NULL dereference (ROLE)**
Provjera obaveznih polja ne uključuje `ROLE`. Ako ROLE nedostaje, `role_val` je `NULL`
i `strcmp(role_val, ...)` ruši program.
ASan: `SEGV on unknown address 0x000000000000 ... in strcmp`, `parser_buggy.c:149`.
*Ispravak:* `role_val == NULL` dodan u provjeru, pa parser vraća kod 1.

## Testiranje

    bash test_basic.sh ./parser_cli_fixed_asan    # 25/25
    bash test_basic.sh ./parser_cli_asan          # 22/25, padaju točno testovi koji okidaju greške
    bash ../scripts/retest.sh                     # cijelo ponovno testiranje nakon ispravka

Primjer rušenja:

    ./parser_cli_asan ../network/ulazi/crash_name.txt
    ./parser_cli_fixed_asan ../network/ulazi/crash_name.txt    # ispisuje 2