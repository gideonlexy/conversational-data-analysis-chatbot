import pandas as pd
import plotly.express as px
from pandas.api.types import is_numeric_dtype

from tools.data_tools import describe_data, groupby_month, summary_statistics


AGG_FUNC_MAP = {
    "average": "mean",
    "mean": "mean",
    "sum": "sum",
    "max": "max",
    "min": "min",
    "median": "median",
}


def execute_plan(plan, df):
    try:
        return _execute_plan(plan, df)
    except Exception as exc:
        return {"error": f"Execution failed: {exc}"}, None, ""


def _execute_plan(plan, df):
    op = plan["operation"]

    df, filter_error, base_df_expr = _apply_filters(df, plan.get("filters", []))
    if filter_error:
        return _error(filter_error)

    if df.empty and op not in {"summary", "describe"}:
        return _error("No rows matched the requested filters.")

    if op == "summary":
        return describe_data(df), None, ""

    if op == "describe":
        return summary_statistics(df), None, ""

    if op == "aggregate":
        col = plan.get("aggregate_column")
        func = _normalize_agg_func(plan.get("aggregate_function"))

        column_error = _check_column(df, col, "aggregate column")
        if column_error:
            return _error(column_error)
        if not func:
            return _error(f"Unknown aggregate function '{plan.get('aggregate_function')}'.")
        if not is_numeric_dtype(df[col]):
            return _error(f"Column '{col}' must be numeric for aggregation.")

        value = getattr(df[col], func)()
        code = f"{base_df_expr}['{col}'].{func}()"
        return {col: _json_safe(value)}, None, code

    if op == "groupby":
        group = plan.get("groupby_column")
        col = plan.get("aggregate_column")
        func = _normalize_agg_func(plan.get("aggregate_function"))

        column_error = _check_column(df, group, "groupby column")
        if column_error:
            return _error(column_error)
        column_error = _check_column(df, col, "aggregate column")
        if column_error:
            return _error(column_error)
        if not func:
            return _error(f"Unknown aggregate function '{plan.get('aggregate_function')}'.")
        if not is_numeric_dtype(df[col]):
            return _error(f"Column '{col}' must be numeric for aggregation.")

        unique_vals = df[group].dropna().nunique()
        if unique_vals <= 1:
            value = getattr(df[col], func)()
            label = str(df[group].dropna().iloc[0]) if df[group].dropna().size else group
            code = f"{base_df_expr}['{col}'].{func}()"
            return {label: _json_safe(value)}, None, code

        grouped = df.groupby(group, dropna=True)[col].agg(func).dropna()
        result = {str(k): _json_safe(v) for k, v in grouped.to_dict().items()}
        if not result:
            return _error("The groupby operation returned no results.")

        fig = px.bar(
            x=list(result.keys()),
            y=list(result.values()),
            labels={"x": group, "y": f"{func}({col})"},
        )
        code = f"{base_df_expr}.groupby('{group}')['{col}'].{func}()"
        return result, fig, code

    if op == "groupby_month":
        date_col = plan.get("groupby_column")
        agg_col = plan.get("aggregate_column")
        func = _normalize_agg_func(plan.get("aggregate_function") or "sum")

        column_error = _check_column(df, date_col, "date column")
        if column_error:
            return _error(column_error)
        column_error = _check_column(df, agg_col, "aggregate column")
        if column_error:
            return _error(column_error)
        if not func:
            return _error(f"Unknown aggregate function '{plan.get('aggregate_function')}'.")
        if not is_numeric_dtype(df[agg_col]):
            return _error(f"Column '{agg_col}' must be numeric for monthly aggregation.")

        result = groupby_month(df, date_col, agg_col, func)
        if not result:
            return _error("The monthly aggregation returned no results.")

        fig = px.line(
            x=list(result.keys()),
            y=list(result.values()),
            labels={"x": "Month", "y": f"{func}({agg_col})"},
        )
        code = (
            f"{base_df_expr}.assign(year_month=pd.to_datetime("
            f"{base_df_expr}['{date_col}']).dt.to_period('M'))"
            f".groupby('year_month')['{agg_col}'].{func}()"
        )
        return result, fig, code

    return _error(f"Unsupported operation '{op}'.")


def _apply_filters(df, filters):
    filtered_df = df
    conditions = []

    for filter_spec in filters or []:
        col = filter_spec["column"]
        operator = filter_spec["operator"]
        raw_value = filter_spec["value"]

        if col not in filtered_df.columns:
            return filtered_df, f"Column '{col}' not found for filter.", "df"

        series = filtered_df[col]
        value, value_error = _coerce_filter_value(series, raw_value, col)
        if value_error:
            return filtered_df, value_error, "df"

        try:
            mask = _build_filter_mask(series, operator, value)
        except TypeError:
            return filtered_df, f"Cannot apply filter '{col} {operator} {raw_value}'.", "df"

        filtered_df = filtered_df[mask]
        conditions.append(f"(df['{col}'] {operator} {_repr_value(value)})")

    if not conditions:
        return filtered_df, None, "df"

    return filtered_df, None, f"df[{' & '.join(conditions)}]"


def _build_filter_mask(series, operator, value):
    if operator == "==":
        return series == value
    if operator == "!=":
        return series != value
    if operator == ">":
        return series > value
    if operator == "<":
        return series < value
    if operator == ">=":
        return series >= value
    if operator == "<=":
        return series <= value
    raise ValueError(f"Unsupported filter operator '{operator}'.")


def _coerce_filter_value(series, value, column):
    if is_numeric_dtype(series):
        try:
            return float(value), None
        except (TypeError, ValueError):
            return value, f"Filter value '{value}' is not numeric for column '{column}'."

    return value, None


def _normalize_agg_func(func):
    return AGG_FUNC_MAP.get(func)


def _check_column(df, column, label):
    if not column:
        return f"Planner did not provide a {label}."
    if column not in df.columns:
        return f"Column '{column}' not found for {label}."
    return None


def _error(message):
    return {"error": message}, None, ""


def _json_safe(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        return value.item()
    return value


def _repr_value(value):
    return repr(value)
