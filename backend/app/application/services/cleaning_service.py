"""
AI Excel Studio — Data Cleaning & Transformation Service.

Provides deterministic data cleaning, enrichment, fuzzy deduplication,
date/phone normalization, column splitting/merging, statistical outlier detection,
and missing value imputation on pandas DataFrames and Excel workbooks.
"""

from __future__ import annotations

import re
from typing import Any, Literal

import numpy as np
import pandas as pd
import phonenumbers
from dateutil import parser as date_parser
from rapidfuzz import fuzz

from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger("data_cleaning_service")


class DataCleaningService:
    """Deterministic operations for tabular data cleaning and transformation."""

    @staticmethod
    def clean_whitespace(
        df: pd.DataFrame,
        columns: list[str] | None = None,
        mode: Literal["strip", "collapse", "all"] = "all",
    ) -> pd.DataFrame:
        """
        Clean whitespace from string columns.

        - 'strip': Removes leading and trailing whitespace.
        - 'collapse': Replaces multiple consecutive whitespace characters with a single space.
        - 'all': Strips leading/trailing and collapses inner whitespace.
        """
        df_clean = df.copy()
        target_cols = columns or [
            col for col in df_clean.columns if df_clean[col].dtype == "object"
        ]

        for col in target_cols:
            if col not in df_clean.columns:
                continue

            def _clean_str(val: Any) -> Any:
                if not isinstance(val, str):
                    return val
                if mode == "strip":
                    return val.strip()
                elif mode == "collapse":
                    return re.sub(r"\s+", " ", val)
                else:  # "all"
                    return re.sub(r"\s+", " ", val).strip()

            df_clean[col] = df_clean[col].apply(_clean_str)

        logger.info("Cleaned whitespace", columns=target_cols, mode=mode)
        return df_clean

    @staticmethod
    def change_case(
        df: pd.DataFrame,
        columns: list[str],
        case_type: Literal["lower", "upper", "title", "sentence", "snake", "camel"] = "title",
    ) -> pd.DataFrame:
        """Standardize text casing across specified columns."""
        df_clean = df.copy()

        def _to_snake(s: str) -> str:
            s = re.sub(r"[\s\-_]+", "_", s)
            s = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", s)
            return s.lower().strip("_")

        def _to_camel(s: str) -> str:
            words = re.split(r"[\s\-_]+", s)
            if not words:
                return ""
            return words[0].lower() + "".join(w.capitalize() for w in words[1:])

        def _to_sentence(s: str) -> str:
            if not s:
                return ""
            return s[0].upper() + s[1:].lower()

        for col in columns:
            if col not in df_clean.columns:
                continue

            def _transform_val(val: Any) -> Any:
                if not isinstance(val, str) or not val.strip():
                    return val
                text = val.strip()
                if case_type == "lower":
                    return text.lower()
                elif case_type == "upper":
                    return text.upper()
                elif case_type == "title":
                    return text.title()
                elif case_type == "sentence":
                    return _to_sentence(text)
                elif case_type == "snake":
                    return _to_snake(text)
                elif case_type == "camel":
                    return _to_camel(text)
                return text

            df_clean[col] = df_clean[col].apply(_transform_val)

        logger.info("Changed text case", columns=columns, case_type=case_type)
        return df_clean

    @staticmethod
    def deduplicate_exact(
        df: pd.DataFrame,
        subset: list[str] | None = None,
        keep: Literal["first", "last", "none"] = "first",
    ) -> pd.DataFrame:
        """
        Remove exact duplicate rows.

        - 'first': Keep first occurrence.
        - 'last': Keep last occurrence.
        - 'none': Drop all duplicates.
        """
        df_clean = df.copy()
        valid_subset = [c for c in (subset or []) if c in df_clean.columns] or None

        keep_val: Literal["first", "last", False] = (
            False if keep == "none" else keep
        )

        before_count = len(df_clean)
        df_clean = df_clean.drop_duplicates(subset=valid_subset, keep=keep_val).reset_index(drop=True)
        dropped_count = before_count - len(df_clean)

        logger.info(
            "Exact deduplication applied",
            dropped_rows=dropped_count,
            remaining_rows=len(df_clean),
        )
        return df_clean

    @staticmethod
    def deduplicate_fuzzy(
        df: pd.DataFrame,
        column: str,
        threshold: float = 85.0,
        keep: Literal["first", "last"] = "first",
    ) -> pd.DataFrame:
        """
        Deduplicate rows based on fuzzy text matching in a specific column using RapidFuzz.

        Rows with similarity score >= threshold are clustered as duplicates.
        """
        if column not in df.columns:
            raise AppError(f"Column '{column}' not found in DataFrame.", error_code="COLUMN_NOT_FOUND", status_code=400)

        df_clean = df.copy()
        values = df_clean[column].fillna("").astype(str).tolist()
        n = len(values)

        visited = set()
        to_drop = set()

        for i in range(n):
            if i in visited or not values[i].strip():
                continue

            visited.add(i)
            cluster = [i]

            for j in range(i + 1, n):
                if j in visited or not values[j].strip():
                    continue

                sim = fuzz.token_sort_ratio(values[i], values[j])
                if sim >= threshold:
                    visited.add(j)
                    cluster.append(j)

            if len(cluster) > 1:
                if keep == "first":
                    to_drop.update(cluster[1:])
                elif keep == "last":
                    to_drop.update(cluster[:-1])

        df_result = df_clean.drop(index=list(to_drop)).reset_index(drop=True)
        logger.info(
            "Fuzzy deduplication applied",
            column=column,
            threshold=threshold,
            dropped_rows=len(to_drop),
            remaining_rows=len(df_result),
        )
        return df_result

    @staticmethod
    def standardize_dates(
        df: pd.DataFrame,
        columns: list[str],
        target_format: str = "%Y-%m-%d",
    ) -> pd.DataFrame:
        """Standardize date strings in specified columns into a target format."""
        df_clean = df.copy()

        def _parse_and_format(val: Any) -> Any:
            if val is None or pd.isna(val) or val == "":
                return val
            if isinstance(val, (pd.Timestamp, np.datetime64)):
                return pd.to_datetime(val).strftime(target_format)

            val_str = str(val).strip()
            if not val_str:
                return val

            try:
                parsed_dt = date_parser.parse(val_str, fuzzy=False)
                return parsed_dt.strftime(target_format)
            except Exception:
                return val

        for col in columns:
            if col in df_clean.columns:
                df_clean[col] = df_clean[col].apply(_parse_and_format)

        logger.info("Standardized dates", columns=columns, target_format=target_format)
        return df_clean

    @staticmethod
    def standardize_phone_numbers(
        df: pd.DataFrame,
        columns: list[str],
        default_region: str = "US",
        format_type: Literal["E164", "NATIONAL", "INTERNATIONAL"] = "E164",
    ) -> pd.DataFrame:
        """Parse and standardize phone numbers to E.164, National, or International formatting."""
        df_clean = df.copy()

        fmt_map = {
            "E164": phonenumbers.PhoneNumberFormat.E164,
            "NATIONAL": phonenumbers.PhoneNumberFormat.NATIONAL,
            "INTERNATIONAL": phonenumbers.PhoneNumberFormat.INTERNATIONAL,
        }
        chosen_format = fmt_map.get(format_type, phonenumbers.PhoneNumberFormat.E164)

        def _format_phone(val: Any) -> Any:
            if val is None or pd.isna(val) or val == "":
                return val
            val_str = str(val).strip()
            if not val_str:
                return val

            try:
                parsed = phonenumbers.parse(val_str, default_region)
                if phonenumbers.is_valid_number(parsed):
                    return phonenumbers.format_number(parsed, chosen_format)
                return val
            except Exception:
                return val

        for col in columns:
            if col in df_clean.columns:
                df_clean[col] = df_clean[col].apply(_format_phone)

        logger.info(
            "Standardized phone numbers",
            columns=columns,
            region=default_region,
            format_type=format_type,
        )
        return df_clean

    @staticmethod
    def split_column(
        df: pd.DataFrame,
        column: str,
        delimiter: str = ",",
        new_column_names: list[str] | None = None,
        max_splits: int = -1,
    ) -> pd.DataFrame:
        """Split a single text column into multiple columns by delimiter."""
        if column not in df.columns:
            raise AppError(f"Column '{column}' not found.", error_code="COLUMN_NOT_FOUND", status_code=400)

        df_clean = df.copy()
        split_series = df_clean[column].fillna("").astype(str).str.split(delimiter, n=max_splits, expand=True)

        num_new_cols = split_series.shape[1]
        col_names = (
            new_column_names[:num_new_cols]
            if new_column_names and len(new_column_names) >= num_new_cols
            else [f"{column}_{i + 1}" for i in range(num_new_cols)]
        )

        split_series.columns = col_names

        # Insert new columns right after the original column
        col_idx = df_clean.columns.get_loc(column)
        for i, new_col in enumerate(col_names):
            df_clean.insert(col_idx + 1 + i, new_col, split_series[new_col].str.strip())

        logger.info("Split column", original=column, new_columns=col_names, delimiter=delimiter)
        return df_clean

    @staticmethod
    def merge_columns(
        df: pd.DataFrame,
        columns: list[str],
        new_column_name: str,
        separator: str = " ",
        drop_originals: bool = False,
    ) -> pd.DataFrame:
        """Concatenate multiple columns into a single unified column."""
        valid_cols = [c for c in columns if c in df.columns]
        if not valid_cols:
            raise AppError("No valid columns specified for merge.", error_code="INVALID_COLUMNS", status_code=400)

        df_clean = df.copy()

        def _join_row(row: pd.Series) -> str:
            vals = [str(row[c]).strip() for c in valid_cols if row[c] is not None and not pd.isna(row[c])]
            return separator.join(v for v in vals if v)

        df_clean[new_column_name] = df_clean.apply(_join_row, axis=1)

        if drop_originals:
            df_clean = df_clean.drop(columns=[c for c in valid_cols if c != new_column_name])

        logger.info(
            "Merged columns",
            sources=valid_cols,
            target=new_column_name,
            separator=separator,
        )
        return df_clean

    @staticmethod
    def detect_outliers(
        df: pd.DataFrame,
        columns: list[str],
        method: Literal["iqr", "zscore"] = "iqr",
        threshold: float = 1.5,
    ) -> dict[str, Any]:
        """
        Detect statistical anomalies / outliers in numeric columns.

        - 'iqr': Outliers beyond Q1 - 1.5*IQR or Q3 + 1.5*IQR.
        - 'zscore': Outliers with absolute Z-score >= threshold (default 3.0).
        """
        results: dict[str, Any] = {}

        for col in columns:
            if col not in df.columns:
                continue

            series = pd.to_numeric(df[col], errors="coerce").dropna()
            if len(series) < 4:
                continue

            outlier_indices: list[int] = []
            bounds: dict[str, float] = {}

            if method == "iqr":
                q1 = float(series.quantile(0.25))
                q3 = float(series.quantile(0.75))
                iqr = q3 - q1
                lower = q1 - threshold * iqr
                upper = q3 + threshold * iqr
                bounds = {"lower": lower, "upper": upper, "q1": q1, "q3": q3, "iqr": iqr}

                mask = (series < lower) | (series > upper)
                outlier_indices = series[mask].index.tolist()

            elif method == "zscore":
                mean = float(series.mean())
                std = float(series.std())
                if std > 0:
                    z_scores = np.abs((series - mean) / std)
                    mask = z_scores >= threshold
                    outlier_indices = series[mask].index.tolist()
                    bounds = {
                        "mean": mean,
                        "std": std,
                        "lower": mean - threshold * std,
                        "upper": mean + threshold * std,
                    }

            results[col] = {
                "outlier_count": len(outlier_indices),
                "row_indices": outlier_indices,
                "bounds": bounds,
                "values": series.loc[outlier_indices].tolist(),
            }

        return results

    @staticmethod
    def impute_missing_values(
        df: pd.DataFrame,
        columns: list[str],
        strategy: Literal["mean", "median", "mode", "forward", "backward", "constant"] = "constant",
        fill_value: Any = None,
    ) -> pd.DataFrame:
        """Fill missing/null values across specified columns using a chosen statistical strategy."""
        df_clean = df.copy()

        for col in columns:
            if col not in df_clean.columns:
                continue

            if strategy == "mean":
                numeric_val = pd.to_numeric(df_clean[col], errors="coerce").mean()
                df_clean[col] = df_clean[col].fillna(numeric_val)
            elif strategy == "median":
                numeric_val = pd.to_numeric(df_clean[col], errors="coerce").median()
                df_clean[col] = df_clean[col].fillna(numeric_val)
            elif strategy == "mode":
                mode_vals = df_clean[col].mode()
                if not mode_vals.empty:
                    df_clean[col] = df_clean[col].fillna(mode_vals[0])
            elif strategy == "forward":
                df_clean[col] = df_clean[col].ffill()
            elif strategy == "backward":
                df_clean[col] = df_clean[col].bfill()
            elif strategy == "constant":
                df_clean[col] = df_clean[col].fillna(fill_value if fill_value is not None else "")

        logger.info("Imputed missing values", columns=columns, strategy=strategy)
        return df_clean

    @staticmethod
    def filter_and_delete_rows(
        df: pd.DataFrame,
        column: str,
        operator: Literal["==", "!=", ">", "<", ">=", "<=", "contains", "is_null", "is_not_null"],
        value: Any = None,
    ) -> pd.DataFrame:
        """Filter out / delete rows matching the specified condition."""
        if column not in df.columns:
            raise AppError(f"Column '{column}' not found.", error_code="COLUMN_NOT_FOUND", status_code=400)

        df_clean = df.copy()
        series = df_clean[column]

        if operator == "==":
            mask = series == value
        elif operator == "!=":
            mask = series != value
        elif operator == ">":
            mask = pd.to_numeric(series, errors="coerce") > float(value)
        elif operator == "<":
            mask = pd.to_numeric(series, errors="coerce") < float(value)
        elif operator == ">=":
            mask = pd.to_numeric(series, errors="coerce") >= float(value)
        elif operator == "<=":
            mask = pd.to_numeric(series, errors="coerce") <= float(value)
        elif operator == "contains":
            mask = series.fillna("").astype(str).str.contains(str(value), regex=False, case=False)
        elif operator == "is_null":
            mask = series.isna() | (series == "")
        elif operator == "is_not_null":
            mask = series.notna() & (series != "")
        else:
            raise AppError(f"Unsupported operator: {operator}", error_code="INVALID_OPERATOR", status_code=400)

        # Delete matching rows
        df_result = df_clean[~mask].reset_index(drop=True)
        deleted_count = len(df_clean) - len(df_result)

        logger.info(
            "Filtered and deleted rows",
            column=column,
            operator=operator,
            value=value,
            deleted_rows=deleted_count,
            remaining_rows=len(df_result),
        )
        return df_result
