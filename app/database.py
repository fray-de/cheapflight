from sqlalchemy import create_engine, Column, Integer, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import DeclarativeBase, relationship, sessionmaker
from datetime import datetime
import os

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./cheapflight.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


class PriceWatch(Base):
    __tablename__ = "price_watches"

    id = Column(Integer, primary_key=True, index=True)
    origin = Column(String, nullable=False)
    destination = Column(String, nullable=False)
    departure_date = Column(String, nullable=False)
    return_date = Column(String, nullable=True)
    trip_type = Column(String, default="oneway")
    cabin_class = Column(String, default="ECONOMY")
    adults = Column(Integer, default=1)
    alert_price_cny = Column(Float, nullable=True)
    bark_key = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    last_checked_at = Column(DateTime, nullable=True)

    records = relationship("PriceRecord", back_populates="watch", cascade="all, delete-orphan")


class PriceRecord(Base):
    __tablename__ = "price_records"

    id = Column(Integer, primary_key=True, index=True)
    watch_id = Column(Integer, ForeignKey("price_watches.id"), nullable=False)
    price_cny = Column(Float, nullable=False)
    raw_price = Column(Float, nullable=True)
    currency = Column(String, nullable=True)
    airline = Column(String, nullable=True)
    flight_number = Column(String, nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)

    watch = relationship("PriceWatch", back_populates="records")


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
