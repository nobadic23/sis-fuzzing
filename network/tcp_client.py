#!/usr/bin/env python3
"""
tcp_client.py - mrezni klijent za fuzzing parsera (osoba D)

Protokol: za svaku poruku nova TCP veza; 4 bajta duljine (big-endian) + sadrzaj (max 4096).
Odgovor: "OK" ili "ERR <kod>", nakon cega posluzitelj zatvara vezu.

Primjeri:
  python3 tcp_client.py ulazi/ --host 192.168.56.20
  python3 tcp_client.py ulaz.txt --mode truncated
  python3 tcp_client.py ulaz.txt --mode hold          (javi vise nego posalje, drzi vezu)
  python3 tcp_client.py ulaz.txt --mode oversize      (navedena duljina 5000)
  python3 tcp_client.py ulaz.txt --mode slow --delay 0.5
"""
import argparse
import csv
import os
import socket
import struct
import sys
import time
from datetime import datetime

FIELDS = ["vrijeme", "datoteka", "mod", "poslano_bajtova", "navedena_duljina",
          "odgovor", "status", "trajanje_ms"]


def collect_files(path):
    if os.path.isdir(path):
        return sorted(os.path.join(path, f) for f in os.listdir(path)
                      if os.path.isfile(os.path.join(path, f)))
    return [path]


def send_one(host, port, data, mode, timeout, declared, delay):
    """Salje jednu poruku. Vraca (odgovor, status)."""
    try:
        s = socket.create_connection((host, port), timeout=timeout)
    except socket.timeout:
        return "", "connect_timeout"
    except ConnectionRefusedError:
        return "", "refused"
    except OSError as e:
        return "", f"connect_error:{e.errno}"

    with s:
        s.settimeout(timeout)
        try:
            if mode == "normal":
                s.sendall(struct.pack("!I", len(data)) + data)
            elif mode == "truncated":
                # javi vise nego sto posalje, pa zatvori pisanje (poslužitelj vidi kraj veze)
                n = declared if declared is not None else max(len(data) + 60, 100)
                s.sendall(struct.pack("!I", n) + data)
                s.shutdown(socket.SHUT_WR)
            elif mode == "hold":
                # javi vise, posalje manje i DRZI vezu otvorenom (testira timeout poslužitelja)
                n = declared if declared is not None else max(len(data) + 60, 100)
                s.sendall(struct.pack("!I", n) + data)
            elif mode == "oversize":
                n = declared if declared is not None else 5000
                s.sendall(struct.pack("!I", n) + data[:4096])
            elif mode == "slow":
                s.sendall(struct.pack("!I", len(data)))
                for i in range(len(data)):
                    time.sleep(delay)
                    s.sendall(data[i:i + 1])
        except (BrokenPipeError, ConnectionResetError):
            pass  # posluzitelj je mozda vec odgovorio i zatvorio; probamo procitati odgovor
        except socket.timeout:
            return "", "send_timeout"

        chunks = []
        try:
            while True:
                c = s.recv(256)
                if not c:
                    break
                chunks.append(c)
        except socket.timeout:
            return b"".join(chunks).decode(errors="replace").strip(), "recv_timeout"
        except ConnectionResetError:
            return b"".join(chunks).decode(errors="replace").strip(), "reset"

        resp = b"".join(chunks).decode(errors="replace").strip()
        if not resp:
            return "", "closed_no_reply"   # tipicno: posluzitelj se srusio usred obrade
        return resp, "ok"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", help="datoteka ili mapa s ulazima")
    ap.add_argument("--host", default="192.168.56.20")
    ap.add_argument("--port", type=int, default=5555)
    ap.add_argument("--timeout", type=float, default=5.0,
                    help="timeout klijenta u s (veci od posluziteljevih 2 s)")
    ap.add_argument("--mode", choices=["normal", "truncated", "hold", "oversize", "slow"],
                    default="normal")
    ap.add_argument("--declared", type=int,
                    help="navedena duljina u zaglavlju (za truncated/hold/oversize)")
    ap.add_argument("--delay", type=float, default=0.5,
                    help="razmak izmedu bajtova u modu slow (s)")
    ap.add_argument("--out", default="client_log.csv", help="CSV s rezultatima (dopisuje se)")
    args = ap.parse_args()

    files = collect_files(args.path)
    if not files:
        sys.exit("nema ulaznih datoteka")

    new = not os.path.exists(args.out)
    with open(args.out, "a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(FIELDS)
        counts = {}
        for f in files:
            with open(f, "rb") as fi:
                data = fi.read()
            t0 = time.monotonic()
            resp, status = send_one(args.host, args.port, data, args.mode,
                                    args.timeout, args.declared, args.delay)
            ms = round((time.monotonic() - t0) * 1000, 1)
            if args.mode in ("truncated", "hold", "oversize") and args.declared is not None:
                declared = args.declared
            elif args.mode == "oversize":
                declared = 5000
            elif args.mode in ("truncated", "hold"):
                declared = max(len(data) + 60, 100)
            else:
                declared = len(data)
            w.writerow([datetime.now().strftime("%Y-%m-%d %H:%M:%S"), os.path.basename(f), args.mode,
                        len(data), declared, resp, status, ms])
            fh.flush()
            key = f"{status}:{resp}" if resp else status
            counts[key] = counts.get(key, 0) + 1
            print(f"{os.path.basename(f):30s} {args.mode:9s} -> {resp or '-':8s} {status:16s} {ms} ms")

    print("\nsazetak:", counts)


if __name__ == "__main__":
    main()
