"""Domain exceptions and the single handler that maps them to the API error shape.

Every error response looks like: {"error": {"code": "STRING_CODE", "message": "..."}}.
Messages never echo request input, because input may contain personal data.
"""

import logging
import traceback
from http import HTTPStatus
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("receiptbox.errors")


class AppError(Exception):
    """Base class for domain errors. Subclasses set status_code and code."""

    status_code = 400
    code = "BAD_REQUEST"
    default_message = "The request could not be processed."

    def __init__(
        self, message: str | None = None, *, headers: dict[str, str] | None = None
    ) -> None:
        self.message = message or self.default_message
        self.headers = headers
        super().__init__(self.message)


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"
    default_message = "The requested resource was not found."


class ConflictError(AppError):
    status_code = 409
    code = "CONFLICT"
    default_message = "The request conflicts with the current state."


class ValidationFailedError(AppError):
    """A business-rule validation failure (the request was well-formed JSON)."""

    status_code = 422
    code = "VALIDATION_ERROR"
    default_message = "The request is invalid."


# ---- authentication (P02) ----------------------------------------------------------------


class AuthError(AppError):
    """401. The WWW-Authenticate header is required by RFC 6750 for bearer authentication."""

    status_code = 401
    code = "AUTH_INVALID_TOKEN"
    default_message = "Authentication is required."

    def __init__(
        self, message: str | None = None, *, headers: dict[str, str] | None = None
    ) -> None:
        super().__init__(message, headers=headers or {"WWW-Authenticate": "Bearer"})


class InvalidTokenError(AuthError):
    code = "AUTH_INVALID_TOKEN"
    default_message = "The token is missing, malformed, revoked or unknown."


class ExpiredTokenError(AuthError):
    code = "AUTH_EXPIRED"
    default_message = "The token has expired."


class InvalidCredentialsError(AuthError):
    # Same answer for "no such e-mail" and "wrong password", so it cannot be used to find
    # out which e-mail addresses are registered.
    code = "AUTH_INVALID_CREDENTIALS"
    default_message = "E-mail or password is incorrect."


class InvalidEmailError(ValidationFailedError):
    code = "INVALID_EMAIL"
    default_message = "The e-mail address is not valid."


class WeakPasswordError(ValidationFailedError):
    code = "WEAK_PASSWORD"
    default_message = (
        "The password must be 8-128 characters with at least one letter and one digit."
    )


class AdultConfirmationRequiredError(ValidationFailedError):
    code = "ADULT_CONFIRMATION_REQUIRED"
    default_message = "You must confirm that you are 18 or older."


class InvalidDisplayNameError(ValidationFailedError):
    code = "INVALID_DISPLAY_NAME"
    default_message = "The name must be at most 40 characters."


class EmailAlreadyRegisteredError(ConflictError):
    code = "EMAIL_ALREADY_REGISTERED"
    default_message = "An account with this e-mail address already exists."


class RateLimitedError(AppError):
    status_code = 429
    code = "RATE_LIMITED"
    default_message = "Too many attempts. Try again later."

    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(headers={"Retry-After": str(retry_after_seconds)})
        self.retry_after_seconds = retry_after_seconds


# ---- AI extraction (P05) -----------------------------------------------------------------


class AiConsentRequiredError(AppError):
    """The user has not agreed that masked text goes to an external AI provider (spec 15.3).
    Manual entry does not need the consent."""

    status_code = 403
    code = "AI_CONSENT_REQUIRED"
    default_message = "AI extraction needs your consent. You can still add purchases manually."


class TextTooLargeError(AppError):
    status_code = 413
    code = "TEXT_TOO_LARGE"
    default_message = "The text is too large (at most 20 KB)."


class InvalidQrError(AppError):
    """The QR content is not a usable GİB e-invoice QR."""

    status_code = 422
    code = "QR_INVALID"
    default_message = "The QR code is not a readable e-Archive / e-Invoice QR."


class ObservationNotPendingError(ConflictError):
    """The observation was already confirmed or rejected."""

    code = "OBSERVATION_NOT_PENDING"
    default_message = "This receipt has already been saved or discarded."


class ExtractionRejectedError(AppError):
    """The extraction was not credible (for example an absurd amount). Nothing was saved."""

    status_code = 422
    code = "EXTRACTION_REJECTED"
    default_message = "The receipt could not be read reliably. You can enter it manually."


class ExtractionFailedError(AppError):
    """The AI provider failed (timeout, quota, bad answer). Nothing was saved."""

    status_code = 502
    code = "EXTRACTION_FAILED"
    default_message = "The receipt could not be read right now. You can enter it manually."


