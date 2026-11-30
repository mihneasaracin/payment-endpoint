import logging
from typing import Any, ClassVar

from flask import Flask
from werkzeug.exceptions import HTTPException


class HTTPStructException(Exception):
    """An error with a machine-readable code, a human-readable description and an HTTP status"""

    code: ClassVar[str] = "http.unexpected_error"
    description: ClassVar[str] = "Unexpected error"
    status: ClassVar[int] = 500

    def __init__(self):
        super().__init__(f"[{self.code}] {self.description}")

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "description": self.description}


class AuthenticationError(HTTPStructException):
    code = "authentication.user_id_invalid"
    description = "The X-User-Id header must hold the UUID of the user"
    status = 401


class RequestValidationError(HTTPStructException):
    code = "validation_failed"
    description = "The request is not valid"
    status = 422

    def __init__(self, errors: list[Any]):
        super().__init__()
        self.errors: list[Any] = errors

    def to_dict(self) -> dict[str, Any]:
        return {**super().to_dict(), "errors": self.errors}


class InternalError(HTTPStructException):
    code = "internal_error"
    description = "Internal server error"
    status = 500


def register_error_handlers(app: Flask) -> None:
    """Make every error response a JSON object with ``code`` and ``description``"""

    @app.errorhandler(HTTPStructException)
    def on_http_struct_exception(exc: HTTPStructException):
        return exc.to_dict(), exc.status

    @app.errorhandler(HTTPException)
    def on_http_exception(exc: HTTPException):
        # Errors raised by Flask itself, such as an unknown URL or a wrong HTTP method
        return {"code": f"http.{exc.name.lower().replace(' ', '_')}", "description": exc.description}, exc.code

    @app.errorhandler(Exception)
    def on_exception(exc: Exception):
        logging.exception("Unexpected exception", exc_info=exc)
        return on_http_struct_exception(InternalError())
