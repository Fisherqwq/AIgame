from alembic import op
from arena.db import Base, AuthBase

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    metadata = Base.metadata if op.get_context().config.attributes["store"] == "game" else AuthBase.metadata
    metadata.create_all(op.get_bind())


def downgrade():
    raise RuntimeError("Destructive schema rollback requires an explicit database restoration")
