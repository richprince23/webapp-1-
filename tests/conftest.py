# Shared test setup for the shop app.
# Every test gets its own throwaway SQLite database, so tests never touch
# database.db and can run in any order.
import importlib
import os
import sqlite3
import sys
from pathlib import Path

import pytest

# APP_DIR lets the same tests run against another copy of the app,
# for example the vulnerable Task D target, to prove the tests catch the bugs.
APP_DIR = Path(os.environ.get("APP_DIR", Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(APP_DIR))

ADMIN = ("admin", "admin-test-pass")
USER = ("alice", "alice-test-pass")


@pytest.fixture
def db_path(tmp_path, monkeypatch):
    path = tmp_path / "test.db"
    conn = sqlite3.connect(path)
    conn.executescript((APP_DIR / "schema.sql").read_text())
    conn.execute("INSERT INTO users (username, password, is_admin) VALUES (?, ?, 1)", ADMIN)
    conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", USER)
    conn.execute(
        "INSERT INTO products (name, price, description, seller_name) VALUES (?, ?, ?, ?)",
        ("Stylish Mug", 9.99, "A ceramic mug.", "admin"),
    )
    conn.commit()
    conn.close()
    monkeypatch.setenv("DB_PATH", str(path))
    return path


@pytest.fixture
def client(db_path):
    shop = importlib.import_module("app")
    shop.app.config.update(TESTING=True)
    with shop.app.test_client() as test_client:
        yield test_client


def login(client, username, password):
    return client.post("/login", data={"username": username, "password": password})


def is_logged_in(client):
    # Works for any version of the app: a logged-in user sees a Logout link.
    return b"Logout" in client.get("/").data


def query(db_path, sql, params=()):
    conn = sqlite3.connect(db_path)
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()
