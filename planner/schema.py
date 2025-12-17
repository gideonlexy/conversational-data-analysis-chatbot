PLANNER_SCHEMA = {
    "type": "object",
    "properties": {
        "operation": {
            "type": "string",
            "enum": ["summary", "describe", "aggregate", "groupby", "groupby_month"]
        },

        "groupby_column": {"type": ["string", "null"]},
        "aggregate_column": {"type": ["string", "null"]},

        "aggregate_function": {
            "type": ["string", "null"],
            "enum": ["average", "mean", "sum", "max", "min", "median", None]
        },

        "filters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "column": {"type": "string"},
                    "operator": {
                        "type": "string",
                        "enum": ["==", "!=", ">", "<", ">=", "<="]
                    },
                    "value": {}
                },
                "required": ["column", "operator", "value"]
            }
        },

        "sort_by": {"type": ["string", "null"]},
        "top_k": {"type": ["integer", "null"]},
        "visualization": {
            "type": ["string", "null"],
            "enum": ["bar", "line", "scatter", "hist", "box", None]
        },

        "explanation": {"type": "string"}
    },

    "required": ["operation", "explanation"]
}
