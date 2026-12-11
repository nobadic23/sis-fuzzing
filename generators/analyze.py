#!/usr/bin/env python3
import argparse
import csv
import os
import statistics
from collections import defaultdict

def classify_crash_file(path: str) -> str:
    try:
        with open(path, "rb") as f:
            raw = f.read()
    except OSError:
        return "necitljiv_ulaz"

    text = raw.decode("utf-8", errors="ignore")
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    keys = [ln.split(":", 1)[0] for ln in lines if ":" in ln]

    if "ROLE" not in keys:
        return "nedostaje_ROLE (null deref / missing field)"
    for ln in lines:
        if ln.startswith("NAME:"):
            val = ln.split(":", 1)[1]
            if len(val) >= 32:
                return "dug_NAME (buffer overflow)"
    if len(raw) > 4096:
        return "prevelik_ulaz (>4096B)"
    return "ostalo / binarno / format"


def group_crashes_from_runs(runs: list[dict[str, str]]) -> dict[str, int]:
    causes: dict[str, int] = defaultdict(int)
    seen_dirs: set[str] = set()
    for row in runs:
        run_dir = row.get("run_dir", "")
        if not run_dir or run_dir in seen_dirs:
            continue
        seen_dirs.add(run_dir)
        crashes_dir = os.path.join(run_dir, "crashes")
        if os.path.isdir(crashes_dir):
            for fname in sorted(os.listdir(crashes_dir)):
                fpath = os.path.join(crashes_dir, fname)
                if os.path.isfile(fpath):
                    causes[classify_crash_file(fpath)] += 1
    return dict(causes)


def print_summary_table(rows: list[dict[str, str]]) -> dict[str, float]:
    by_tech: dict[str, list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        by_tech[r["tehnika"]].append(r)

    print("\n=== TABLICA USPOREDBE (PROSJEK PONAVLJANJA) ===")
    print(f"{'Tehnika':12s} | {'Pon.':4s} | {'Pros. izvrs.':12s} | {'Pros. crash':11s} | {'Pros. uniq.':11s} | {'Prvi crash (s)':14s}")
    print("-" * 80)

    avg_first_crash: dict[str, float] = {}
    for tech, items in sorted(by_tech.items()):
        execs = [float(x["izvrsenja"]) for x in items if x.get("izvrsenja")]
        crashes = [float(x["rusenja_ukupno"]) for x in items if x.get("rusenja_ukupno")]
        uniq = [float(x["jedinstvena_rusenja"]) for x in items if x.get("jedinstvena_rusenja")]
        firsts = [float(x["prvi_crash_s"]) for x in items if x.get("prvi_crash_s") not in ("", None)]

        avg_exec = statistics.mean(execs) if execs else 0.0
        avg_crash = statistics.mean(crashes) if crashes else 0.0
        avg_uniq = statistics.mean(uniq) if uniq else 0.0
        avg_first = statistics.mean(firsts) if firsts else 0.0
        avg_first_crash[tech] = avg_first

        print(f"{tech:12s} | {len(items):4d} | {avg_exec:12.1f} | {avg_crash:11.1f} | {avg_uniq:11.1f} | {avg_first:14.4f}")

    return avg_first_crash


def make_plot(avg_first_crash: dict[str, float], out_path: str) -> None:
    if not avg_first_crash:
        print("Nema podataka za graf.")
        return
    try:
        import matplotlib.pyplot as plt  # type: ignore
    except ImportError:
        print("Napomena: matplotlib nije instaliran; graf nije generiran.")
        return

    labels = list(avg_first_crash.keys())
    values = [avg_first_crash[k] for k in labels]

    plt.figure(figsize=(7, 4.5))
    plt.bar(labels, values)
    plt.title("Prosječno vrijeme do prve greške po tehnici")
    plt.xlabel("Tehnika")
    plt.ylabel("Vrijeme do prve greške (s)")
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    print(f"\nGraf spremljen u: {out_path}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Analiza rezultata fuzzinga i crtanje grafa")
    ap.add_argument(
        "--csv",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.csv"),
        help="Putanja do results.csv",
    )
    ap.add_argument(
        "--out-plot",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "prvi_crash_usporedba.png"),
        help="Putanja do izlaznog PNG grafa",
    )
    args = ap.parse_args()

    if not os.path.isfile(args.csv):
        print(f"Datoteka {args.csv} jos ne postoji.")
        return

    with open(args.csv, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        print("results.csv je prazan.")
        return

    avg_first = print_summary_table(rows)
    causes = group_crashes_from_runs(rows)
    print("\n=== GRUPIRANJE CRASH-EVA PO UZROKU ===")
    for k, v in sorted(causes.items(), key=lambda item: -item[1]):
        print(f"  - {k}: {v}")

    make_plot(avg_first, args.out_plot)


if __name__ == "__main__":
    main()