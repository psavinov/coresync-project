import json

from flask import Blueprint

from db.connection import get_db
from decorator.returns_json import returns_json
from util.json_util import custom_json_util

bp = Blueprint("default_value", __name__)

# I-03.04: `/default_values` is an alias over `value_templates` for the current web app; the suggestions API
# (`/api/v1/suggestions/values`, I-03.06) replaces it. Removed with I-03.19.
DEPRECATION = {"Deprecation": "true", "Link": '</api/v1/suggestions/values>; rel="successor-version"'}


@bp.route("/default_values", methods=["GET"])
@returns_json
def get_default_values():
    templates = list(get_db().value_templates.find({"active": True}, {"i18n.en": 1}).sort("_id", 1))
    if templates:
        body = [{"_id": t["_id"], "template_key": t["_id"], "title": t["i18n"]["en"]["title"], "description": t["i18n"]["en"]["description"],
                 "keywords": t["i18n"]["en"].get("keywords", [])} for t in templates]
    else:   # not migrated yet: the legacy collection
        body = list(get_db().default_values.find({}))
    return json.dumps(body, default=custom_json_util), 200, DEPRECATION
