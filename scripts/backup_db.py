"""Back up / restore the whole `custody` database as extended-JSON files (no mongodump needed).

Backup (reads MONGODB_URI_ADMIN from .env):
    python scripts/backup_db.py backup [--out backups/custody-YYYYmmdd]
Restore into a NEW cluster (set MONGODB_URI_ADMIN in .env to the new cluster first):
    python scripts/backup_db.py restore --src backups/custody-YYYYmmdd [--drop]

Run `python -m db.indexes` first on the new cluster so validators and indexes exist, then restore.
Restore inserts documents as-is (ledger entries keep their original _id/timestamps). Never prints secrets.
Vector indexes are not copied: db.indexes rebuilds them and Atlas re-embeds the summaries.
"""

from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from bson import json_util
from pymongo import MongoClient

sys.path.insert(0, ".")
from scripts._env import load_env  # noqa: E402

BATCH = 500


URI_ENV = "MONGODB_URI_ADMIN"  # override with --uri-env (e.g. MONGODB_URI_AGENT: read-only backup works with it)


def connect() -> tuple[MongoClient, str]:
    load_env()
    return MongoClient(os.environ[URI_ENV], serverSelectionTimeoutMS=20000), os.environ.get("MONGODB_DB", "custody")


def backup(out: Path) -> None:
    client, dbname = connect()
    db = client[dbname]
    out.mkdir(parents=True, exist_ok=True)
    for name in sorted(db.list_collection_names(authorizedCollections=True, nameOnly=True)):
        if name.startswith("system."):
            continue
        n = 0
        with (out / f"{name}.jsonl").open("w", encoding="utf-8") as f:
            for doc in db[name].find():
                f.write(json_util.dumps(doc) + "\n")
                n += 1
        print(f"  {name:<24} {n:>6} docs")
    print(f"backup written to {out.resolve()}")


def restore(src: Path, drop: bool) -> None:
    client, dbname = connect()
    db = client[dbname]
    for path in sorted(src.glob("*.jsonl")):
        name = path.stem
        coll = db[name]
        if drop:
            coll.delete_many({})
        batch, n = [], 0
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            batch.append(json_util.loads(line))
            if len(batch) >= BATCH:
                coll.insert_many(batch)
                n += len(batch)
                batch = []
        if batch:
            coll.insert_many(batch)
            n += len(batch)
        print(f"  {name:<24} {n:>6} docs restored")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("backup")
    b.add_argument("--out", default=f"backups/custody-{datetime.now():%Y%m%d-%H%M}")
    r = sub.add_parser("restore")
    r.add_argument("--src", required=True)
    r.add_argument("--drop", action="store_true", help="empty each target collection first")
    p.add_argument("--uri-env", default=URI_ENV)
    a = p.parse_args()
    URI_ENV = a.uri_env
    backup(Path(a.out)) if a.cmd == "backup" else restore(Path(a.src), a.drop)
