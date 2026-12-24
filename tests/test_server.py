import http.client
import json
import threading

import pytest

from digikam_statistics.server import Server


@pytest.fixture
def request_(app):
    server = Server(app, 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    port = server.server_address[1]

    def send(method, path, body=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
        values = {"Host": f"127.0.0.1:{port}"} | {k.replace("_", "-"): v for k, v in headers.items()}
        if body is not None:
            values.setdefault("Content-Type", "application/json")
        connection.request(method, path, None if body is None else json.dumps(body), values)
        response = connection.getresponse()
        raw = response.read()
        connection.close()
        return response.status, raw

    yield send
    server.shutdown()
    server.server_close()


def test_pages_and_api(request_):
    for path in ("/", "/app.js", "/charts.js", "/style.css", "/icon.svg", "/api/state", "/api/links", "/api/countries",
                 "/api/section/faces?from=2010&to=2020", "/api/search?q=ber"):
        assert request_("GET", path)[0] == 200, path
    for path in ("/fehlt", "/../server.py", "/%2e%2e/server.py", "/api/section/section", "/api/person/99999"):
        assert request_("GET", path)[0] == 404, path
    assert request_("GET", "/api/section/faces?from=abc")[0] == 400


def test_foreign_sites_are_rejected(request_, app):
    assert request_("GET", "/api/state", Host="evil.example:80")[0] == 403
    assert request_("POST", "/api/link-certain", {}, Origin="http://evil.example")[0] == 403
    assert request_("POST", "/api/link-certain", {}, Content_Type="text/plain")[0] == 400
    assert not app.links.links


def test_linking(request_, app):
    ids = {name: tag for tag, name in app.library.persons.items()}
    assert request_("POST", "/api/link", {"person": ids["Tim"], "handle": "_tim", "status": "linked"})[0] == 200
    status, raw = request_("GET", f"/api/person/{ids['Tim']}")
    assert status == 200 and json.loads(raw)["gramps"]["relation"] == "Cousin"
    assert request_("POST", "/api/home", {"handle": "_emma"})[0] == 200
    assert json.loads(request_("GET", "/api/state")[1])["gramps"]["home"]["name"] == "Emma Hoffmann"
    for path, body in [("/api/link", {"person": "x"}), ("/api/home", {"handle": "_x"}), ("/api/settings", {"gramps": "/fehlt"}),
                       ("/api/settings", {"gramps": 5}), ("/api/link", [])]:
        assert request_("POST", path, body)[0] == 400, body
