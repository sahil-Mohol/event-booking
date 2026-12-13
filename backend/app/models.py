from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base

EVENT_CODE_UNIQUE_CONSTRAINT = "uq_events_code"
USER_EMAIL_UNIQUE_CONSTRAINT = "uq_users_email"
BOOKING_EVENT_FOREIGN_KEY = "fk_bookings_event_id"


class EventCategory(StrEnum):
    CONCERT = "concert"
    CONFERENCE = "conference"
    SPORTS = "sports"
    THEATRE = "theatre"


class Event(Base):
    __tablename__ = "events"
    __table_args__ = (UniqueConstraint("code", name=EVENT_CODE_UNIQUE_CONSTRAINT),)

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(50))
    name: Mapped[str] = mapped_column(String(200))
    venue: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(20))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ticket_price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    seats_available: Mapped[int]


class User(Base):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name=USER_EMAIL_UNIQUE_CONSTRAINT),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255))
    password_hash: Mapped[str] = mapped_column(String(255))
    is_admin: Mapped[bool] = mapped_column(default=False)


class BookingStatus(StrEnum):
    CONFIRMED = "confirmed"
    CANCELLED = "cancelled"


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id", name=BOOKING_EVENT_FOREIGN_KEY))
    tickets: Mapped[int]
    total_price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    booked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20))

    event: Mapped[Event] = relationship()
