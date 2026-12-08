# Expense Share CSV

An analyst can calculate each expense's share of a CSV stream. The synthetic rows labels 10 and tape 30 produce 25.00% and 75.00% in that order. A bad final row leaves stdout empty.

[Run and verify the demo](#run-and-verify-the-demo)

## Run and verify the demo

Verified on Linux with CPython 3.12.3, pip 24.0, and setuptools 80.9.0. The build interpreter needs setuptools 68 or newer. The installed command uses only the Python standard library.

Open Bash in the checkout root and install a wheel into a temporary environment. The commands below run the installed CLI from outside the checkout.

```bash
PROJECT="$(pwd)"
RUN_DIR="$(mktemp -d)"
python3.12 -m pip wheel --no-build-isolation --no-deps --wheel-dir "$RUN_DIR" .
python3.12 -m venv "$RUN_DIR/venv"
. "$RUN_DIR/venv/bin/activate"
python -m pip install --no-index --no-deps "$RUN_DIR"/*.whl
cd "$RUN_DIR"
```

```bash
expense-share-csv < "$PROJECT/examples/expenses.csv" > shares.csv
printf '%s\n' 'item,share_percent' 'labels,25.00' 'tape,75.00' > expected.csv
diff -u expected.csv shares.csv
if printf '%s\n' 'item,amount' 'labels,10' 'tape,30' 'last,oops' | expense-share-csv > invalid.csv; then exit 1; else test "$?" -eq 2; fi
test ! -s invalid.csv
```

Read `item,amount` from stdin. Amounts are nonnegative decimals with up to two fractional digits, and the sum must be positive. Shares round independently to two decimal places, with ties rounded up, so their rounded sum can differ from 100.00%.

## Engineering decision

Writing a report while validating input can expose a partial table if the final row is invalid. The first pass validates and copies normalized rows into a temporary file while totaling cents. The second pass replays that file in input order. Memory use is independent of the number of rows.

See the [implementation](src/expense_share_csv.py) and the [regression tests](tests/test_cli.py).

## Run the tests

Run the full suite from the same temporary directory with its environment active.

```bash
python -m unittest discover -s "$PROJECT/tests" -v
```
