import re
from typing import Dict, List

def _find_column_from_keywords(question: str, candidates: List[str], extra_map: Dict[str, str] = None):
    """
    Tries to map words in the question to a column name.
    - First via explicit synonym map (extra_map)
    - Then by substring match on column names
    """
    q = question.lower()

    # 1) Check explicit synonyms map
    if extra_map:
        for key, col in extra_map.items():
            if key in q and col in candidates:
                return col

    # 2) Substring match on column names
    for col in candidates:
        if col.lower() in q:
            return col

    return None


def decide_tool(question: str, column_classes: Dict) -> Dict:
    """
    Smarter router:
    - Chooses which tool to use
    - Tries to infer groupby column, aggregation column, and function
    Returns dict:
      {
        "tool": "...",
        "params": { ... }
      }
    """
    q = question.lower()

    numeric_cols = column_classes.get("numeric", [])
    categorical_cols = column_classes.get("categorical", [])
    datetime_cols = column_classes.get("datetime", [])

    #  1. Monthly / time trend
    if "month" in q or "monthly" in q or "trend" in q:
        # Prefer Sales as default measure
        sales_col = None
        for col in numeric_cols:
            if "sales" in col.lower():
                sales_col = col
                break
        if not sales_col and numeric_cols:
            sales_col = numeric_cols[0]

        date_col = None
        # Prefer Order Date for time trend
        for col in datetime_cols:
            if "order" in col.lower():
                date_col = col
                break
        if not date_col and datetime_cols:
            date_col = datetime_cols[0]

        return {
            "tool": "groupby_month",
            "params": {
                "date_col": date_col,
                "agg_col": sales_col,
                "agg_func": "sum"
            }
        }

    #  2. GroupBy style questions ("by X")
    if " by " in q:
        # Map measure (agg column)
        measure_synonyms = {
            "sales": "Sales",
            "revenue": "Sales",
            "profit": "Profit",
            "margin": "Profit",
            "quantity": "Quantity",
            "units": "Quantity",
            "discount": "Discount"
        }
        agg_col = _find_column_from_keywords(q, numeric_cols, measure_synonyms)
        if not agg_col and numeric_cols:
            agg_col = numeric_cols[0]

        # Map grouping column (dimension)
        dim_synonyms = {
            "category": "Category",
            "sub category": "Sub-Category",
            "subcategory": "Sub-Category",
            "segment": "Segment",
            "region": "Region",
            "state": "State",
            "city": "City",
            "customer": "Customer Name",
            "product": "Product Name"
        }
        groupby_col = _find_column_from_keywords(q, categorical_cols, dim_synonyms)
        if not groupby_col and categorical_cols:
            groupby_col = categorical_cols[0]

        # Decide aggregation function from words
        if any(w in q for w in ["average", "avg", "mean"]):
            agg_func = "mean"
        elif any(w in q for w in ["max", "highest", "top"]):
            agg_func = "max"
        elif any(w in q for w in ["min", "lowest", "bottom"]):
            agg_func = "min"
        elif "count" in q or "how many" in q:
            agg_func = "count"
        else:
            agg_func = "sum"

        return {
            "tool": "groupby_aggregate",
            "params": {
                "groupby_col": groupby_col,
                "agg_col": agg_col,
                "agg_func": agg_func
            }
        }

    #  3. Summary / stats 
    if any(word in q for word in ["summary", "describe", "statistics", "average", "mean", "median"]):
        return {
            "tool": "summary_statistics",
            "params": {}
        }

    #  4. Fallback: schema description 
    return {
        "tool": "describe_data",
        "params": {}
    }
