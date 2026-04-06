from sqlalchemy import Boolean, Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base

class User(Base):
    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    login_id = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    phone = Column(String)
    business_number = Column(String, nullable=True)
    is_owner = Column(Boolean, default=False) # 점주 여부
    is_admin = Column(Boolean, default=False) # 관리자 여부

    # 관계 설정 (한 유저가 여러 점포를 가질 수 있고, 여러 주문을 할 수 있음)
    stores = relationship("Store", back_populates="owner")
    orders = relationship("Order", back_populates="customer")

class Store(Base):
    __tablename__ = "stores"

    store_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    owner_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    name = Column(String, nullable=False)
    location = Column(String, nullable=False)
    business_hours = Column(String)

    owner = relationship("User", back_populates="stores")
    products = relationship("Product", back_populates="store")

class Product(Base):
    __tablename__ = "products"

    product_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    store_id = Column(Integer, ForeignKey("stores.store_id"), nullable=False)
    name = Column(String, nullable=False)
    original_price = Column(Integer, nullable=False)
    discount_price = Column(Integer, nullable=False)
    stock_quantity = Column(Integer, nullable=False)
    pickup_deadline = Column(DateTime, nullable=False)
    status = Column(String, default="ON_SALE") # ON_SALE, SOLD_OUT, DELETED

    store = relationship("Store", back_populates="products")
    orders = relationship("Order", back_populates="product")

class Order(Base):
    __tablename__ = "orders"

    order_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    customer_id = Column(Integer, ForeignKey("users.user_id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.product_id"), nullable=False)
    quantity = Column(Integer, nullable=False)
    status = Column(String, default="RESERVED") # RESERVED, PICKED_UP, CANCELED
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("User", back_populates="orders")
    product = relationship("Product", back_populates="orders")