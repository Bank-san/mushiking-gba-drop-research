#!/usr/bin/env python3
"""Test the public CLI against a local authorized ROM without creating files."""
import csv
import io
import subprocess
import sys
from pathlib import Path


def main():
    if len(sys.argv) != 2:
        raise SystemExit("usage: python3 tests/check_extract.py /path/to/your-copy.gba")
    base = Path(__file__).resolve().parents[1]
    rom = sys.argv[1]
    script = base / "tools" / "extract_weights.py"

    def call(*args):
        return subprocess.run([sys.executable, "-B", str(script), *args],
                              check=False, text=True, capture_output=True,
                              encoding="utf-8")

    result = call(rom)
    assert result.returncode == 0, result.stderr
    expected = (base / "data" / "expected_totals.csv").read_text(encoding="utf-8")
    assert list(csv.reader(io.StringIO(result.stdout))) == list(csv.reader(io.StringIO(expected)))

    result = call("--format", "cards", rom)
    assert result.returncode == 0, result.stderr
    expected_cards = (base / "data" / "card_weights.csv").read_text(encoding="utf-8")
    assert list(csv.reader(io.StringIO(result.stdout))) == list(csv.reader(io.StringIO(expected_cards)))
    cards = list(csv.DictReader(io.StringIO(result.stdout)))
    assert len(cards) == 88
    assert {int(row["draw_id"]) for row in cards} == set(range(1, 43)) | set(range(48, 94))
    assert len({row["card_name"] for row in cards}) == 88
    gold = [row for row in cards if row["group"] == "bug200"]
    assert {int(row["draw_id"]) for row in gold} == {1, 2, 19, 29, 34, 40}
    assert all(row["weight_c"] == "5" for row in gold)
    for column in ("weight_a", "weight_b", "weight_c", "weight_d_unverified"):
        assert sum(int(row[column]) for row in cards) == 6000

    # Use an existing non-ROM file; no source file or test fixture is modified.
    bad = call(str(script))
    assert bad.returncode != 0
    assert not bad.stdout
    assert "ROM size" in bad.stderr

    print("PASS: verified input, 88 cards, expected aggregate, four totals and reject path")


if __name__ == "__main__":
    main()
