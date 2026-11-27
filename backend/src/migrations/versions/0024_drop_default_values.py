"""I-03.19 contract step: drop the legacy English-only `default_values` catalogue. The value templates
(`value_templates`, I-03.02/03) replaced it, and `GET /default_values` is gone."""


def up(db):
    db.drop_collection("default_values")


def down(db):
    # Nothing to restore: the catalogue lives in `value_templates` (seeded from content/suggestions by 0011).
    pass
