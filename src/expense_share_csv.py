"""Calculate expense shares from a validated CSV stream."""

import argparse
import csv
import re
import sys
from tempfile import TemporaryFile


def validate_and_copy(source, spool):
    """Validate the entire input and copy each normalized expense to the spool."""
    reader = csv.reader(source, strict=True)
    if next(reader, None) != ["item", "amount"]:
        raise ValueError("expected CSV header: item,amount")
    writer = csv.writer(spool, lineterminator="\n")
    total = 0
    for row in reader:
        if len(row) != 2 or not row[0].strip():
            raise ValueError(f"line {reader.line_num}: expected a nonempty item and amount")
        item, amount = row
        if not re.fullmatch(r"[0-9]{1,12}(?:\.[0-9]{1,2})?", amount):
            raise ValueError(f"line {reader.line_num}: expected a nonnegative amount with up to two decimals")
        units, _, fraction = amount.partition(".")
        cents = int(units) * 100 + int(fraction.ljust(2, "0"))
        total += cents
        writer.writerow((item, cents))
    if total == 0:
        raise ValueError("total amount must be positive")
    return total


def write_shares(spool, total, output):
    """Replay validated rows and round percentage shares to two decimal places."""
    spool.seek(0)
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(("item", "share_percent"))
    for item, cents in csv.reader(spool):
        hundredths, remainder = divmod(int(cents) * 10_000, total)
        rounded = hundredths + (remainder * 2 >= total)
        whole, fraction = divmod(rounded, 100)
        writer.writerow((item, f"{whole}.{fraction:02d}"))


def report(source, output):
    """Keep the temporary file open for both passes and close it on every exit."""
    with TemporaryFile(mode="w+t", encoding="utf-8", newline="") as spool:
        total = validate_and_copy(source, spool)
        write_shares(spool, total, output)


def main():
    """Read expenses from stdin and write the share table to stdout."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    sys.stdin.reconfigure(newline="")
    try:
        report(sys.stdin, sys.stdout)
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
