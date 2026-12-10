# Upute: gotovi VM-ovi za projekt (mrežni dio)

Ove upute namijenjene su svim korisnicima koji žele pokrenuti projekt i provesti mrežno testiranje parsera. Obuhvaćaju postupak uvoza virtualnih računala, njihovo pokretanje te korištenje implementiranih funkcionalnosti sustava. Dodatna instalacija programskih paketa unutar operacijskog sustava Ubuntu i konfiguracija mrežnih postavki nisu potrebne jer je cjelokupno okruženje unaprijed pripremljeno i dostupno u obliku .ova datoteka.

## Što dobivaš

Dva virtualna računala s Ubuntu 24.04 LTS:

| VM | Uloga | IP adresa (mreža `fuzznet`) |
|---|---|---|
| `fuzz-vm1` | klijent (`tcp_client.py`) | 192.168.56.10 |
| `fuzz-vm2` | poslužitelj (`tcp_server`) | 192.168.56.20 |

Alati (gcc, gdb, python3, netcat, git) i repozitorij `sis-fuzzing` već su u oba VM-a.

## Što treba imati

- Windows računalo s najmanje **8 GB RAM-a** (svaki VM koristi 4 GB) i oko **15 GB** slobodnog prostora.
- Instaliran **VirtualBox** (https://www.virtualbox.org). Ako ga nemaš: skini, instaliraj s
  zadanim postavkama (Dalje, Dalje, ...) i ponovno pokreni računalo ako to zatraži.
- Uključena virtualizacija u BIOS-u (većina računala je već ima uključenu).

## Korak 1: Preuzmi datoteku

- Poveznica: `https://foi-my.sharepoint.com/:u:/g/personal/emucic23_foi_hr/IQBrsxCA56GiS68M-q9Ca0C8AZI8sbjGRYvonvswkMkmT_M?e=6YIjhd`
- Datoteka: `SIS-fuzz.ova` (veličina nekoliko GB, preuzimanje traje).
- Kontrolni zbroj (SHA256): ` 3AF5B566747ECA12256D7CC3BAAD6B9AFCB122E0EC8BFFD34E506F13B2378D72`

Provjera da se datoteka nije oštetila (nije obavezno, ali korisno). U PowerShellu:

    Get-FileHash "$HOME\Downloads\fuzz-vmovi.ova" -Algorithm SHA256

Ispisani `Hash` mora biti jednak gornjem. (Ako je datoteka u drugoj mapi, promijeni putanju.)

## Korak 2: Uvezi VM-ove u VirtualBox

1. Otvori VirtualBox.
2. Izbornik **Datoteka → Uvezi uslugu...** (File → Import Appliance, prečac Ctrl+I).
3. Klikni ikonu mape, odaberi `fuzz-vmovi.ova`, pa **Dalje**.
4. Na zaslonu s postavkama **označi kvačicu "Ponovno inicijaliziraj MAC adresu svih mrežnih kartica"**.
   Bez toga se mogu sudariti mrežne adrese ako više ljudi koristi iste VM-ove u istoj mreži.
5. **Uvezi** i pričekaj (nekoliko minuta). Na kraju se na lijevoj strani pojavljuju `Fuzz-vm1` i `Fuzz-vm2`.

## Korak 3: Pokreni oba VM-a

1. U VirtualBoxu označi **Fuzz-vm1**, klikni zelenu strelicu **Pokreni**.
2. Isto za **Fuzz-vm2**.
3. Pričekaj da se u svakom prozoru pojavi redak `fuzz-vm1 login:` odnosno `fuzz-vm2 login:`.
   U te prozore ne moraš ništa tipkati, jer ćeš se spajati drugačije (korak 4).

Prozore VM-ova možeš ostaviti otvorene u pozadini.

## Korak 4: Spoji se iz PowerShella

U prozore VM-ova se ne može kopirati i zalijepiti tekst, pa se spajamo preko SSH-a,
gdje lijepljenje (desni klik mišem) radi.

1. Pritisni tipku Windows, upiši **PowerShell**, Enter.
2. Spoji se na **VM2 (poslužitelj)**:

       ssh -p 2223 vboxuser@127.0.0.1

   Na pitanje "continue connecting" upiši `yes`, pa lozinku koju je dala osoba D
   (lozinka se pri tipkanju ne vidi, to je normalno).
3. Otvori **drugi** PowerShell prozor i spoji se na **VM1 (klijent)**:

       ssh -p 2222 vboxuser@127.0.0.1

Prompt ti kaže gdje si: `vboxuser@fuzz-vm2:~$` je poslužitelj, `vboxuser@fuzz-vm1:~$` je klijent.

Ako javi **"REMOTE HOST IDENTIFICATION HAS CHANGED"**, u PowerShellu upiši
`ssh-keygen -R "[127.0.0.1]:2223"` (ili `2222`) i ponovi `ssh`.

## Korak 5: Provjeri da mreža radi

Na **VM1**:

    ping -c 3 192.168.56.20

Mora pisati `0% packet loss`. Ako ne piše, provjeri da su oba VM-a upaljena.

## Korak 6: Osvježi kod

U oba VM-a (jedan prozor po VM-u):

    cd ~/sis-fuzzing
    git pull

Ako git javi `untracked working tree files would be overwritten ... tcp_client.py`, kod je već u
repozitoriju, pa samo ukloni stariju kopiju i ponovi:

    mv network/tcp_client.py /tmp/
    git pull

## Korak 7: Pokreni poslužitelj (VM2)

    cd ~/sis-fuzzing/network
    gcc -Wall -g -fsanitize=address -I../parser tcp_server.c ../parser/parser_buggy.c -o tcp_server
    chmod +x run_server.sh
    ./run_server.sh

Ispis `pokrecem ./tcp_server` znači da radi. **Prozor ostavi otvoren**, poslužitelj čeka klijenta.
Zaustavlja se s Ctrl+C. Za ispravljeni parser (`parser_fixed.c`) vidi `network/README.md`.

Za gledanje što poslužitelj radi uživo otvori još jedan PowerShell, spoji se na VM2
(`ssh -p 2223 ...`) i upiši:

    tail -f ~/sis-fuzzing/network/server.log

## Korak 8: Pošalji poruke (VM1)

    cd ~/sis-fuzzing/network
    python3 tcp_client.py ulazi/ok.txt

Očekivano: `OK`. Isprobaj i ulaz koji ruši parser:

    python3 tcp_client.py ulazi/crash_name.txt

Klijent ispiše `closed_no_reply`, u prozoru poslužitelja pojavi se ASan izvještaj, a poslužitelj
se sam digne. Sljedeći `ok.txt` opet daje `OK`. Rezultati klijenta bilježe se u `client_log.csv`.

Svi ostali ulazi, načini rada klijenta, značenje kodova `ERR 1` do `ERR 6` i očekivani
rezultati su u `network/README.md`.

## Gašenje

U svakom VM-u (SSH prozoru) upiši `sudo poweroff`, ili u VirtualBoxu desni klik na VM,
**Stop → Isključi (ACPI)**.

## Najčešći problemi

| Problem | Što napraviti |
|---|---|
| `Connection refused` kod `ssh` | VM se još podiže, pričekaj minutu. Provjeri da je VM upaljen. |
| `ping` ne prolazi | U postavkama oba VM-a (Mreža) Adapter 2 mora biti **Unutarnja mreža**, naziv `fuzznet`. |
| `ssh` prijavi da je port zauzet | Neki drugi VM koristi port 2222 ili 2223. Ugasi ga. |
| VM se ne pokreće (VT-x/AMD-V) | Uključi virtualizaciju u BIOS-u, a u Windowsima isključi Hyper-V ako smeta. |
| Zaboravljena lozinka | Pitaj osobu D. |
