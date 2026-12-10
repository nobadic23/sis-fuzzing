# TCP poslužitelj i klijent 
 
Parser iz `parser/` pokrenut kao mrežna usluga na jednom VM-u, a drugi VM
mu šalje zapise preko TCP-a. Služi za usporedbu rušenja lokalno i preko mreže.
 
    VM1 fuzz-vm1 (klijent)                     VM2 fuzz-vm2 (poslužitelj)
    192.168.56.10                              192.168.56.20
    tcp_client.py  ---- TCP :5555 ----------->  tcp_server (+ parser)
                   <---- "OK" / "ERR k" ------  run_server.sh (restart + server.log)
 
Mreža: VirtualBox Internal Network `fuzznet`, maska 255.255.255.0
(drugi adapter je NAT i koristi se samo za instalaciju i `git`).
 
## Protokol
 
- Za svaku poruku nova TCP veza na port **5555**.
- Klijent šalje 4 bajta duljine (big-endian), zatim sadržaj (najviše 4096 B).
- Poslužitelj odgovara `OK\n` ili `ERR <kod>\n` i zatvara vezu.
- Čekanje na čitanje: 2 s (`SO_RCVTIMEO`), a vrijedi za svaki pojedini `recv`.
- Poslužitelj obrađuje jednu vezu odjednom.
 
| Odgovor | Značenje |
|---|---|
| `OK` | `parse_record` vratio 0 |
| `ERR 1` | `PARSE_MISSING_FIELD`: nedostaje polje (i duljina 0) |
| `ERR 2` | `PARSE_INVALID_VALUE`: neispravna vrijednost polja |
| `ERR 3` | `PARSE_BAD_FORMAT`: loš format (prazan redak, nema `:`, znak `\0` u zapisu) |
| `ERR 4` | `PARSE_UNKNOWN_OR_DUPLICATE`: nepoznato ili dupliciran ključ |
| `ERR 5` | navedena duljina veća od 4096 (poslužitelj, ne parser) |
| `ERR 6` | prekinuta poruka (veza zatvorena prerano), timeout ili greška `recv` (poslužitelj) |
 
Duljina 0 se ne odbija na mreži: poslužitelj poziva `parse_record(buf, 0, ...)`,
a parser vraća `ERR 1`.
 
Ako se poslužitelj sruši tijekom parsera, klijent ne dobije odgovor
(status `closed_no_reply` u CSV-u).
 
## Pokretanje
 
Poslužitelj (VM2). Parser se bira pri kompajliranju:
 
    cd ~/sis-fuzzing/network
    # s greškama (rušenje):
    gcc -Wall -g -fsanitize=address -I../parser tcp_server.c ../parser/parser_buggy.c -o tcp_server
    # ispravljeni parser:
    gcc -Wall -g -fsanitize=address -I../parser tcp_server.c ../parser/parser_fixed.c -o tcp_server
    chmod +x run_server.sh
    ./run_server.sh
 
`run_server.sh` vrti poslužitelj u petlji: nakon rušenja ga digne ponovno
i u `server.log` bilježi izlazni kod. Kod ASan prekida izlaz je 1
(redak u logu o "signal" je samo opis skripte). Zaustavlja se s Ctrl+C.
Log uživo: `tail -f server.log`.
 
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
 
## Ulazne datoteke (`ulazi/`)
 
| Datoteka | Sadržaj | Očekivano (parser_fixed) | Očekivano (parser_buggy) |
|---|---|---|---|
| `ok.txt` | ispravan zapis | `OK` | `OK` |
| `bad.txt` | `ID:abc`, `ROLE:boss` | `ERR 2` | `ERR 2` |
| `crash_name.txt` | NAME od 40 slova | `ERR 2` | rušenje (greška 1) |
| `crash_role.txt` | zapis bez ROLE | `ERR 1` | rušenje (greška 2) |
 
## Rezultati testova
 
Mrežni scenariji (stub / pravi parser):
 
| Scenarij | Odgovor | Napomena |
|---|---|---|
| ispravan zapis | `OK` | |
| neispravan zapis (`bad.txt`) | `ERR 2` | |
| `oversize` (duljina 5000) | `ERR 5` | klijent može vidjeti `reset` |
| `truncated` | `ERR 6` | |
| `hold` | `ERR 6` | nakon ~2,4 s |
| `slow --delay 0.5` | `OK` | traje ~26 s za 48 B |
| `slow --delay 2.5` | `ERR 6` | timeout |
 
Rušenje i oporavak (`parser_buggy.c`, poslužitelj s ASan-om):
 
| Ulaz | Klijent | ASan na poslužitelju | Oporavak |
|---|---|---|---|
| `crash_name.txt` | `closed_no_reply` | `stack-buffer-overflow`, WRITE of size 41, `parser_buggy.c:159` (`strcpy`) | ponovni start nakon ~1 s, sljedeći `ok.txt` daje `OK` |
| `crash_role.txt` | `closed_no_reply` | `SEGV` na adresi 0, `parser_buggy.c:149` (`strcmp`) | isto |
 
Lokalno naspram mreže (isti ulazi):
 
| Ulaz | `parser_cli_asan` (lokalno) | `tcp_server` + buggy (mreža) | `parser_cli_fixed_asan` (lokalno) | `tcp_server` + fixed (mreža) |
|---|---|---|---|---|
| `crash_name.txt` | isti ASan izvještaj, redak 159 | isti ASan izvještaj, redak 159 | `2` | `ERR 2` |
| `crash_role.txt` | isti SEGV, redak 149 | isti SEGV, redak 149 | `1` | `ERR 1` |
 
Zaključak: greška je u parseru i ne ovisi o putu kojim ulaz stiže. Mreža dodaje
samo posljedicu: klijent ne dobije odgovor, a poslužitelj se mora dignuti ponovno.
 
Lokalna provjera:
 
    cd ~/sis-fuzzing/parser
    make parser_cli_asan parser_cli_fixed_asan
    ./parser_cli_asan ../network/ulazi/crash_name.txt
 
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
 
`server.log`, `client_log.csv` i binarni `tcp_server` su u `.gitignore`.
 
## Poznata ograničenja
 
- Timeout od 2 s vrijedi po jednom čitanju, ne za cijelu poruku. Klijent koji
  šalje bajt svakih 1,9 s može dugo držati poslužitelj.
- Poslužitelj je jednonitni, pa spora veza blokira sve ostale.
- Ime konstante je `MAX_MSG`, jer `MAX_INPUT` već postoji u `<limits.h>`.
- Kod `ERR 5` poslužitelj ne čita tijelo poruke, pa klijent ponekad vidi `reset`.
