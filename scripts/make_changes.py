"""Make a second, slightly different drop of the source files to prove SCD1 and SCD2.

Changes (and what each should do in gold):
  stores.csv      store 30 type C -> B          SCD1: walmart_store_dim rows overwritten, insert_date kept
  department.csv  3 weekly-sales corrections    SCD2: 3 fact rows get a new version
  fact.csv        store 1, 2012-10-26 CPI fix   SCD2: every dept of store 1 that week gets a new version

Usage: python make_changes.py <in dir> <out dir>
"""
import csv
import os
import sys

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
SALES_FIX = {("1", "1", "2012-10-26"): "28500.00",
             ("20", "92", "2012-10-26"): "190000.00",
             ("45", "98", "2012-10-26"): "1100.00"}


def rewrite(name, fix):
    changed = 0
    with open(f"{src}/{name}") as fi, open(f"{out}/{name}", "w", newline="") as fo:
        r, w = csv.reader(fi), csv.writer(fo, lineterminator="\n")
        w.writerow(next(r))
        for row in r:
            new = fix(row)
            changed += new != row
            w.writerow(new)
    print(f"   {name:<15} {changed} row(s) changed")


def stores(row):
    return [row[0], "B", row[2]] if row[0] == "30" else row


def dept(row):
    key = (row[0], row[1], row[2])
    return [row[0], row[1], row[2], SALES_FIX[key], row[4]] if key in SALES_FIX else row


def fact(row):
    if row[0] == "1" and row[1] == "2012-10-26":
        row = list(row)
        row[9] = "223.5000000"  # CPI restated
    return row


rewrite("stores.csv", stores)
rewrite("department.csv", dept)
rewrite("fact.csv", fact)
