import json

from openai import OpenAI
from pydantic import ValidationError

from planner.prompt import build_planner_prompt
from planner.schema import PLANNER_SCHEMA, format_validation_error, validate_plan


client = OpenAI()


class PlannerError(Exception):
    """Raised when the LLM cannot produce a valid executable plan."""


def _request_plan(prompt: str) -> str:
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "planner_response",
                "schema": PLANNER_SCHEMA,
                "strict": True,
            },
        },
    )

    content = response.choices[0].message.content
    if not content:
        raise PlannerError("Planner returned an empty response.")
    return content


def _parse_and_validate(raw_plan: str) -> dict:
    plan = json.loads(raw_plan)
    return validate_plan(plan)


def run_planner(
    user_question,
    column_context,
    previous_plan=None,
    error_message=None,
    max_retries=1,
):
    """
    Convert a user question into a validated JSON plan.
    If validation fails, retry once with the validation error as repair context.
    """
    last_plan = previous_plan
    last_error = error_message

    for _ in range(max_retries + 1):
        prompt = build_planner_prompt(
            user_question,
            column_context,
            previous_plan=last_plan,
            error_message=last_error,
        )
        raw_plan = _request_plan(prompt)

        try:
            return _parse_and_validate(raw_plan)
        except json.JSONDecodeError as exc:
            last_plan = raw_plan
            last_error = f"Planner returned invalid JSON: {exc}"
        except (ValidationError, ValueError) as exc:
            last_plan = raw_plan
            last_error = f"Planner returned an invalid plan: {format_validation_error(exc)}"

    raise PlannerError(last_error or "Planner could not create a valid plan.")
