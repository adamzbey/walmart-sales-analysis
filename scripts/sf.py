"""Tiny Snowflake runner used by the shell scripts.

    python sf.py file  ../sql/01_bronze_load.sql     # run every statement in a file
    python sf.py query "select current_version()"     # run one statement, print a table
    python sf.py integration                           # print IAM user ARN + external id

Connects as $SF_USER with the RSA key at $SF_KEY_PATH. Any {{NAME}} in SQL is
replaced with the environment variable NAME (e.g. {{BUCKET}}, {{LOAD_DATE}}).
"""
import os
import re
import sys

import snowflake.connector
from cryptography.hazmat.primitives import serialization


def connect():
    with open(os.environ["SF_KEY_PATH"], "rb") as fh:
        key = serialization.load_pem_private_key(fh.read(), password=None)
    der = key.private_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    )
    return snowflake.connector.connect(
        account=os.environ["SF_ACCOUNT"],
        user=os.environ["SF_USER"],
        private_key=der,
        role=os.environ["SF_ROLE"],
        warehouse=os.environ["SF_WAREHOUSE"],
        database=os.environ["SF_DATABASE"],
        session_parameters={"TIMEZONE": "UTC"},
        server_session_keep_alive=False,
    )


def render(sql: str) -> str:
    return re.sub(r"\{\{(\w+)\}\}", lambda m: os.environ[m.group(1)], sql)


COPY_COLS = ("file", "status", "rows_loaded", "errors_seen")


def show(cur, max_rows=40):
    if cur.description is None:
        return
    cols = [c[0] for c in cur.description]
    rows = cur.fetchmany(max_rows)
    if "rows_parsed" in cols:  # COPY INTO result: keep it to one readable line per file
        keep = [cols.index(c) for c in COPY_COLS]
        cols = list(COPY_COLS)
        rows = [[r[i] for i in keep] for r in rows]
    if not rows:
        print("   (no rows)")
        return
    widths = [max(len(str(c)), *(len(str(r[i])) for r in rows)) for i, c in enumerate(cols)]
    line = lambda vals: "   " + " | ".join(str(v).ljust(w) for v, w in zip(vals, widths))
    print(line(cols))
    print("   " + "-+-".join("-" * w for w in widths))
    for r in rows:
        print(line(r))


def run_file(path):
    sql = render(open(path).read())
    con = connect()
    try:
        for cur in con.execute_string(sql, remove_comments=True):
            first = (cur.query or "").strip().split("\n")[0][:90]
            print(f"-- {first}")
            show(cur)
    finally:
        con.close()


def run_query(sql):
    con = connect()
    try:
        cur = con.cursor()
        cur.execute(render(sql))
        show(cur, max_rows=200)
    finally:
        con.close()


def integration():
    con = connect()
    try:
        cur = con.cursor()
        cur.execute("DESC INTEGRATION WALMART_S3_INT")
        props = {r[0]: r[2] for r in cur.fetchall()}
        print(props["STORAGE_AWS_IAM_USER_ARN"])
        print(props["STORAGE_AWS_EXTERNAL_ID"])
    finally:
        con.close()


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "file":
        run_file(sys.argv[2])
    elif mode == "query":
        run_query(sys.argv[2])
    elif mode == "integration":
        integration()
    else:
        sys.exit(f"unknown mode {mode}")
