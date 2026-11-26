"""Events service entry point (I-08.08): the same codebase, only the `/events/*` blueprint.

    gunicorn -k gevent --worker-connections 2000 -w 1 --bind 0.0.0.0:8001 events_app:app

The load balancer / reverse proxy routes `/events/*` here (I-08.19), with buffering off. Locally without Redis,
`python main.py` serves `/events/*` from the API process instead (in-process pub/sub).
"""
from app_factory import create_app

app = create_app(service="events")
