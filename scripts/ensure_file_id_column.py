#!/usr/bin/env python3
"""
Simple migration helper: ensures `file_id` column exists on `posts` table in SQLite.
Usage: python scripts/ensure_file_id_column.py [path/to/db]
If no DB path is given, uses ./test.db
"""
import sqlite3
import sys
import os


def ensure_file_id(db_path: str) -> None:
    if not os.path.exists(db_path):
        print(f"Database not found: {db_path}")
        return
    conn = sqlite3.connect(db_path)
    try:
        cur = conn.cursor()
        cur.execute("PRAGMA table_info(posts)")
        cols = [r[1] for r in cur.fetchall()]
        print('existing columns:', cols)
        if 'file_id' not in cols:
            print('Adding file_id column...')
            cur.execute("ALTER TABLE posts ADD COLUMN file_id TEXT")
            conn.commit()
            print('Added column file_id')
        else:
            print('file_id already present')
    finally:
        conn.close()


if __name__ == '__main__':
    db = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.getcwd(), 'test.db')
    ensure_file_id(db)
