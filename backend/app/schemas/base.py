"""Base class for every API contract."""

from pydantic import BaseModel, ConfigDict


class ContractModel(BaseModel):
    """Immutable schema that can be built straight from an ORM object."""

    model_config = ConfigDict(from_attributes=True, frozen=True)
