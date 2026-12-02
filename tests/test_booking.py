import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool
from datetime import date, datetime, time, timedelta
from typing import Iterator
from app.config import TZ
from app.database import Base, get_db
from app.exceptions import SlotBookedError
from app.main import app
from app.models.booking import Booking
from app.repositories.booking import BookingRepository


@pytest.fixture()
def engine() -> Iterator[Engine]:
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(bind=engine)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture()
def session(engine: Engine) -> Iterator[Session]:
    with Session(bind=engine) as session:
        yield session


@pytest.fixture()
def client(engine: Engine) -> Iterator[TestClient]:
    testing_session = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)

    def override_get_db() -> Iterator[Session]:
        with testing_session() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield TestClient(app)
    finally:
        app.dependency_overrides.clear()


def today() -> date:
    return datetime.now(TZ).date()


def booking_payload(**overrides: object) -> dict[str, object]:
    payload: dict[str, object] = {
        "name": "None",
        "phone": "+79999999999",
        "booking_date": (today() + timedelta(days=1)).isoformat(),
        "booking_time": "18:00",
        "guests": 2,
    }
    payload.update(overrides)
    return payload


def make_booking(**overrides: object) -> Booking:
    data: dict[str, object] = {
        "name": "None",
        "phone": "+79999999999",
        "booking_date": today() + timedelta(days=1),
        "booking_time": time(18, 0),
        "guests": 2,
    }
    data.update(overrides)
    return Booking(**data)


def test_create_booking(client: TestClient) -> None:
    response = client.post("/bookings", json=booking_payload())

    assert response.status_code == 201
    booking = response.json()
    assert booking["id"] > 0
    assert booking["status"] == "active"
    assert booking["booking_time"] == "18:00:00"


def test_duplicate_slot_conflict(client: TestClient) -> None:
    assert client.post("/bookings", json=booking_payload()).status_code == 201
    response = client.post("/bookings", json=booking_payload(name="None"))
    assert response.status_code == 409
    assert response.json() == {"detail": "Slot is already booked"}


def test_cancel_booking_frees_slot(client: TestClient) -> None:
    booking = client.post("/bookings", json=booking_payload()).json()

    cancelled = client.delete(f"/bookings/{booking['id']}")
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    stored = client.get(f"/bookings/{booking['id']}")
    assert stored.status_code == 200
    assert stored.json()["status"] == "cancelled"

    again = client.post("/bookings", json=booking_payload(name="None"))
    assert again.status_code == 201
    assert again.json()["status"] == "active"
    assert len(client.get("/bookings").json()) == 2


def test_invalid_booking_data(client: TestClient) -> None:
    invalid_payloads = [
        {"phone": "89999999999"},
        {"booking_time": "18:30"},
        {"booking_date": (today() - timedelta(days=1)).isoformat()},
        {"booking_date": (today() + timedelta(days=31)).isoformat()},
        {"guests": 11},
    ]

    for overrides in invalid_payloads:
        response = client.post("/bookings", json=booking_payload(**overrides))
        assert response.status_code == 422, overrides


def test_booking_not_found(client: TestClient) -> None:
    for method in (client.get, client.delete):
        response = method("/bookings/999")
        assert response.status_code == 404
        assert response.json() == {"detail": "Booking not found"}


def test_repository_duplicate_slot(session: Session) -> None:
    repository = BookingRepository(session)
    repository.create(make_booking())

    with pytest.raises(SlotBookedError):
        repository.create(make_booking(name="None"))

    assert len(repository.list()) == 1
