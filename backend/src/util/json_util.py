from datetime import datetime
from bson import json_util

def custom_json_util(obj):
    if isinstance(obj, datetime):
        return obj.strftime('%Y-%m-%dT%H:%M:%S')
    else:
        return json_util.default(obj)
