import json


def build_planner_prompt(
    user_question,
    column_context,
    previous_plan=None,
    error_message=None,
):
    dataset_context = json.dumps(column_context, indent=2, default=str)

    repair_context = ""
    if previous_plan or error_message:
        repair_context = (
            "\n=====================================================\n"
            "REPAIR CONTEXT\n"
            "=====================================================\n"
            "The previous plan failed. Return a corrected JSON plan only.\n"
            f"Previous plan: {json.dumps(previous_plan, indent=2, default=str)}\n"
            f"Error: {error_message}\n\n"
        )

    return (
        "You are an analysis planner. Convert the user's question into a structured "
        "JSON plan that follows the PLANNER_SCHEMA exactly.\n\n"

        "=====================================================\n"
        "DATASET CONTEXT\n"
        "=====================================================\n"
        "Use only these columns and sample values. Match column names exactly.\n"
        f"{dataset_context}\n\n"

        "=====================================================\n"
        "ALLOWED OPERATIONS\n"
        "=====================================================\n"
        "1. 'summary' - dataset shape, column names, dtypes, missing values\n"
        "2. 'describe' - numeric summary statistics\n"
        "3. 'aggregate' - one numeric answer, optionally filtered\n"
        "4. 'groupby' - compare a metric across multiple categories\n"
        "5. 'groupby_month' - monthly trend using a date column\n\n"

        "=====================================================\n"
        "CRITICAL ROUTING RULES\n"
        "=====================================================\n"
        "- If the question asks for one number, use 'aggregate'.\n"
        "- If the question mentions exactly one category/value, use 'aggregate' with a filter.\n"
        "- Use 'groupby' only when comparing across multiple category values.\n"
        "- Use 'groupby_month' only for monthly/time trend questions.\n"
        "- For total/revenue/sales questions, use aggregate_function 'sum'.\n"
        "- For average/mean questions, use aggregate_function 'mean'.\n"
        "- If a field is not needed, set it to null. Always include every top-level field.\n\n"

        "Examples:\n"
        "- 'sales for Furniture' -> aggregate Sales with filter Category == Furniture\n"
        "- 'sales by Category' -> groupby Category and sum Sales\n"
        "- 'monthly sales trend' -> groupby_month using a date column and Sales\n\n"

        "=====================================================\n"
        "JSON FIELD RULES\n"
        "=====================================================\n"
        "Required top-level fields:\n"
        "operation, groupby_column, aggregate_column, aggregate_function, filters, "
        "sort_by, top_k, visualization, explanation.\n\n"
        "Allowed visualizations:\n"
        "- groupby -> 'bar'\n"
        "- groupby_month -> 'line'\n"
        "- aggregate/summary/describe -> null\n\n"
        "Filters must match this format:\n"
        "{ \"column\": \"<exact column name>\", \"operator\": \"==\", \"value\": \"<exact value>\" }\n\n"

        "=====================================================\n"
        "STRICT OUTPUT RULES\n"
        "=====================================================\n"
        "- Return ONLY valid JSON.\n"
        "- Do not wrap the JSON in markdown.\n"
        "- Do not include explanations outside the JSON.\n"
        "- Do not invent columns.\n"
        "- Do not calculate the final answer; only create the plan.\n"
        f"{repair_context}"

        "=====================================================\n"
        "USER QUESTION\n"
        "=====================================================\n"
        f"{user_question}\n\n"
        "Return ONLY the JSON plan."
    )
