#!/usr/bin/env python3
import argparse
import csv
import hashlib
import os
import random
import shutil
import subprocess
import sys
import time
from datetime import datetime

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GEN_DIR = os.path.dirname(os.path.abspath(__file__))

if GEN_DIR not in sys.path:
    sys.path.insert(0, GEN_DIR)

import gen_grammar  # noqa: E402
import gen_random  # noqa: E402

RESULTS_FIELDS = [
    "vrijeme",
    "tehnika",
    "ponavljanje",
    "trajanje_s",
    "izvrsenja",
    "rusenja_ukupno",
    "jedinstvena_rusenja",
    "prvi_crash_s",
    "pokrivenost_pct",
    "run_dir",
]


def is_crash(returncode: int, timed_out: bool) -> tuple[bool, str]:
    if timed_out:
        return True, "timeout"
    if returncode < 0:
        return True, f"signal:{abs(returncode)}"
    if returncode >= 128:
        return True, f"exit_signal:{returncode - 128}"
    if returncode == 86:
        return True, "asan_error:86"
    return False, f"code:{returncode}"


def run_coverage_script(inputs_dir: str) -> str:
    cov_script = os.path.join(ROOT_DIR, "scripts", "coverage.sh")
    if not os.path.isfile(cov_script):
        return ""
    try:
        proc = subprocess.run(
            ["bash", cov_script, inputs_dir],
            capture_output=True,
            text=True,
            timeout=120,
        )
        for line in proc.stdout.splitlines():
            if "Pokrivenost:" in line:
                return line.split(":", 1)[1].replace("%", "").strip()
    except Exception:
        return ""
    return ""


def main() -> None:
    ap = argparse.ArgumentParser(description="Runner za Python generatore i parser_cli")
    ap.add_argument("--gen", choices=["random", "grammar"], required=True, help="Odabir generatora")
    ap.add_argument("--trajanje", type=float, required=True, help="Trajanje u sekundama")
    ap.add_argument(
        "--target",
        default=os.path.join(ROOT_DIR, "parser", "parser_cli_buggy"),
        help="Putanja do izvrsne binarke parser_cli",
    )
    ap.add_argument("--proc-timeout", type=float, default=2.0, help="Timeout po pojedinom ulazu (s)")
    ap.add_argument("--ponavljanje", type=int, default=1, help="Redni broj ponavljanja (1..3)")
    ap.add_argument("--seed", type=int, default=None, help="Pocetni seed")
    ap.add_argument(
        "--out-root",
        default=os.path.join(GEN_DIR, "runs"),
        help="Korijenski direktorij za spremanje ulaza, crash-eva i logova",
    )
    ap.add_argument(
        "--csv",
        default=os.path.join(GEN_DIR, "results.csv"),
        help="Putanja do results.csv",
    )
    ap.add_argument("--with-coverage", action="store_true", help="Pokreni coverage.sh na kraju")
    args = ap.parse_args()

    if not os.path.isfile(args.target) or not os.access(args.target, os.X_OK):
        sys.exit(f"Greska: izvrsna binarka '{args.target}' nije pronadena ili nije izvrsiva.")

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(args.out_root, f"{args.gen}_rep{args.ponavljanje}_{stamp}")
    inputs_dir = os.path.join(run_dir, "inputs")
    crashes_dir = os.path.join(run_dir, "crashes")
    os.makedirs(inputs_dir, exist_ok=True)
    os.makedirs(crashes_dir, exist_ok=True)

    log_path = os.path.join(run_dir, "runner.log")
    rng = random.Random(args.seed)

    env = os.environ.copy()
    env.setdefault("ASAN_OPTIONS", "detect_leaks=0:exitcode=86")

    executions = 0
    crashes_total = 0
    unique_hashes: set[str] = set()
    first_crash_s: float | None = None

    start_time = time.monotonic()
    deadline = start_time + args.trajanje

    with open(log_path, "w", encoding="utf-8") as log_fh:
        def log(msg: str) -> None:
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            line = f"{ts} {msg}\n"
            log_fh.write(line)
            log_fh.flush()
            print(line, end="")

        log(f"[START] gen={args.gen} trajanje={args.trajanje}s target={args.target} rep={args.ponavljanje}")

        while time.monotonic() < deadline:
            data = (
                gen_random.generate_one(rng, "auto")
                if args.gen == "random"
                else gen_grammar.generate_one(rng, "auto")
            )

            executions += 1
            input_file = os.path.join(inputs_dir, f"in_{executions:06d}.bin")
            with open(input_file, "wb") as f:
                f.write(data)

            timed_out = False
            try:
                proc = subprocess.run(
                    [args.target, input_file],
                    capture_output=True,
                    timeout=args.proc_timeout,
                    env=env,
                )
                rc = proc.returncode
            except subprocess.TimeoutExpired:
                timed_out = True
                rc = -9

            crashed, reason = is_crash(rc, timed_out)
            if crashed:
                elapsed = round(time.monotonic() - start_time, 4)
                crashes_total += 1
                if first_crash_s is None:
                    first_crash_s = elapsed

                sig_key = f"{reason}:{len(data)}:{data[:24]!r}"
                h = hashlib.sha256(sig_key.encode("utf-8", errors="replace")).hexdigest()[:12]
                is_new = h not in unique_hashes
                if is_new:
                    unique_hashes.add(h)

                crash_dest = os.path.join(crashes_dir, f"crash_{crashes_total:04d}_{h}.bin")
                shutil.copy2(input_file, crash_dest)
                log(
                    f"[CRASH #{crashes_total}] t={elapsed}s exec={executions} "
                    f"reason={reason} unique={is_new} file={os.path.basename(crash_dest)}"
                )

        actual_elapsed = round(time.monotonic() - start_time, 2)
        cov_pct = run_coverage_script(inputs_dir) if args.with_coverage else ""
        log(
            f"[END] elapsed={actual_elapsed}s exec={executions} crashes={crashes_total} "
            f"unique={len(unique_hashes)} first_crash={first_crash_s} cov={cov_pct}"
        )

    os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
    file_exists = os.path.isfile(args.csv)
    with open(args.csv, "a", newline="", encoding="utf-8") as csv_fh:
        writer = csv.writer(csv_fh)
        if not file_exists:
            writer.writerow(RESULTS_FIELDS)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            args.gen,
            args.ponavljanje,
            actual_elapsed,
            executions,
            crashes_total,
            len(unique_hashes),
            first_crash_s if first_crash_s is not None else "",
            cov_pct,
            run_dir,
        ])


if __name__ == "__main__":
    main()