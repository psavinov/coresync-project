import json
from util.json_util import custom_json_util
from db.connection import get_db
from decorator.returns_json import returns_json
from flask import Blueprint

bp = Blueprint("default_value", __name__)

@bp.route("/default_values", methods=["GET"])
@returns_json
def get_default_values():
    default_values = get_db().default_values.find({})

    return json.dumps(list(default_values), default=custom_json_util)
