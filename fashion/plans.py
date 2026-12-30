from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from .catalog import Category, Audience, Color

class SearchRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    query: str = Field(default="", max_length=300)
    category: Category | None = None
    audience: Audience | None = None
    color: Color | None = None
    min_price_aed: int | None = Field(default=None, ge=0, le=100000)
    max_price_aed: int | None = Field(default=None, ge=0, le=100000)
    limit: int = Field(default=3, ge=1, le=10)

    @model_validator(mode="after")
    def valid_bounds(self):
        if self.min_price_aed is not None and self.max_price_aed is not None and self.min_price_aed > self.max_price_aed:
            raise ValueError("Minimum price exceeds maximum.")
        if not self.query.strip() and all(x is None for x in (self.category, self.audience, self.color, self.min_price_aed, self.max_price_aed)):
            raise ValueError("An empty unconstrained search is not permitted.")
        return self

class Refinement(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    query: str | None = Field(default=None, max_length=300)
    category: Category | None = None
    audience: Audience | None = None
    color: Color | None = None
    min_price_aed: int | None = Field(default=None, ge=0, le=100000)
    max_price_aed: int | None = Field(default=None, ge=0, le=100000)
    limit: int | None = Field(default=None, ge=1, le=10)

    @model_validator(mode="after")
    def non_empty(self):
        if not self.model_fields_set:
            raise ValueError("Refinement requires at least one change.")
        if ("query" in self.model_fields_set and self.query is None) or ("limit" in self.model_fields_set and self.limit is None):
            raise ValueError("Use an empty string to clear query; limit cannot be null.")
        return self

class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    action: Literal["search", "refine", "unsupported"]
    requests: list[SearchRequest] = Field(default_factory=list, max_length=3)
    target: int | None = Field(default=None, ge=0, le=2)
    changes: Refinement | None = None
    reason: str | None = Field(default=None, max_length=300)

    @model_validator(mode="after")
    def action_fields(self):
        if self.action == "search":
            if not self.requests or any(x is not None for x in (self.target, self.changes, self.reason)):
                raise ValueError("Search requires requests only.")
        elif self.action == "refine":
            if self.requests or self.target is None or self.changes is None or self.reason is not None:
                raise ValueError("Refine requires one target index and changes only.")
        else:
            if self.requests or self.target is not None or self.changes is not None or not self.reason or not self.reason.strip():
                raise ValueError("Unsupported requires a reason and no actions.")
        return self
