# SQL injection regression tests (Task D finding, OWASP A05 Injection).
# Each payload worked against the original app; they must all fail now.
import pytest

from conftest import is_logged_in, login, query

LOGIN_BYPASS = [
    ("admin' --", "anything"),
    ("' OR '1'='1' --", "anything"),
    ("admin", "' OR '1'='1"),
]


@pytest.mark.parametrize("username,password", LOGIN_BYPASS)
def test_login_bypass_payloads_fail(client, username, password):
    login(client, username, password)
    assert not is_logged_in(client)


def test_register_payload_is_stored_as_plain_text(client, db_path):
    payload = "evil'); DROP TABLE users; --"
    client.post("/register", data={"username": payload, "password": "x"})
    # The users table still exists and the payload is just a username.
    assert query(db_path, "SELECT username FROM users WHERE username = ?", (payload,))


def test_review_payload_is_stored_as_plain_text(client, db_path):
    login(client, "alice", "alice-test-pass")
    payload = "nice'); DELETE FROM products; --"
    client.post("/product/1", data={"comment": payload})
    assert query(db_path, "SELECT id FROM products WHERE id = 1")
    assert query(db_path, "SELECT comment FROM reviews WHERE comment = ?", (payload,))
