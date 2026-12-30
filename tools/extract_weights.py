#!/usr/bin/env python3
"""Extract factual card-weight metadata from a privately supplied, verified ROM."""
import argparse
import csv
import hashlib
import struct
import sys
from collections import Counter
from pathlib import Path

ROM_SIZE = 32 * 1024 * 1024
ROM_SHA256 = "44e5793ffd95dd1701e67b1401816637e7aeef8982d352d9c5c11dc6897d5853"
TABLE = 0x8AA6B4
NAME_TABLE = 0x899D7C
NAME_ROW_SIZE = 44
ROM_BASE = 0x08000000
COLUMN_NAMES = ("weight_a", "weight_b", "weight_c", "weight_d_unverified")
GROUPS = ("bug100", "bug120", "bug140", "bug160", "bug180", "bug200",
          "normal_move", "ultimate_move")
EXPECTED = (
    (9, 873, 828, 783, 549),
    (9, 873, 828, 783, 549),
    (6, 582, 552, 522, 366),
    (6, 96, 288, 480, 1440),
    (6, 36, 108, 180, 540),
    (6, 6, 18, 30, 90),
    (36, 3514, 3318, 3132, 2196),
    (10, 20, 60, 90, 270),
)


def validate_rom(data: bytes) -> None:
    if len(data) != ROM_SIZE:
        raise ValueError("ROM size is not 32 MiB")
    if hashlib.sha256(data).hexdigest() != ROM_SHA256:
        raise ValueError("ROM SHA-256 differs from the verified revision")
    if data[0xAC:0xB0] != b"BK6J" or data[0xBC] != 0:
        raise ValueError("ROM header differs from BK6J revision 0")


def name_at(data: bytes, p: int) -> str:
    offset = struct.unpack_from("<I", data, p)[0] - ROM_BASE
    if not 0 <= offset < len(data):
        raise ValueError("invalid name pointer")
    end = data.find(b"\0", offset, min(len(data), offset + 128))
    if end < 0:
        raise ValueError("unterminated card name")
    name = data[offset:end].decode("cp932")
    if not name or any(ord(char) < 32 or ord(char) == 127 for char in name):
        raise ValueError("invalid card name")
    return name


def read_cards(data: bytes):
    """Return named weights; validate the precise input before any extraction."""
    validate_rom(data)
    weights = [struct.unpack_from("<4I", data, TABLE + i * 16)
               for i in range(94)]
    if tuple(map(sum, zip(*weights))) != (6000,) * 4:
        raise ValueError("unexpected weight sums")
    if {i for i, row in enumerate(weights) if not any(row)} != {0, 43, 44, 45, 46, 47}:
        raise ValueError("unexpected zero-weight rows")
    rows = []
    for i, row in enumerate(weights):
        if not any(row):
            continue
        record = i if i <= 42 else i + 2
        p = NAME_TABLE + record * NAME_ROW_SIZE
        if i <= 42:
            strength = struct.unpack_from("<H", data, p + 6)[0]
            group = f"bug{strength}"
        else:
            group = "ultimate_move" if i >= 84 else "normal_move"
        if group not in GROUPS:
            raise ValueError("unexpected card group")
        rows.append((i, name_at(data, p), group, *row))
    if len(rows) != 88 or len({row[1] for row in rows}) != 88:
        raise ValueError("unexpected card count or duplicate card names")
    return rows


def aggregate(rows):
    result = []
    counts = Counter(row[2] for row in rows)
    for group in GROUPS:
        sums = tuple(sum(row[col + 3] for row in rows if row[2] == group)
                     for col in range(4))
        result.append((group, counts[group], *sums))
    if tuple(row[1:] for row in result) != EXPECTED:
        raise ValueError("aggregate differs from verified reference totals")
    return result


def run(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="path to your own verified ROM")
    parser.add_argument("--format", choices=("aggregate", "cards"), default="aggregate")
    args = parser.parse_args(argv)
    try:
        if args.rom.stat().st_size != ROM_SIZE:
            raise ValueError("ROM size is not 32 MiB")
        data = args.rom.read_bytes()
        cards = read_cards(data)
        grouped = aggregate(cards)
    except OSError:
        parser.exit(2, "error: unable to read ROM\n")
    except (ValueError, UnicodeError, struct.error) as err:
        parser.exit(2, f"error: {err}\n")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    if args.format == "aggregate":
        writer.writerow(("group", "card_count", *COLUMN_NAMES))
        writer.writerows(grouped)
    else:
        writer.writerow(("draw_id", "card_name", "group", *COLUMN_NAMES))
        writer.writerows(cards)
    return 0


if __name__ == "__main__":
    raise SystemExit(run())
