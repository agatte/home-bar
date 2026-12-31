#!/usr/bin/env python3
"""Home Bar — Single entry point."""
import uvicorn

from backend.config import settings


def main() -> None:
    """Start the Home Bar server."""
    if any((settings.BAR_TLS_HOST, settings.BAR_TLS_CERTFILE, settings.BAR_TLS_KEYFILE)):
        from backend.local_https import local_server

        local_server(settings).run()
        return
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8001,
        reload=settings.APP_ENV == "development",
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    main()
