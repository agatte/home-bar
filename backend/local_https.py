"""Serve both Home Bar origins with one application, party lock and lifespan."""
import asyncio
import copy
import ssl
from ipaddress import IPv4Address, IPv4Network

import uvicorn


def validate_address(host, port):
    networks = ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")
    if not host or not any(IPv4Address(host) in IPv4Network(n) for n in networks):
        raise ValueError("Home Bar HTTPS needs a specific private IPv4 address")
    if not 1024 <= port <= 65535 or port in {8000, 8001, 8003, 8443}:
        raise ValueError("Choose a dedicated Home Bar HTTPS port")


def local_server(settings):
    host, port = settings.BAR_TLS_HOST, settings.BAR_TLS_PORT
    validate_address(host, port)
    cert, key = settings.BAR_TLS_CERTFILE, settings.BAR_TLS_KEYFILE
    if not cert or not key or not cert.is_absolute() or not key.is_absolute():
        raise ValueError("Configure absolute certificate and key paths for Home Bar HTTPS")
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(cert, key, password=lambda: b"")
    from backend.main import app

    config = uvicorn.Config(app, host="0.0.0.0", port=8001, workers=1, proxy_headers=False,
                            log_level=settings.LOG_LEVEL.lower())
    return LocalServer(config, host, port, context)


class LocalServer(uvicorn.Server):
    def __init__(self, config, host, port, context):
        super().__init__(config)
        self.address = (host, port)
        self.context = context

    async def startup(self, sockets=None):
        await super().startup(sockets=sockets)
        if not self.started:
            return
        # Share the already loaded app and lifecycle. Only the second socket uses TLS.
        config = copy.copy(self.config)
        config.ssl = self.context

        def protocol():
            return config.http_protocol_class(config=config, server_state=self.server_state,
                                              app_state=self.lifespan.state)

        host, port = self.address
        try:
            listener = await asyncio.get_running_loop().create_server(
                protocol, host=host, port=port, ssl=self.context, backlog=config.backlog)
        except OSError:
            await self.shutdown()
            raise
        self.servers.append(listener)
        config.app.state.install_url = f"https://{host}:{port}/settings"
