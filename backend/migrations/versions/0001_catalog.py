from decimal import Decimal

import sqlalchemy as sa
from alembic import op

revision = "0001_catalog"
down_revision = None


def upgrade():
    categories = op.create_table(
        "categories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False, unique=True),
    )
    products = op.create_table(
        "products",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("category_id", sa.Integer(), sa.ForeignKey("categories.id"), nullable=False),
        sa.CheckConstraint("price >= 0"),
        sa.CheckConstraint("quantity >= 0"),
    )
    connection = op.get_bind()
    electronics = connection.execute(categories.insert().values(name="Electronics")).inserted_primary_key[0]
    accessories = connection.execute(categories.insert().values(name="Accessories")).inserted_primary_key[0]
    op.bulk_insert(products, [
        {"name": "Wireless Headphones", "price": Decimal("79.99"), "quantity": 18, "category_id": electronics},
        {"name": "Smart Watch", "price": Decimal("129.99"), "quantity": 12, "category_id": electronics},
        {"name": "Bluetooth Speaker", "price": Decimal("49.99"), "quantity": 24, "category_id": electronics},
        {"name": "Wireless Mouse", "price": Decimal("29.99"), "quantity": 30, "category_id": accessories},
    ])


def downgrade():
    op.drop_table("products")
    op.drop_table("categories")
