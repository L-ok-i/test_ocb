from sqlalchemy import Enum, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column
from datetime import date, time
from enum import StrEnum
from app.database import Base


class BookingStatus(StrEnum):
    ACTIVE = "active"
    CANCELLED = "cancelled"


class Booking(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        Index(
            "uq_bookings_active_slot",
            "booking_date",
            "booking_time",
            unique=True,
            sqlite_where=text("status = 'active'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str] = mapped_column(String(12))
    booking_date: Mapped[date] = mapped_column()
    booking_time: Mapped[time] = mapped_column()
    guests: Mapped[int] = mapped_column()
    status: Mapped[BookingStatus] = mapped_column(
        Enum(
            BookingStatus,
            native_enum=False,
            length=20,
            create_constraint=True,
            name="booking_status",
            values_callable=lambda enum_cls: [member.value for member in enum_cls],
            nullable=False,
        ),
        default=BookingStatus.ACTIVE,
    )

    def __repr__(self) -> str:
        return f"Booking(id={self.id!r}, status={self.status!r})"
