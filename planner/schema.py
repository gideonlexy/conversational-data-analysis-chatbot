from typing import Any, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator


Operation = Literal["summary", "describe", "aggregate", "groupby", "groupby_month"]
AggregateFunction = Literal["average", "mean", "sum", "max", "min", "median"]
FilterOperator = Literal["==", "!=", ">", "<", ">=", "<="]
Visualization = Literal["bar", "line", "scatter", "hist", "box"]


PLANNER_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "operation": {
            "type": "string",
            "enum": ["summary", "describe", "aggregate", "groupby", "groupby_month"],
        },
        "groupby_column": {"type": ["string", "null"]},
        "aggregate_column": {"type": ["string", "null"]},
        "aggregate_function": {
            "type": ["string", "null"],
            "enum": ["average", "mean", "sum", "max", "min", "median", None],
        },
        "filters": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "column": {"type": "string"},
                    "operator": {
                        "type": "string",
                        "enum": ["==", "!=", ">", "<", ">=", "<="],
                    },
                    "value": {"type": ["string", "number", "boolean", "null"]},
                },
                "required": ["column", "operator", "value"],
            },
        },
        "sort_by": {"type": ["string", "null"]},
        "top_k": {"type": ["integer", "null"]},
        "visualization": {
            "type": ["string", "null"],
            "enum": ["bar", "line", "scatter", "hist", "box", None],
        },
        "explanation": {"type": "string"},
    },
    "required": [
        "operation",
        "groupby_column",
        "aggregate_column",
        "aggregate_function",
        "filters",
        "sort_by",
        "top_k",
        "visualization",
        "explanation",
    ],
}


class FilterSpec(BaseModel):
    model_config = ConfigDict(extra="forbid")

    column: str
    operator: FilterOperator
    value: Any


class PlannerPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")

    operation: Operation
    groupby_column: Optional[str] = None
    aggregate_column: Optional[str] = None
    aggregate_function: Optional[AggregateFunction] = None
    filters: list[FilterSpec] = Field(default_factory=list)
    sort_by: Optional[str] = None
    top_k: Optional[int] = None
    visualization: Optional[Visualization] = None
    explanation: str

    @model_validator(mode="after")
    def validate_operation_fields(self):
        if self.operation == "aggregate":
            self._require("aggregate_column")
            self._require("aggregate_function")
            self.visualization = None

        elif self.operation == "groupby":
            self._require("groupby_column")
            self._require("aggregate_column")
            self._require("aggregate_function")
            if self.visualization is None:
                self.visualization = "bar"

        elif self.operation == "groupby_month":
            self._require("groupby_column")
            self._require("aggregate_column")
            if self.aggregate_function is None:
                self.aggregate_function = "sum"
            if self.visualization is None:
                self.visualization = "line"

        elif self.operation in {"summary", "describe"}:
            self.groupby_column = None
            self.aggregate_column = None
            self.aggregate_function = None
            self.visualization = None

        return self

    def _require(self, field_name: str) -> None:
        if getattr(self, field_name) in (None, ""):
            raise ValueError(f"{self.operation} plans require '{field_name}'")


def validate_plan(plan: dict) -> dict:
    """Validate and normalize an LLM-generated plan before execution."""
    validated = PlannerPlan.model_validate(plan)
    return validated.model_dump(mode="json")


def format_validation_error(error: Union[ValidationError, ValueError]) -> str:
    if isinstance(error, ValidationError):
        return "; ".join(
            f"{'.'.join(str(loc) for loc in err['loc'])}: {err['msg']}"
            for err in error.errors()
        )
    return str(error)