class AiDailyLimitError(AppError):
    """D-016: the daily cap of free AI requests is used up; nothing was sent to the provider."""

    status_code = 429
    code = "AI_DAILY_LIMIT"
    default_message = "Today's free AI requests are used up. Try again tomorrow."


class AssistantUnavailableError(AppError):
    """P14: the AI provider did not answer in time, refused (quota, 429) or failed, before any
    tool result could be used. Nothing about the question is echoed."""

    status_code = 503
    code = "ASSISTANT_UNAVAILABLE"
    default_message = "The assistant cannot answer right now. Try again in a moment."


class BankScreenNotSupportedError(AppError):
    """The screenshot is a current-account screen (ATM, transfers, fees), not a card transaction
    list or a POS slip. Nothing was saved (DECISIONS D-014)."""

    status_code = 422
    code = "BANK_SCREEN_NOT_SUPPORTED"
    default_message = "This screen is not a card transaction list."


# ---- matching (P09) ----------------------------------------------------------------------


class MatchNotPendingError(ConflictError):
    """The suggestion was already answered (or its observation was)."""

    code = "MATCH_NOT_PENDING"
    default_message = "This suggestion has already been answered."


class MatchNotAvailableError(ConflictError):
    """The purchase it was suggested for was deleted, or it got a receipt of the same kind since."""

    code = "MATCH_NOT_AVAILABLE"
    default_message = "That purchase can no longer be merged with this one."


class NotMergedError(ConflictError):
    """ "Ayır" on something that is not a merge of two observations."""

    code = "NOT_MERGED"
    default_message = "This purchase is not a merge of two records."


# ---- installments (P10) --------------------------------------------------------------------


class PlanHasBankRowsError(ConflictError):
    """A plan whose payments already have bank rows cannot be replaced (change it with PATCH)."""

    code = "PLAN_HAS_BANK_ROWS"
    default_message = "Bank rows are already attached to this plan."


# ---- products and refunds (P12) -------------------------------------------------------------


class RefundTooLargeError(ValidationFailedError):
    """More than what is left of the purchase (its total minus earlier refunds)."""

    code = "REFUND_TOO_LARGE"
    default_message = "The refund is larger than what is left of the purchase."


class NotARefundRowError(ValidationFailedError):
    """Only a pending bank CREDIT row can be linked as a refund."""

    code = "NOT_A_REFUND_ROW"
    default_message = "This record is not a refund from the bank."


# ---- documents (P07) ---------------------------------------------------------------------


class FileTooLargeError(AppError):
    status_code = 413
    code = "FILE_TOO_LARGE"
    default_message = "The file is too large (at most 10 MB)."


class UnsupportedFileTypeError(AppError):
    status_code = 415
    code = "UNSUPPORTED_FILE_TYPE"
    default_message = "Only jpeg, png and pdf files are accepted."


def error_response(
    status_code: int, code: str, message: str, headers: dict[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message}},
        headers=headers,
    )


def _http_status_code_name(status_code: int) -> str:
    try:
        return HTTPStatus(status_code).name  # e.g. 404 -> "NOT_FOUND"
    except ValueError:
        return "HTTP_ERROR"


def _raised_at(exc: Exception) -> str | None:
    """File name and line of the last frame outside the installed libraries, nothing else."""
    places = [
        f"{Path(frame.filename).name}:{frame.lineno}"
        for frame in traceback.extract_tb(exc.__traceback__)
        if "site-packages" not in frame.filename and "asyncio" not in frame.filename
    ]
    return places[-1] if places else None


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return error_response(exc.status_code, exc.code, exc.message, exc.headers)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        # Covers unknown routes (404), wrong methods (405), etc.
        return error_response(
            exc.status_code,
            _http_status_code_name(exc.status_code),
            HTTPStatus(exc.status_code).phrase if exc.status_code in HTTPStatus else "HTTP error",
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, __: RequestValidationError) -> JSONResponse:
        # Deliberately generic: pydantic's default body would echo the invalid input back.
        return error_response(
            422, "VALIDATION_ERROR", "The request body or parameters are invalid."
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Log the exception type and path only. Exception messages and tracebacks can contain
        # SQL parameters or request data, which must never reach the logs.
        logger.error(
            "unhandled_error",
            extra={
                "path": request.url.path,
                "error_type": type(exc).__name__,
                "error_at": _raised_at(exc),
            },
        )
        return error_response(500, "INTERNAL_ERROR", "An unexpected error occurred.")
