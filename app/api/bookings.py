from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from datetime import date
from typing import Annotated
from app.database import get_db
from app.models.booking import Booking
from app.exceptions import SlotBookedError
from app.repositories.booking import BookingRepository
from app.schemas.booking import BookingCreate, BookingOut
from app.services.booking import BookingService


router = APIRouter(prefix="/bookings", tags=["bookings"])


def get_booking_service(db: Annotated[Session, Depends(get_db)]) -> BookingService:
    return BookingService(BookingRepository(db))

BookingServiceDep = Annotated[BookingService, Depends(get_booking_service)]


@router.post("", response_model=BookingOut, status_code=status.HTTP_201_CREATED)
def create_booking(payload: BookingCreate, service: BookingServiceDep) -> Booking:
    try:
        return service.create(payload)
    except SlotBookedError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Slot is already booked") from None


@router.get("", response_model=list[BookingOut])
def list_bookings(service: BookingServiceDep, 
                  booking_date: Annotated[date | None, 
                  Query(alias="date", description="Only bookings for this date")] = None
                  ) -> list[Booking]:
    return service.list(booking_date)


@router.get("/{booking_id}", response_model=BookingOut)
def get_booking(booking_id: int, service: BookingServiceDep) -> Booking:
    booking = service.get(booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Booking not found")
    return booking


@router.delete("/{booking_id}", response_model=BookingOut)
def cancel_booking(booking_id: int, service: BookingServiceDep) -> Booking:
    booking = service.cancel(booking_id)
    if booking is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Booking not found")
    return booking
