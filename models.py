# 1. Database Model sozlamalari
from sqlalchemy import String, ForeignKey
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50), unique=True)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(primary_key=True)
    # SQL Index tezlashtirish uchun (name va category_id ustunlarida)
    name: Mapped[str] = mapped_column(String(100), index=True)
    price: Mapped[float]
    category_id: Mapped[int] = mapped_column(
        ForeignKey("categories.id"), index=True
    )

    category: Mapped["Category"] = relationship(back_populates="products")
