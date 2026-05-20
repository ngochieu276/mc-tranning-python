from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "9f9a0a9bf46b"
down_revision: str | None = "432881f29470"
branch_labels: str | None = None
depends_on: str | None = None


def upgrade() -> None:
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.add_column(
        "user",
        sa.Column(
            "id_uuid",
            postgresql.UUID(as_uuid=True),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
    )
    op.execute('UPDATE "user" SET id_uuid = gen_random_uuid() WHERE id_uuid IS NULL')

    op.drop_constraint("pk_user", "user", type_="primary")
    op.drop_column("user", "id")
    op.alter_column("user", "id_uuid", new_column_name="id")
    op.create_primary_key("pk_user", "user", ["id"])

    op.execute("DROP SEQUENCE IF EXISTS user_id_seq")


def downgrade() -> None:
    op.execute("CREATE SEQUENCE IF NOT EXISTS user_id_seq")

    op.add_column(
        "user",
        sa.Column(
            "id_int",
            sa.Integer(),
            server_default=sa.text("nextval('user_id_seq')"),
            nullable=False,
        ),
    )
    op.execute('UPDATE "user" SET id_int = nextval(\'user_id_seq\') WHERE id_int IS NULL')

    op.drop_constraint("pk_user", "user", type_="primary")
    op.drop_column("user", "id")
    op.alter_column("user", "id_int", new_column_name="id")
    op.create_primary_key("pk_user", "user", ["id"])
