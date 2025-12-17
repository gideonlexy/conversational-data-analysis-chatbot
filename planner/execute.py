import pandas as pd
import plotly.express as px
from pandas.api.types import is_numeric_dtype
from tools.data_tools import (
    describe_data,
    summary_statistics,
    groupby_aggregate,
    groupby_month
)

def execute_plan(plan, df):

    op = plan["operation"]

    # ===== apply filters (if any) =====
    filters = plan.get("filters", [])
    if filters:
        for f in filters:
            col = f["column"]
            operator = f["operator"]
            val = f["value"]

            if col not in df.columns:
                return {"error": f"Column '{col}' not found"}, None, ""

            # Convert numeric values if needed
            if is_numeric_dtype(df[col]):
                try:
                    val = float(val)
                except:
                    pass

            if operator == "==":
                df = df[df[col] == val]
            elif operator == "!=":
                df = df[df[col] != val]
            elif operator == ">":
                df = df[df[col] > val]
            elif operator == "<":
                df = df[df[col] < val]
            elif operator == ">=":
                df = df[df[col] >= val]
            elif operator == "<=":
                df = df[df[col] <= val]

    # === summary ===
    if op == "summary":
        result = describe_data(df)
        return result, None, ""

    # === describe numeric stats ===
    if op == "describe":
        result = summary_statistics(df)
        return result, None, ""

    # === generic aggregate (sum, mean, median, etc.) ===
    if op == "aggregate":
        func = plan["aggregate_function"]
        col = plan["aggregate_column"]

        if col is None:
            return {"error": "Planner did not provide column"}, None, ""

        if func in ("average", "mean"):
            value = df[col].mean()
        elif func == "sum":
            value = df[col].sum()
        elif func == "max":
            value = df[col].max()
        elif func == "min":
            value = df[col].min()
        elif func == "median":
            value = df[col].median()
        else:
            return {"error": f"Unknown aggregate function {func}"}, None, ""

        # code preview (corrected)
        func_map = {
            "average": "mean",
            "mean": "mean",
            "sum": "sum",
            "max": "max",
            "min": "min",
            "median": "median"
        }
        pandas_func = func_map.get(func, "mean")

        filter_expr = ""
        for f in plan.get("filters", []):
            filter_expr += f"(df['{f['column']}'] {f['operator']} '{f['value']}']) & "

        if filter_expr:
            filter_expr = filter_expr.rstrip("& ")
            code = f"df[{filter_expr}]['{col}'].{pandas_func}()"
        else:
            code = f"df['{col}'].{pandas_func}()"

        return {col: value}, None, code

    # === groupby aggregate ===
    if op == "groupby":
        group = plan["groupby_column"]
        col = plan["aggregate_column"]
        func = plan["aggregate_function"]

        # ---- build code preview filter expression first ----
        conditions = []
        for f in plan.get("filters", []):
            conditions.append(
                f"(df['{f['column']}'] {f['operator']} '{f['value']}'])"
            )

        if conditions:
            base_df_expr = f"df[{ ' & '.join(conditions) }]"
        else:
            base_df_expr = "df"

        # ---- after filtering, check how many categories remain ----
        unique_vals = df[group].nunique() if group in df.columns else 0

        # ---- if only one category exists → treat as aggregate ----
        if unique_vals <= 1:

            # actual calculation
            if func in ("average", "mean"):
                value = df[col].mean()
            elif func == "sum":
                value = df[col].sum()
            elif func == "max":
                value = df[col].max()
            elif func == "min":
                value = df[col].min()
            elif func == "median":
                value = df[col].median()
            else:
                return {"error": f"Unknown aggregate function {func}"}, None, ""

            label = df[group].iloc[0] if len(df) else group

            # correct preview code:
            code = f"{base_df_expr}['{col}'].{func}()"

            return {label: value}, None, code

        # ---- normal groupby for multi-category results ----
        result = df.groupby(group)[col].agg(func).to_dict()

        fig = px.bar(
            x=list(result.keys()),
            y=list(result.values()),
            labels={"x": group, "y": f"{func}({col})"}
        )

        # correct preview code with filters included
        code = f"{base_df_expr}.groupby('{group}')['{col}'].{func}()"

        return result, fig, code

    # === groupby month ===
    if op == "groupby_month":
        date_col = plan["groupby_column"]
        agg_col = plan["aggregate_column"]

        result = groupby_month(df, date_col, agg_col)
        fig = px.line(x=list(result.keys()), y=list(result.values()))
        code = (
            f"df.groupby(df['{date_col}'].dt.to_period('M'))['{agg_col}'].sum()"
        )

        return result, fig, code

    # fallback
    return {}, None, ""
