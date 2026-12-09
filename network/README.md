# network/ - TCP poslužitelj i klijent (osoba D)

Poslužitelj (VM2, 192.168.56.20) prima poruke preko mreže i predaje ih
`parse_record()`. Klijent (VM1, 192.168.56.10) šalje datoteke iz mape.
Mreža: VirtualBox Internal Network `fuzznet`, maska 255.255.255.0.

## Protokol

- Za svaku poruku nova TCP veza na port **5555**.
- Klijent šalje 4 bajta duljine (big-endian), zatim sadržaj (najviše 4096 B).
- Poslužitelj odgovara `OK\n` ili `ERR <kod>\n` i zatvara vezu.
- Čekanje na čitanje: 2 s (`SO_RCVTIMEO`), a vrijedi za svaki pojedini `recv`.
- Poslužitelj obrađuje jednu vezu odjednom.

| Odgovor | Značenje |
|---|---|
| `OK` | `parse_record` vratio 0 |
| `ERR 1`..`ERR 4` | kodovi parsera (parser.h) |
| `ERR 5` | navedena duljina veća od 4096 |
| `ERR 6` | prekinuta poruka (veza zatvorena prerano), timeout ili greška `recv` |

Duljina 0 se ne odbija: poslužitelj poziva `parse_record(buf, 0, ...)`,
a odgovor ovisi o parseru.

Ako se poslužitelj sruši tijekom parsera, klijent ne dobije odgovor
(status `closed_no_reply` u CSV-u).

## Pokretanje

Poslužitelj (VM2):

    cd ~/sis-fuzzing/network
    gcc -Wall -g -fsanitize=address -I../parser tcp_server.c ../parser/parser_stub.c -o tcp_server
    chmod +x run_server.sh
    ./run_server.sh

Za pravi parser zamijeni `../parser/parser_stub.c` s `../parser/parser_buggy.c`.
`run_server.sh` vrti poslužitelj u petlji i bilježi izlazni kod rušenja u `server.log`.

Klijent (VM1):

    cd ~/sis-fuzzing/network
    python3 tcp_client.py ulazi/ok.txt              # jedna datoteka
    python3 tcp_client.py ulazi/                    # sve datoteke iz mape
    python3 tcp_client.py ulazi/ok.txt --host 192.168.56.20 --port 5555

Načini rada (`--mode`):

| Mod | Što radi | Očekivano |
|---|---|---|
| `normal` | ispravna duljina i sadržaj | `OK` ili `ERR 1..4` |
| `oversize` | navodi duljinu 5000 | `ERR 5` |
| `truncated` | navodi više nego pošalje, zatvori pisanje | `ERR 6` |
| `hold` | navodi više, pošalje manje, drži vezu | `ERR 6` nakon ~2 s |
| `slow --delay S` | šalje bajt po bajt s razmakom S sekundi | `OK` ako S < 2, `ERR 6` ako S > 2 |

Dodatne opcije: `--declared N` (navedena duljina), `--timeout S`
(klijentski timeout, zadano 5 s), `--out datoteka.csv`.

## Logovi

Poslužitelj (`server.log`), jedan redak po događaju:

    YYYY-MM-DD HH:MM:SS [ip:port] duljina=N, pozivam parse_record
    YYYY-MM-DD HH:MM:SS [ip:port] duljina=N, parser=K -> OK|ERR

Redak "pozivam parse_record" upisuje se prije poziva parsera, pa se nakon
rušenja vidi koja je poruka bila zadnja. Pogreške mreže imaju svoje retke
(`veca od 4096 -> ERR 5`, `poruka prekinuta (...) -> ERR 6`).

Klijent (`client_log.csv`, dopisuje se), stupci:

    vrijeme, datoteka, mod, poslano_bajtova, navedena_duljina, odgovor, status, trajanje_ms

Vrijednosti `status`: `ok`, `refused`, `connect_timeout`, `connect_error:<errno>`,
`send_timeout`, `recv_timeout`, `reset`, `closed_no_reply`.

## Poznata ograničenja

- Timeout od 2 s vrijedi po jednom čitanju, ne za cijelu poruku. Klijent koji
  šalje bajt svakih 1,9 s može dugo držati poslužitelj (izmjereno: 48 B s
  razmakom 0,5 s traje oko 24 s).
- Poslužitelj je jednonitni, pa spora veza blokira sve ostale.
- Ime konstante je `MAX_MSG`, jer `MAX_INPUT` već postoji u `<limits.h>`.
