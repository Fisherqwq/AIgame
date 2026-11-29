from __future__ import annotations

import copy
import time

from alembic import op
import sqlalchemy as sa

from arena.config import snapshot_digest
from arena.db import ParameterVersion

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().config.attributes["store"] != "game":
        return
    connection = op.get_bind()
    table = ParameterVersion.__table__
    previous = connection.execute(sa.select(table).order_by(table.c.id.desc()).limit(1)).mappings().first()
    if previous is None or "search_mode" in previous["snapshot"]:
        return
    snapshot = copy.deepcopy(previous["snapshot"])
    snapshot["search_mode"] = "native"
    connection.execute(table.insert().values(snapshot=snapshot, digest=snapshot_digest(snapshot), created_at=time.time()))


def downgrade():
    raise RuntimeError("Destructive schema rollback requires an explicit database restoration")
