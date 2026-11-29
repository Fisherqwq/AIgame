from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_context().config.attributes["store"] != "game":
        return
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("rooms")}
    if "watch_cipher" not in columns:
        op.add_column("rooms", sa.Column("watch_cipher", sa.Text(), nullable=True))


def downgrade():
    raise RuntimeError("Destructive schema rollback requires an explicit database restoration")
