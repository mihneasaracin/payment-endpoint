from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    # Unknown fields are rejected, and ORM objects can be read straight into a schema
    model_config = ConfigDict(extra="forbid", from_attributes=True)
