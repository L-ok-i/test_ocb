from datetime import date
from app.models.booking import Booking, BookingStatus
from app.exceptions import SlotBookedError
from app.repositories.booking import BookingRepository
from app.schemas.booking import BookingCreate


class BookingService:
    def __init__(self, repository: BookingRepository) -> None:
        self._repository = repository

    def create(self, payload: BookingCreate) -> Booking:
        if self._repository.get_active_by_slot(payload.booking_date, payload.booking_time):
            raise SlotBookedError

        booking = Booking(**payload.model_dump(), status=BookingStatus.ACTIVE)
        return self._repository.create(booking)

    def list(self, booking_date: date | None = None) -> list[Booking]:
        return self._repository.list(booking_date)

    def get(self, booking_id: int) -> Booking | None:
        return self._repository.get_by_id(booking_id)

    def cancel(self, booking_id: int) -> Booking | None:
        booking = self._repository.get_by_id(booking_id)
        if booking is None:
            return None
        if booking.status is BookingStatus.CANCELLED:
            return booking
        return self._repository.cancel(booking)
