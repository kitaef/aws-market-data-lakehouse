import numpy as np
import pandas as pd

REQUIRED_COLUMNS = {
    "base_currency",
    "target_currency",
    "rate",
    "rate_date",
    "ingested_at",
}


class DataQualityError(ValueError):
    """Raised when normalized market data fails quality checks."""


def validate_rates(df: pd.DataFrame) -> None:
    if df.empty:
        raise DataQualityError("DataFrame is empty")

    missing = REQUIRED_COLUMNS.difference(df.columns)
    if missing:
        raise DataQualityError(
            f"Missing required columns: {', '.join(sorted(missing))}"
        )

    if df["rate"].isna().any():
        raise DataQualityError("Rate contains null values")

    numeric_rates = pd.to_numeric(df["rate"], errors="coerce")
    if numeric_rates.isna().any() or (numeric_rates <= 0).any() or np.isinf(numeric_rates).any():
        raise DataQualityError("Rate must contain finite values greater than zero")

    duplicate_columns = ["base_currency", "target_currency", "rate_date"]
    if df.duplicated(subset=duplicate_columns, keep=False).any():
        raise DataQualityError(
            "Duplicate records found for base_currency, target_currency, and rate_date"
        )
