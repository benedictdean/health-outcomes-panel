import pandas as pd


def missingness_by(
    df: pd.DataFrame,
    group_by: list[str] | None = None,
) -> pd.DataFrame:
    """Report missing-value counts and percentages by column and optional groups."""
    if df.empty:
        raise ValueError("DataFrame must not be empty.")

    group_columns = group_by or []

    missing_columns = set(group_columns) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Grouping columns not found: {missing_columns}")

    value_columns = [column for column in df.columns if column not in group_columns]

    grouped = df.groupby(group_columns, dropna=False) if group_columns else [(None, df)]

    results = []

    for group_values, group in grouped:
        if group_columns:
            if len(group_columns) == 1 and not isinstance(group_values, tuple):
                group_values = (group_values,)

            group_data = dict(zip(group_columns, group_values))
        else:
            group_data = {}

        for column in value_columns:
            missing_count = int(group[column].isna().sum())
            total_count = len(group)

            results.append(
                {
                    **group_data,
                    "column": column,
                    "missing_count": missing_count,
                    "total_count": total_count,
                    "missing_pct": missing_count / total_count * 100,
                }
            )

    return pd.DataFrame(results)


def check_unique_keys(
    df: pd.DataFrame,
    keys: list[str],
) -> bool:
    """Return True if the specified columns uniquely identify every row."""
    if not keys:
        raise ValueError("At least one key column must be provided.")

    missing_columns = set(keys) - set(df.columns)
    if missing_columns:
        raise ValueError(f"Key columns not found: {missing_columns}")

    return not df.duplicated(subset=keys).any()


def check_ranges(
    df: pd.DataFrame,
    ranges: dict[str, tuple[float, float]],
) -> pd.DataFrame:
    """Report values outside inclusive minimum and maximum bounds."""
    results = []

    for column, (minimum, maximum) in ranges.items():
        if column not in df.columns:
            raise ValueError(f"Column not found: {column}")

        if minimum > maximum:
            raise ValueError(f"Invalid range for {column}: minimum exceeds maximum.")

        invalid = df[column].notna() & ((df[column] < minimum) | (df[column] > maximum))

        results.append(
            {
                "column": column,
                "minimum": minimum,
                "maximum": maximum,
                "invalid_count": int(invalid.sum()),
            }
        )

    return pd.DataFrame(results)


def coverage_table(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate non-missing observation coverage for each indicator."""
    required = {"indicator_code", "indicator_name", "value"}
    missing_columns = required - set(df.columns)

    if missing_columns:
        raise ValueError(f"Required columns not found: {missing_columns}")

    coverage = (
        df.groupby(
            ["indicator_code", "indicator_name"],
            dropna=False,
        )
        .agg(
            total_records=("value", "size"),
            non_null_records=("value", "count"),
        )
        .reset_index()
    )

    coverage["missing_records"] = (
        coverage["total_records"] - coverage["non_null_records"]
    )

    coverage["completeness_pct"] = (
        coverage["non_null_records"] / coverage["total_records"] * 100
    )

    return coverage
