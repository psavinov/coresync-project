"""Plan prices (B-045): the Advanced and Premium role descriptions move to the deck's $2.99 / $7.99 a month.
Re-running the role seed updates roles still owned by the seed and leaves admin-edited ones alone. Idempotent."""
from rbac.seed import seed


def up(db):
    seed(db)


def down(db):
    """Role data may hold admin edits: leave it."""
