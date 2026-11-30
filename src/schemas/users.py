from uuid import UUID

from pydantic import BaseModel, Field


class UserHeaders(BaseModel):
    """The request headers this service reads. The other headers are ignored."""

    user_id: UUID = Field(alias="X-User-Id", description="The authenticated user, set by the API gateway")
