# Authentication and session tests (STRIDE: spoofing and elevation of privilege).
from conftest import ADMIN, USER, is_logged_in, login, query


def test_valid_login_starts_a_session(client):
    resp = login(client, *USER)
    assert resp.status_code == 302
    with client.session_transaction() as sess:
        assert sess.get("username") == "alice"


def test_wrong_password_is_rejected(client):
    login(client, "alice", "wrong-password")
    assert not is_logged_in(client)


def test_register_then_login(client, db_path):
    client.post("/register", data={"username": "bob", "password": "bob-pass"})
    assert query(db_path, "SELECT username FROM users WHERE username = ?", ("bob",))
    login(client, "bob", "bob-pass")
    with client.session_transaction() as sess:
        assert sess.get("username") == "bob"


def test_logout_clears_the_session(client):
    login(client, *USER)
    client.get("/logout")
    assert not is_logged_in(client)


def test_forged_username_cookie_is_ignored(client):
    # The old app trusted a plain 'username' cookie, so anyone could become admin.
    client.set_cookie("username", "admin")
    resp = client.get("/admin")
    assert resp.status_code == 302
    assert "/login" in resp.headers["Location"]


def test_normal_user_cannot_open_admin_panel(client):
    login(client, *USER)
    resp = client.get("/admin")
    assert resp.status_code == 302
    assert b"Admin Panel" not in resp.data


def test_admin_can_open_admin_panel(client):
    login(client, *ADMIN)
    resp = client.get("/admin")
    assert resp.status_code == 200
    assert b"Admin Panel" in resp.data


def test_protected_pages_need_login(client):
    for path in ("/add", "/become_seller", "/edit/1", "/delete/1", "/admin"):
        resp = client.get(path)
        assert resp.status_code == 302, path
        assert "/login" in resp.headers["Location"], path


def test_anonymous_user_cannot_delete_a_product(client, db_path):
    client.get("/delete/1")
    assert query(db_path, "SELECT id FROM products WHERE id = 1")


def test_normal_user_cannot_add_a_product(client, db_path):
    login(client, *USER)
    client.post("/add", data={"name": "Fake", "price": "1", "description": "x"})
    assert not query(db_path, "SELECT id FROM products WHERE name = 'Fake'")


def test_secret_key_is_not_hardcoded(client):
    # The original app shipped with this key in the source code.
    assert client.application.secret_key != "a-very-secret-and-unique-key"
