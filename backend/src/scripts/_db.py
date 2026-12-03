"""Database connection for the operator CLIs, from the same config as the API."""
from pymongo import MongoClient

from config import load_config


def connect():
    config = load_config()
    client = MongoClient(config["mongo_uri"], serverSelectionTimeoutMS=int(config.get("mongo_timeout_ms", 5000)))
    return client.get_database(config["database_name"])
