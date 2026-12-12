# Basic functional tests: every public page loads and shows the right content.


def test_home_lists_products(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert b"Stylish Mug" in resp.data


def test_public_pages_load(client):
    for path in ("/about", "/login", "/register"):
        assert client.get(path).status_code == 200, path


def test_product_page_loads(client):
    resp = client.get("/product/1")
    assert resp.status_code == 200
    assert b"Stylish Mug" in resp.data


def test_missing_product_redirects_home(client):
    resp = client.get("/product/999")
    assert resp.status_code == 302
    assert resp.headers["Location"].endswith("/")


def test_unknown_route_is_404(client):
    assert client.get("/does-not-exist").status_code == 404
