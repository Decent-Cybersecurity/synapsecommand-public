import threading
import zipfile
from http.server import BaseHTTPRequestHandler, HTTPServer
from io import BytesIO

import pytest

from synapse_tak_bridge import cli, events, mission
from synapse_tak_bridge.transport import Credentials


@pytest.fixture
def package(tmp_path):
    note = tmp_path / "note.txt"
    note.write_text("demonstration")
    marker = tmp_path / "report.cot"
    marker.write_bytes(events.chat("uid", "Lake", "Room", "Hello", 1, 2))
    path = tmp_path / "demo.zip"
    path.write_bytes(mission.pack("Demo", [note, marker]))
    return path


def test_manifest_and_offer(package):
    info = mission.inspect(package.read_bytes())
    assert info["name"] == "Demo"
    assert info["files"] == ["files/0/note.txt", "files/1/report.cot"]
    msg = events.offer(
        "uid",
        "Lake",
        package.name,
        "https://example.org/Marti/file",
        info["size"],
        info["digest"],
        1,
        2,
    )
    received = events.incoming(msg)
    assert received["kind"] == "offer" and received["fileshare"]["sha256"] == info["digest"]


@pytest.mark.parametrize("bad", ["../note", "/note", "a\\note", "a//note", "x:note"])
def test_no_unsafe_package_paths(package, bad):
    data = BytesIO(package.read_bytes())
    with zipfile.ZipFile(data, "a") as archive:
        archive.writestr(bad, b"invalid")
    with pytest.raises(ValueError):
        mission.inspect(data.getvalue())


def test_manifest_must_match(package):
    data = BytesIO(package.read_bytes())
    with zipfile.ZipFile(data, "a") as archive:
        archive.writestr("unlisted.txt", b"invalid")
    with pytest.raises(ValueError, match="manifest"):
        mission.inspect(data.getvalue())


@pytest.mark.parametrize(
    "url",
    [
        "http://example.org/Marti/file",
        "https://elsewhere.org/Marti/x",
        "https://example.org:8443/Marti/x",
        "https://example.org/other",
        "https://example.org/Marti/../outside",
    ],
)
def test_origin_boundary(url):
    client = mission.Marti("https://example.org", Credentials())
    with pytest.raises(ValueError):
        client.download(url, "a" * 64, 100)


def test_https_upload_and_download(package, certificates):
    data = package.read_bytes()
    ctx, credentials = certificates
    requests = []

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            requests.append((self.path, self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()
            self.wfile.write((server_url + "/Marti/sync/content?hash=demo").encode())

        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(data)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        server_url = f"https://127.0.0.1:{server.server_port}"
        thread = threading.Thread(target=server.serve_forever)
        thread.start()
        try:
            client = mission.Marti(server_url, credentials)
            info = client.upload(package, "u1")
            assert requests[0][0].startswith("/Marti/sync/missionupload?hash=")
            assert b'name="assetfile"' in requests[0][1] and data in requests[0][1]
            assert client.download(info["url"], info["digest"], len(data)) == data
            with pytest.raises(ValueError, match="digest"):
                client.download(info["url"], "0" * 64, len(data))
        finally:
            server.shutdown()
            thread.join(timeout=5)


def test_package_cli_does_not_overwrite(package, tmp_path):
    data = package.read_bytes()
    assert cli.main(["inspect", str(package)]) == 0
    assert cli.main(["pack", str(package), "--name", "Demo", str(tmp_path / "note.txt")]) == 1
    assert package.read_bytes() == data
