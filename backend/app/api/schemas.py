from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints


class RegisterRequest(BaseModel):
    email: str
    password: str


class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    is_admin: bool


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    category: str
    starts_at: datetime
    ticket_price: Decimal
    seats_available: int


# Strict: rejects true, "2" and 2.0, which plain int would coerce.
PositiveWholeNumber = Annotated[int, Field(strict=True, ge=1)]
Code = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Price = Annotated[Decimal, Field(ge=0, max_digits=10, decimal_places=2)]


class EventUpdate(BaseModel):
    # seats_available is not editable: sending it is a 422, not silently ignored.
    model_config = ConfigDict(extra="forbid")

    code: Code
    name: Text
    venue: Text
    category: str
    starts_at: AwareDatetime
    ticket_price: Price


class EventCreate(EventUpdate):
    seats_available: PositiveWholeNumber


class AddSeatsRequest(BaseModel):
    seats: PositiveWholeNumber


class BookRequest(BaseModel):
    tickets: PositiveWholeNumber


class EventSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    code: str
    name: str
    venue: str
    starts_at: datetime


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tickets: int
    total_price: Decimal
    booked_at: datetime
    status: str
    event: EventSummary
