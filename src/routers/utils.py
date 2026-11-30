from uuid import UUID

from flask import request
from pydantic import BaseModel, ValidationError

from src.exceptions import AuthenticationError, RequestValidationError
from src.schemas import UserHeaders


def get_current_user_id() -> UUID:
    """
    The user of the current request, taken from the ``X-User-Id`` header set by the API gateway

    :raises AuthenticationError: When the header is missing or is not a UUID
    """
    try:
        return UserHeaders.model_validate(dict(request.headers)).user_id
    except ValidationError as exc:
        raise AuthenticationError from exc


def parse_request_body[SchemaT: BaseModel](schema: type[SchemaT]) -> SchemaT:
    """
    Validate the JSON body of the current request. A missing body counts as an empty object.

    :param schema: Schema of the body
    :return: The validated body
    :raises RequestValidationError: When the body does not match the schema
    """
    try:
        return schema.model_validate(request.get_json(silent=True) or {})
    except ValidationError as exc:
        raise RequestValidationError(exc.errors(include_url=False, include_context=False, include_input=False)) from exc
