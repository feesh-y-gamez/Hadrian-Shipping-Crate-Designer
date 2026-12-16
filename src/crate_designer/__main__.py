"""`python -m crate_designer`: start the local server (DEP-01, DEP-02)."""

from __future__ import annotations

import sys

import uvicorn

from .config import load_settings
from .errors import ConfigError
from .logging_setup import setup_logging
from .storage.local import LocalFolderStore
from .web.app import create_app


def main() -> int:
    try:
        settings = load_settings()
    except ConfigError as exc:  # CFG-03: fail fast with the key
        print(exc.message, file=sys.stderr)
        return 2
    setup_logging(settings.runtime.log_dir)  # JSON lines to log_dir and the console (NFR-05)
    app = create_app(settings, LocalFolderStore(settings.runtime.blueprint_dir))
    print(f"Shipping Crate Designer on http://{settings.runtime.host}:{settings.runtime.port}")
    uvicorn.run(app, host=settings.runtime.host, port=settings.runtime.port, log_level="info")
    return 0


if __name__ == "__main__":
    sys.exit(main())
