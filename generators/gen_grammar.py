#!/usr/bin/env python3
import argparse
import os
import random
import sys

VALID_NAMES = ["Ana", "Marko", "Ana Horvat", "Ivan Peric", "Luka Kos"]
VALID_ROLES = ["admin", "user", "guest"]
INVALID_TYPE_VALUES = {
    "NAME": ["12345", "9999999999999999999999999999999999999999", "!!!@@@###", ""],
    "ID": ["abc", "nije_broj", "-100", "99999", "3.14", ""],
    "EMAIL": ["12345", "bez_at_znaka", "dva@@at.hr", "a@b", ""],
    "ROLE": ["123", "true", "superuser", "root", ""],
}


def make_valid_fields(rng: random.Random) -> dict[str, str]:
    num = rng.randint(1, 9999)
    user_part = rng.choice(["ana", "marko", "ivan", "korisnik"])
    domain_part = rng.choice(["foi.hr", "gmail.com", "test.local"])
    return {
        "NAME": rng.choice(VALID_NAMES),
        "ID": str(num),
        "EMAIL": f"{user_part}{num}@{domain_part}",
        "ROLE": rng.choice(VALID_ROLES),
    }


def apply_missing_field(fields: dict[str, str], rng: random.Random) -> list[tuple[str, str]]:
    drop_key = rng.choice(["ROLE", "NAME", "ID", "EMAIL"])
    return [(k, v) for k, v in fields.items() if k != drop_key]


def apply_wrong_type(fields: dict[str, str], rng: random.Random) -> list[tuple[str, str]]:
    target = rng.choice(["NAME", "ID", "EMAIL", "ROLE"])
    items = list(fields.items())
    for idx, (k, _) in enumerate(items):
        if k == target:
            items[idx] = (k, rng.choice(INVALID_TYPE_VALUES[target]))
    return items


def apply_duplicate_field(fields: dict[str, str], rng: random.Random) -> list[tuple[str, str]]:
    available_keys = [k for k in ["NAME", "ID", "EMAIL", "ROLE"] if k in fields]
    dup_key = rng.choice(available_keys) if available_keys else rng.choice(["NAME", "ID", "EMAIL", "ROLE"])
    items = list(fields.items())
    candidates = list(INVALID_TYPE_VALUES[dup_key])
    if dup_key in fields:
        candidates.append(fields[dup_key])
    extra_val = rng.choice(candidates)
    insert_pos = rng.randint(0, len(items))
    items.insert(insert_pos, (dup_key, extra_val))
    return items


def apply_two_errors(fields: dict[str, str], rng: random.Random) -> list[tuple[str, str]]:
    mutators = [apply_missing_field, apply_wrong_type, apply_duplicate_field]
    m1, m2 = rng.sample(mutators, 2)
    items = m1(fields, rng)
    base_after_m1 = {k: v for k, v in items}
    items2 = m2(base_after_m1, rng)
    combined = items + [kv for kv in items2 if kv not in items]
    return combined[:6]


def render_record(items: list[tuple[str, str]], rng: random.Random, valid_only: bool) -> bytes:
    if not valid_only and rng.random() < 0.75:
        rng.shuffle(items)
    lines = [f"{k}:{v}" for k, v in items]
    ending = "\n" if rng.random() < 0.8 else ""
    return ("\n".join(lines) + ending).encode("utf-8")


def generate_one(rng: random.Random, violation: str = "auto") -> bytes:
    fields = make_valid_fields(rng)
    mode = rng.choice(["valid", "missing", "type", "duplicate", "two_errors"]) if violation == "auto" else violation

    if mode == "valid":
        return render_record(list(fields.items()), rng, valid_only=True)
    if mode == "missing":
        return render_record(apply_missing_field(fields, rng), rng, valid_only=False)
    if mode == "type":
        return render_record(apply_wrong_type(fields, rng), rng, valid_only=False)
    if mode == "duplicate":
        return render_record(apply_duplicate_field(fields, rng), rng, valid_only=False)
    if mode == "two_errors":
        return render_record(apply_two_errors(fields, rng), rng, valid_only=False)
    return render_record(list(fields.items()), rng, valid_only=True)


def main() -> None:
    ap = argparse.ArgumentParser(description="Gramaticki generator ulaza s povredama pravila")
    ap.add_argument("--seed", type=int, default=None, help="Seed za ponovljivost")
    ap.add_argument("--count", type=int, default=1, help="Broj ulaza za generirati")
    ap.add_argument("--out-dir", type=str, default=None, help="Mapa za spremanje datoteka")
    ap.add_argument(
        "--violation",
        choices=["auto", "valid", "missing", "type", "duplicate", "two_errors"],
        default="auto",
        help="Vrsta gramaticke povrede",
    )
    args = ap.parse_args()

    rng = random.Random(args.seed)

    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        for i in range(args.count):
            data = generate_one(rng, args.violation)
            path = os.path.join(args.out_dir, f"gram_{i:06d}.txt")
            with open(path, "wb") as f:
                f.write(data)
        return

    for i in range(args.count):
        data = generate_one(rng, args.violation)
        if args.count == 1:
            sys.stdout.buffer.write(data)
        else:
            sys.stdout.buffer.write(f"--- CASE {i} ---\n".encode("utf-8") + data + b"\n")


if __name__ == "__main__":
    main()