import json
from decimal import Decimal
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision = "0002_storefront"
down_revision = "0001_catalog"

catalog_file = Path(__file__).with_name("catalog_products.json")


def upgrade():
    op.add_column("products", sa.Column("image_path", sa.String(240)))
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("password_hash", sa.String(255), nullable=False),
    )
    connection = op.get_bind()
    categories = sa.table("categories", sa.column("id", sa.Integer), sa.column("name"))
    products = sa.table("products", sa.column("name"), sa.column("price", sa.Numeric),
                        sa.column("quantity", sa.Integer), sa.column("category_id", sa.Integer),
                        sa.column("image_path"))
    catalog = json.loads(catalog_file.read_text())
    category_ids = dict(connection.execute(sa.select(categories.c.name, categories.c.id)).tuples().all())
    for name in ("Home & Living", "Sports"):
        if name not in category_ids:
            result = connection.execute(categories.insert().values(name=name).returning(categories.c.id))
            category_ids[name] = result.scalar_one()
    for name, image_path in catalog["featured"].items():
        connection.execute(products.update().where(products.c.name == name).values(image_path=image_path))
    op.bulk_insert(products, [
        {"name": row["name"], "price": Decimal(row["price"]), "quantity": row["quantity"],
         "category_id": category_ids[row["category"]], "image_path": row["image_path"]}
        for row in catalog["products"]
    ])


def downgrade():
    catalog = json.loads(catalog_file.read_text())
    products = sa.table("products", sa.column("image_path"))
    paths = [row["image_path"] for row in catalog["products"]]
    op.execute(products.delete().where(products.c.image_path.in_(paths)))
    categories = sa.table("categories", sa.column("id"), sa.column("name"))
    product_categories = sa.table("products", sa.column("category_id"))
    op.execute(categories.delete().where(
        categories.c.name.in_(("Home & Living", "Sports")),
        ~sa.exists(sa.select(1).where(product_categories.c.category_id == categories.c.id)),
    ))
    op.drop_column("products", "image_path")
    op.drop_table("users")
