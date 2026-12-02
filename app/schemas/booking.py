from pydantic import BaseModel, ConfigDict, Field, field_validator
from datetime import date, datetime, time, timedelta
from app.config import TZ
from app.models.booking import BookingStatus


MIN_BOOKING_HOUR = 12
MAX_BOOKING_HOUR = 22
MAX_BOOKING_DAYS = 30


class BookingBase(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=2, max_length=50, description="Guest name")
    phone: str = Field(pattern=r"^\+7\d{10}$", description="Phone number")
    booking_date: date = Field(description="Booking date")
    booking_time: time = Field(description="Booking time")
    guests: int = Field(ge=1, le=10, description="Number of guests")


class BookingCreate(BookingBase):
    @field_validator("booking_date")
    @classmethod
    def validate_booking_date(cls, value: date) -> date:
        today = datetime.now(TZ).date()
        if value < today:
            raise ValueError("Booking date cannot be in the past")
        if value > today + timedelta(days=MAX_BOOKING_DAYS):
            raise ValueError(
                f"Booking date cannot be later than {MAX_BOOKING_DAYS} days from today"
            )
        return value

    @field_validator("booking_time")
    @classmethod
    def validate_booking_time(cls, value: time) -> time:
        is_whole_hour = value.minute == value.second == value.microsecond == 0
        if value.tzinfo is not None or not is_whole_hour:
            raise ValueError("Booking time must be a whole hour without timezone")
        if not MIN_BOOKING_HOUR <= value.hour <= MAX_BOOKING_HOUR:
            raise ValueError(
                f"Booking time must be between {MIN_BOOKING_HOUR}:00 and {MAX_BOOKING_HOUR}:00"
            )
        return value


class BookingOut(BookingBase):
    model_config = ConfigDict(from_attributes=True)
    id: int
    status: BookingStatus