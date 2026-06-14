import pandas as pd

def describe_data(df:pd.DataFrame) -> dict:
    """Generate a basic summary of the DataFrame Schema"""

    summary = {
        "num_rows": df.shape[0],
        "num_columns": df.shape[1],
        "column_names" :list(df.columns),
        "data_types" : df.dtypes.astype(str).to_dict(),
        "missing_values" :df.isnull().sum().to_dict()
    }

    return summary

# Summary statistics function
def summary_statistics(df: pd.DataFrame) -> dict:
    """Generate summary statistics for numerical columns in the DataFrame"""
    numeric_df = df.select_dtypes(include=['number'])
    stats = {}

    for col in numeric_df.columns:
        series = numeric_df[col]

        stats[col] = {
            "mean" : float(series.mean()),
            "median" : float(series.median()),
            "std_dev" : float(series.std()),
            "min" : float(series.min()),
            "max" : float(series.max())
      
        }

    return stats

# GroupBy and Aggregate function
def groupby_aggregate(df: pd.DataFrame, groupby_col: str, agg_col: str, agg_func: str = "sum") -> dict:
    """ Perform groupby and aggegation on the DataFrame and return results as a dictonary """

    if groupby_col not in df.columns:
        raise ValueError(f"{groupby_col} not found in the dataset")
    
    if agg_col not in df.columns:
        raise ValueError(f"{agg_col} not found in the dataset")
    
    if agg_func not in ["sum", "mean", "median", "max", "min", "count"]:
        raise ValueError("Invalid agg_func. Choose from sum, mean, count, median, max, min.")
    
    # Perform groupby and aggregation
    result = (
        df.groupby(groupby_col)[agg_col]
        .agg(agg_func)
        .dropna()
        .to_dict()
    )

    #Convert numpy types to native python types for JSON serialization
    clean_result = {str(k) : float(v) for k,v in result.items()}
    return clean_result

# Date column detection function
def detect_date_columns(df: pd.DataFrame) -> list:
    """Detect columns that are of datetime type"""
    date_col = []
    for col in df.columns:
        series = df[col]

        #Skip pure numeric columns
        if pd.api.types.is_numeric_dtype(series):
            continue
        
        parsed = pd.to_datetime(series, errors='coerce')
        succes_rate = parsed.notna().mean()

        if succes_rate >= 0.7:
            date_col.append(col)
        
    return date_col

def groupby_month(df: pd.DataFrame, date_col: str, agg_col: str, agg_func: str = "sum") -> dict:
    """
    Groups a dataset by year-month for a given date column.
    Useful for sales by month, revenue by month, etc.
    """

    # Ensure agg_col is numeric
    if not pd.api.types.is_numeric_dtype(df[agg_col]):
        raise ValueError(f"{agg_col} is not numeric. Monthly aggregation requires a numeric column.")

    if date_col not in df.columns:
        raise ValueError(f"{date_col} not found in the dataset")
    
    if agg_col not in df.columns:
        raise ValueError(f"{agg_col} not found in the dataset")
    
    
    #Convert date column to datetime
    df = df.copy()
    df[date_col] = pd.to_datetime(df[date_col], errors='coerce')

    #Remove rows with invalid dates
    df = df.dropna(subset = [date_col])

    # Create a YYYY-MM string column
    if not pd.api.types.is_datetime64_any_dtype(df[date_col]):
        raise ValueError(f"{date_col} could not be converted to datetime.")
    df['year_month'] = df[date_col].dt.to_period('M').astype(str)

    # Perform groupby and aggregation
    result = (
        df.groupby('year_month')[agg_col]
        .agg(agg_func)
        .dropna()
        .to_dict()
    )

    #Convert numpy types to native python types for JSON serialization
    clean_result = {str(k) : float(v) for k,v in result.items()}

    return clean_result

def classify_columns(df: pd.DataFrame) -> dict:
    """
    Classifies dataset columns into semantic types:
    numeric, categorical, datetime, boolean, identifier, text.
    """
    classification = {
        "numeric" : [],
        "categorical" : [],
        "datetime" : [],
        "boolean" : [],
        "identifier" : [],
        "text" : []
    }

    datetime_cols = detect_date_columns(df)

    for col in df.columns:
        series = df[col]
        non_null = series.dropna()
        n = len(non_null)
        nunique = non_null.nunique() if n > 0 else 0
        unique_ratio = (nunique / n) if n > 0 else 0

        # Datetime
        if col in datetime_cols:
            classification["datetime"].append(col)
            continue

        # Boolean detection
        if pd.api.types.is_bool_dtype(series):
            classification["boolean"].append(col)
            continue

        if n > 0:
            lowered = non_null.astype(str).str.strip().str.lower()
            unique_vals = set(lowered.unique())
            if unique_vals.issubset({"0", "1", "true", "false", "yes", "no"}):
                classification["boolean"].append(col)
                continue

        # Identifier: very high cardinality (strings or numbers) and enough unique values
        if n > 0 and nunique >= max(20, 0.9 * n):
            classification["identifier"].append(col)
            continue
        #Numeric
        if pd.api.types.is_numeric_dtype(series):
            classification["numeric"].append(col)
            continue

        # Text: long average string length
        avg_len = non_null.astype(str).map(len).mean() if n > 0 else 0
        if avg_len > 30:
            classification["text"].append(col)
            continue

        # Categorical: low cardinality relative to rows or small absolute unique count
        if n > 0 and nunique <= max(50, 0.05 * n):
            classification["categorical"].append(col)
            continue

        # Fallback
        classification["categorical"].append(col)

    return classification


def _json_safe_value(value):
    if pd.isna(value):
        return None
    if hasattr(value, "item"):
        value = value.item()
    return str(value) if not isinstance(value, (int, float, bool, str)) else value


def build_column_context(df: pd.DataFrame, max_sample_values: int = 8) -> dict:
    """
    Builds compact dataset context for the LLM planner.
    Includes semantic column classes plus sample categorical values for filters.
    """
    classes = classify_columns(df)
    context = {
        "columns": list(df.columns),
        "classes": classes,
        "sample_values": {},
        "numeric_ranges": {},
        "datetime_ranges": {},
    }

    sample_columns = classes["categorical"] + classes["boolean"]
    for col in sample_columns:
        values = (
            df[col]
            .dropna()
            .drop_duplicates()
            .head(max_sample_values)
            .map(_json_safe_value)
            .tolist()
        )
        context["sample_values"][col] = values

    for col in classes["numeric"]:
        numeric = pd.to_numeric(df[col], errors="coerce").dropna()
        if not numeric.empty:
            context["numeric_ranges"][col] = {
                "min": _json_safe_value(numeric.min()),
                "max": _json_safe_value(numeric.max()),
            }

    for col in classes["datetime"]:
        parsed = pd.to_datetime(df[col], errors="coerce").dropna()
        if not parsed.empty:
            context["datetime_ranges"][col] = {
                "min": str(parsed.min().date()),
                "max": str(parsed.max().date()),
            }

    return context
