from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from datetime import date, time
from app.exceptions import SlotBookedError
from app.models.booking import Booking, BookingStatus


class BookingRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def create(self, booking: Booking) -> Booking:
        self._session.add(booking)
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            if "uq_bookings_active_slot" in str(exc.orig):
                raise SlotBookedError
            raise
        self._session.refresh(booking)
        return booking

    def get_by_id(self, booking_id: int) -> Booking | None:
        return self._session.get(Booking, booking_id)

    def get_active_by_slot(self, booking_date: date, booking_time: time) -> Booking | None:
        statement = select(Booking).where(Booking.booking_date == booking_date, Booking.booking_time == booking_time, Booking.status == BookingStatus.ACTIVE)
        return self._session.scalar(statement)

    def list(self, booking_date: date | None = None) -> list[Booking]:
        statement = select(Booking).order_by(Booking.booking_date, Booking.booking_time,Booking.id)
        if booking_date is not None:
            statement = statement.where(Booking.booking_date == booking_date)
        return list(self._session.scalars(statement))

    def cancel(self, booking: Booking) -> Booking:
        booking.status = BookingStatus.CANCELLED
        self._session.commit()
        self._session.refresh(booking)
        return booking
