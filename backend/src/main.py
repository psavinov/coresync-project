"""Entry point: `python main.py`, `flask --app main run` or `gunicorn main:app`."""
import os

from app_factory import create_app
from config import ConfigError

app = create_app()

LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}

if __name__ == "__main__":
    host = os.environ.get("HOST", "127.0.0.1")
    port = int(os.environ.get("PORT", "8000"))
    debug = app.config["debug"]
    # BE-22: the Werkzeug debugger allows arbitrary code execution, so never expose it.
    if debug and host not in LOOPBACK_HOSTS:
        raise ConfigError("Refusing to start the debugger on a non-loopback host.")
    app.run(host=host, port=port, debug=debug)
