Pomoćne skripte za instalaciju alata, mjerenje pokrivenosti koda i ponovno testiranje nakon ispravaka.

- `setup.sh` – instalira potrebne alate (gcc, clang, AFL++, gcovr...).
- `coverage.sh <mapa>` – mjeri pokrivenost linija koda `parser_buggy.c` za zadane ulaze.
- `retest.sh` – ponovno testiranje nakon ispravka grešaka:
  1. kompajlira buggy i fixed verziju parsera s ASan-om,
  2. pokreće 25 funkcionalnih testova (`parser/test_basic.sh`) nad fixed verzijom,
  3. kontrola: svi ulazi koji su rušili parser moraju srušiti buggy verziju,
  4. isti ulazi ne smiju srušiti fixed verziju.

  Ulazi se skupljaju iz `results/evidence/`, `network/ulazi/crash_*`, AFL mapa `crashes/` i `generators/runs/*/crashes/`.
  Izlazni kod je 0 ako je sve prošlo, a 1 ako nešto padne.

      bash scripts/retest.sh