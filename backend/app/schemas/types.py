"""Constrained scalar types reused across contracts."""

from typing import Annotated

from pydantic import Field

UnitInterval = Annotated[float, Field(ge=0.0, le=1.0)]
Percent = Annotated[float, Field(ge=0.0, le=100.0)]
Progress = Annotated[int, Field(ge=0, le=100)]
CharOffset = Annotated[int, Field(ge=0)]
WordCount = Annotated[int, Field(ge=0)]
