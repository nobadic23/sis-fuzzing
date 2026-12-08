# SIS – Fuzzing projekt

Otkrivanje programskih grešaka primjenom fuzzing tehnika u lokalnom i mrežnom okruženju.

Cilj je istražiti može li fuzzing automatski pronaći poznate greške u parseru napisanom u C-u, usporediti mutacijski, generacijski i gramatički pristup te ispitati ponašanje parsera kad podatke prima preko TCP mreže.

## Tim

| Ime | Zaduženje |
| --- | --- |
| Nina Obadić | C parser, kontrolirane greške, ispravak i ponovno testiranje |
| Ana Maria Levanić | AFL++ lokalni fuzzing |
| Fran Lesjak | Python generatori i usporedba tehnika |
| Ema Mučić | VirtualBox mreža, TCP poslužitelj i klijent |

## Struktura repozitorija

- `parser/` – C kod parsera koji provjerava zapise te program i Makefile za njegovo pokretanje i kompajliranje.
- `afl/` – skripte za pokretanje AFL++ fuzzinga i početni testni ulazi iz kojih AFL++ stvara nove.
- `generators/` – Python skripte koje generiraju testne ulaze po pravilima formata i njima testiraju parser.
- `network/` – TCP poslužitelj koji prima poruke i predaje ih parseru te klijent koji mu šalje testne podatke.
- `scripts/` – pomoćne skripte za instalaciju alata, mjerenje pokrivenosti koda i ponovno testiranje nakon ispravka.
- `results/` – rezultati eksperimenata, tablica s mjerenjima i ulazi koji su srušili parser.
- `docs/` – dokumentacija i prezentacija projekta.
