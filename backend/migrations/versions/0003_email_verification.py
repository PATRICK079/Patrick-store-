import sqlalchemy as sa
from alembic import op

revision = "0003_email_verification"
down_revision = "0002_storefront"


def upgrade():
    op.add_column("users", sa.Column("email_verified_at", sa.DateTime(timezone=True)))
    op.add_column("users", sa.Column("verification_digest", sa.String(64)))
    op.add_column("users", sa.Column("verification_expires_at", sa.DateTime(timezone=True)))
    op.add_column("users", sa.Column("verification_attempts", sa.Integer(), nullable=False, server_default="0"))


def downgrade():
    for column in ("verification_attempts", "verification_expires_at", "verification_digest", "email_verified_at"):
        op.drop_column("users", column)
