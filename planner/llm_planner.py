import json
from openai import OpenAI
from planner.prompt import build_planner_prompt
from planner.schema import PLANNER_SCHEMA

client = OpenAI()

def run_planner(user_question, column_classes):
    prompt = build_planner_prompt(user_question, column_classes)

    response = client.chat.completions.create(
    model="gpt-4o-mini",
    messages=[{"role": "user", "content": prompt}],
    response_format= {
        "type": "json_schema",
        "json_schema": {
            "name": "planner_response",
            "schema": PLANNER_SCHEMA
            }
        }
    )


    plan_json = response.choices[0].message.content
    return json.loads(plan_json)

