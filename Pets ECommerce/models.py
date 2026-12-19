from typing import List
from sqlalchemy import String, Integer, ForeignKey, Date, Numeric, Enum, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database import Base
from datetime import date
from decimal import Decimal

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    username: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    password: Mapped[str] = mapped_column(String, nullable=False)
    role: Mapped[str] = mapped_column(String, default="user")

    invoices: Mapped[List["Invoice"]] = relationship(back_populates="user")
    cart: Mapped["Cart"] = relationship(back_populates="user")

    def to_dict(self):
        return {"id": self.id,
                "username": self.username,
                "role": self.role}

class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    date_received: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    stock_quantity: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    status: Mapped[str] = mapped_column(String, default="active", nullable=False)

    invoice_details: Mapped[List["InvoiceDetails"]] = relationship(back_populates="product")
    cart_details: Mapped[List["CartDetails"]] = relationship(back_populates="product")

    def to_dict(self):
        return {"id": self.id,
                "name": self.name,
                "price": self.price,
                "stock_quantity": self.stock_quantity,
                "status": self.status}

class Invoice(Base):
    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    date_created: Mapped[date] = mapped_column(Date, default=date.today, nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    billing_address: Mapped[str] = mapped_column(String, nullable=False)
    payment_method: Mapped[str] = mapped_column(String, nullable=False)
    payment_status: Mapped[str] = mapped_column(Enum("pending", "approved", "rejected", name="payment_status_enum"), nullable=False)
    invoice_status: Mapped[str] = mapped_column(Enum("issued", "returned", name="invoice_status_enum"), default="issued", nullable=False)

    user: Mapped["User"] = relationship(back_populates="invoices")

    invoice_details: Mapped[List["InvoiceDetails"]] = relationship(back_populates="invoice", cascade="all, delete-orphan")

    def to_dict(self):
        return {"id": self.id,
                "user_id": self.user_id,
                "date_created": self.date_created,
                "total": self.total}


class InvoiceDetails(Base):
    __tablename__ = "invoice_details"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    invoice_id: Mapped[int] = mapped_column(ForeignKey("invoices.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    product_name: Mapped[str] = mapped_column(String, nullable=False)
    sold_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    product: Mapped["Product"] = relationship(back_populates="invoice_details")

    invoice: Mapped["Invoice"] = relationship(back_populates="invoice_details")

    def to_dict(self):
        return {"id": self.id,
                "invoice_id": self.invoice_id,
                "product_id": self.product_id,
                "product_name": self.product_name,
                "sold_quantity": self.sold_quantity,
                "unit_price": self.unit_price}

class Cart(Base):
    __tablename__ = "cart"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="cart")
    cart_details: Mapped[List["CartDetails"]] = relationship(back_populates="cart", cascade="all, delete-orphan")

class CartDetails(Base):
    __tablename__ = "cart_details"
    __table_args__ = (UniqueConstraint("cart_id", "product_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cart_id: Mapped[int] = mapped_column(ForeignKey("cart.id"), nullable=False)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    product: Mapped["Product"] = relationship(back_populates="cart_details")

    cart: Mapped["Cart"] = relationship(back_populates="cart_details")