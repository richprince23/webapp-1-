# Cross-site scripting regression tests (Task D finding, CWE-79).
# User input must come back HTML-escaped, never as live markup.
from conftest import ADMIN, login

SCRIPT = "<script>alert(1)</script>"
IMG = "<img src=x onerror=alert(1)>"


def test_review_comment_is_escaped(client):
    login(client, "alice", "alice-test-pass")
    client.post("/product/1", data={"comment": IMG})
    page = client.get("/product/1").data
    assert IMG.encode() not in page
    assert b"&lt;img src=x onerror=alert(1)&gt;" in page


def test_username_is_escaped_on_home_page(client):
    client.post("/register", data={"username": SCRIPT, "password": "x"})
    login(client, SCRIPT, "x")
    page = client.get("/").data
    assert SCRIPT.encode() not in page
    assert b"&lt;script&gt;alert(1)&lt;/script&gt;" in page


def test_product_fields_are_escaped(client):
    login(client, *ADMIN)
    client.post("/add", data={"name": SCRIPT, "price": "1", "description": IMG})
    for path in ("/", "/product/2", "/admin"):
        page = client.get(path).data
        assert SCRIPT.encode() not in page, path
        assert IMG.encode() not in page, path
