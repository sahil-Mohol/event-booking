"""One place that turns domain errors into HTTP responses."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.services.auth import InvalidCredentialsError
from app.services.bookings import (
    BookingAlreadyCancelledError,
    BookingNotFoundError,
    BookingNotOwnedError,
    EventAlreadyStartedError,
    InvalidTicketCountError,
    NotEnoughSeatsError,
)
from app.services.events import (
    DuplicateEventCodeError,
    EventHasBookingsError,
    EventNotFoundError,
    InvalidCategoryError,
    InvalidSearchRangeError,
    InvalidSeatCountError,
)
from app.services.users import DuplicateEmailError

DOMAIN_ERROR_STATUS: dict[type[Exception], int] = {
    InvalidCredentialsError: 401,
    BookingNotOwnedError: 403,
    EventNotFoundError: 404,
    BookingNotFoundError: 404,
    DuplicateEmailError: 409,
    DuplicateEventCodeError: 409,
    EventHasBookingsError: 409,
    NotEnoughSeatsError: 409,
    EventAlreadyStartedError: 409,
    BookingAlreadyCancelledError: 409,
    InvalidTicketCountError: 422,
    InvalidCategoryError: 422,
    InvalidSeatCountError: 422,
    InvalidSearchRangeError: 422,
}


async def domain_error_handler(_request: Request, error: Exception) -> JSONResponse:
    return JSONResponse({"detail": str(error)}, status_code=DOMAIN_ERROR_STATUS[type(error)])


def register_domain_error_handlers(app: FastAPI) -> None:
    for error_type in DOMAIN_ERROR_STATUS:
        app.add_exception_handler(error_type, domain_error_handler)
