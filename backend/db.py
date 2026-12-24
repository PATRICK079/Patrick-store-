try:
    import os as _tk_os
    import tracekestrel as _tk
    _tk_endpoint = 'https://tracekestrel.onrender.com' + "/sdk/service/bc8a07b30311c3855f97fa6c"
    _tk.init(runtime="Python script", endpoint=_tk_endpoint)
except Exception:
    import logging as _tk_logging
    _tk_logging.getLogger(__name__).warning("TraceKestrel initialization skipped")
import os
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Numeric, String, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


load_dotenv(Path(__file__).with_name(".env"), interpolate=False)


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True)


class Product(Base):
    __tablename__ = "products"
    __table_args__ = (CheckConstraint("price >= 0"), CheckConstraint("quantity >= 0"))

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    image_path: Mapped[str | None] = mapped_column(String(240))
    quantity: Mapped[int]
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))


engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True, hide_parameters=True)
Session = sessionmaker(engine)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verification_digest: Mapped[str | None] = mapped_column(String(64))
    verification_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    verification_attempts: Mapped[int] = mapped_column(default=0, server_default="0")
