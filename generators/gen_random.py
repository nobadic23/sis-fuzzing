#!/usr/bin/env python3
import argparse
import os
import random
import sys

SPECIAL_CHARS = "!@#$%^&*()_+-=[]{};':\",./<>?\\|`~@\x00\x01\x7f\xff\n\r\t"


def random_long_string(rng: random.Random) -> bytes:
    length = rng.choice([33, 64, 128, 300, 1024, 4096, 5000])
    alphabet = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 _-@"
    return "".join(rng.choice(alphabet) for _ in range(length)).encode("latin-1")


def random_negative_and_extreme_numbers(rng: random.Random) -> bytes:
    candidates = [
        "ID:-1",
        "ID:-42",
        "ID:-999999999",
        "ID:0",
        "ID:10000",
        "ID:999999999999999999",
        "ID:-0",
        "ID:+42",
        "ID:NaN",
        "ID:1e5",
    ]
    base = [
        f"NAME:{rng.choice(['Ana', 'Marko', 'Test'])}",
        rng.choice(candidates),
        "EMAIL:test@foi.hr",
        "ROLE:user",
    ]
    rng.shuffle(base)
    return ("\n".join(base) + "\n").encode("utf-8")


def random_special_chars(rng: random.Random) -> bytes:
    body = "".join(rng.choice(SPECIAL_CHARS) for _ in range(rng.randint(1, 200)))
    return body.encode("latin-1", errors="replace")


def random_raw_blob(rng: random.Random) -> bytes:
    length = rng.choice([0, 1, 4, 32, 33, 64, 256, 4096])
    return bytes(rng.randrange(0, 256) for _ in range(length))


def generate_one(rng: random.Random, mode: str = "auto") -> bytes:
    choices = ["long", "numbers", "special", "raw"]
    chosen = rng.choice(choices) if mode == "auto" else mode
    if chosen == "long":
        return random_long_string(rng)
    if chosen == "numbers":
        return random_negative_and_extreme_numbers(rng)
    if chosen == "special":
        return random_special_chars(rng)
    return random_raw_blob(rng)


def main() -> None:
    ap = argparse.ArgumentParser(description="Generacijski fuzzer ulaza")
    ap.add_argument("--seed", type=int, default=None, help="Seed za ponovljivost")
    ap.add_argument("--count", type=int, default=1, help="Broj ulaza za generirati")
    ap.add_argument("--out-dir", type=str, default=None, help="Mapa za spremanje datoteka")
    ap.add_argument(
        "--mode",
        choices=["auto", "long", "numbers", "special", "raw"],
        default="auto",
        help="Vrsta nasumicnog ulaza",
    )
    args = ap.parse_args()

    rng = random.Random(args.seed)

    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        for i in range(args.count):
            data = generate_one(rng, args.mode)
            path = os.path.join(args.out_dir, f"rand_{i:06d}.txt")
            with open(path, "wb") as f:
                f.write(data)
        return

    for i in range(args.count):
        data = generate_one(rng, args.mode)
        if args.count == 1:
            sys.stdout.buffer.write(data)
        else:
            sys.stdout.buffer.write(f"--- CASE {i} ---\n".encode("utf-8") + data + b"\n")


if __name__ == "__main__":
    main()