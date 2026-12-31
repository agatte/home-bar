"""Private listener, shared lifecycle and PWA asset contracts."""
import asyncio
import json
import shutil
import socket
import ssl
import struct
import subprocess
from pathlib import Path
from types import SimpleNamespace

import httpx
import pytest
from fastapi import FastAPI, Request

from backend.local_https import local_server, validate_address


@pytest.mark.parametrize("host,port", [
    ("0.0.0.0", 8444), ("8.8.8.8", 8444), ("example.org", 8444),
    ("127.0.0.1", 8443), ("127.0.0.1", 8001), ("127.0.0.1", 65536),
])
def test_listener_rejects_invalid_configuration(host, port):
    with pytest.raises(ValueError):
        validate_address(host, port)


def test_assets():
    public = Path(__file__).resolve().parents[2] / "frontend" / "public"
    data = json.loads((public / "manifest.webmanifest").read_text())
    assert data["display"] == "standalone" and data["start_url"] == "/suggestions"
    assert data["scope"] == data["id"] == "/"
    assert {"192x192", "512x512"} <= {i["sizes"] for i in data["icons"]}
    for n in (180, 192, 512):
        image = (public / f"bar-{n}.png").read_bytes()
        assert struct.unpack(">II", image[16:24]) == (n, n)


async def test_shared_local_https(monkeypatch, tmp_path):
    openssl = shutil.which("openssl") or "C:/Program Files/Git/mingw64/bin/openssl.exe"
    if not Path(openssl).is_file():
        pytest.skip("Local TLS fixture needs OpenSSL")
    cert, key = tmp_path / "test.pem", tmp_path / "test.key"
    subprocess.run([openssl, "req", "-x509", "-newkey", "rsa:2048", "-nodes",
                    "-subj", "/CN=localhost", "-addext", "subjectAltName=IP:127.0.0.1",
                    "-days", "1", "-out", str(cert), "-keyout", str(key)], check=True, capture_output=True)
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    app = FastAPI()
    app.state.visits = 0

    @app.get("/")
    async def ping(request: Request):
        app.state.visits += 1
        return [request.url.scheme, app.state.visits, app.state.install_url]

    monkeypatch.setattr("backend.main.app", app)
    server = local_server(SimpleNamespace(
        BAR_TLS_HOST="127.0.0.1", BAR_TLS_PORT=port, BAR_TLS_CERTFILE=cert,
        BAR_TLS_KEYFILE=key, LOG_LEVEL="error"))
    server.config.host = "127.0.0.1"
    server.config.port = 0
    task = asyncio.create_task(server.serve())
    try:
        for _ in range(100):
            if task.done() or hasattr(app.state, "install_url"):
                break
            await asyncio.sleep(.02)
        http = server.servers[0].sockets[0].getsockname()[1]
        origin = f"https://127.0.0.1:{port}"
        async with httpx.AsyncClient(verify=ssl.create_default_context(cafile=str(cert)), trust_env=False) as client:
            assert (await client.get(f"http://127.0.0.1:{http}/")).json() == ["http", 1, origin + "/settings"]
            assert (await client.get(origin)).json() == ["https", 2, origin + "/settings"]
    finally:
        server.should_exit = True
        await task
