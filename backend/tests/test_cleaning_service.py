"""
AI Excel Studio — Tests for DataCleaningService.
"""

from __future__ import annotations

import pandas as pd
import pytest

from app.application.services.cleaning_service import DataCleaningService


class TestDataCleaningService:
    """Unit tests for DataCleaningService operations."""

    def test_clean_whitespace(self) -> None:
        df = pd.DataFrame({
            "Name": ["  Alice   Smith  ", "Bob   Jones ", " Charlie Brown"],
            "City": [" New   York ", "  London  ", "Paris "],
            "Age": [25, 30, 35],
        })

        # Mode: all
        cleaned = DataCleaningService.clean_whitespace(df, columns=["Name", "City"], mode="all")
        assert cleaned["Name"].tolist() == ["Alice Smith", "Bob Jones", "Charlie Brown"]
        assert cleaned["City"].tolist() == ["New York", "London", "Paris"]
        assert cleaned["Age"].tolist() == [25, 30, 35]

        # Mode: strip
        stripped = DataCleaningService.clean_whitespace(df, columns=["Name"], mode="strip")
        assert stripped["Name"].tolist() == ["Alice   Smith", "Bob   Jones", "Charlie Brown"]

    def test_change_case(self) -> None:
        df = pd.DataFrame({
            "Raw": ["alice SMITH", "bob_jones", "charlie-brown", "helloWorld"],
        })

        lower = DataCleaningService.change_case(df, ["Raw"], case_type="lower")
        assert lower["Raw"].tolist() == ["alice smith", "bob_jones", "charlie-brown", "helloworld"]

        upper = DataCleaningService.change_case(df, ["Raw"], case_type="upper")
        assert upper["Raw"].tolist() == ["ALICE SMITH", "BOB_JONES", "CHARLIE-BROWN", "HELLOWORLD"]

        title = DataCleaningService.change_case(df, ["Raw"], case_type="title")
        assert title["Raw"].tolist() == ["Alice Smith", "Bob_Jones", "Charlie-Brown", "Helloworld"]

        snake = DataCleaningService.change_case(df, ["Raw"], case_type="snake")
        assert snake["Raw"].tolist() == ["alice_smith", "bob_jones", "charlie_brown", "hello_world"]

        camel = DataCleaningService.change_case(df, ["Raw"], case_type="camel")
        assert camel["Raw"].tolist() == ["aliceSmith", "bobJones", "charlieBrown", "helloworld"]

    def test_deduplicate_exact(self) -> None:
        df = pd.DataFrame({
            "ID": [1, 2, 2, 3, 4, 4],
            "Name": ["A", "B", "B", "C", "D", "D"],
            "Score": [10, 20, 25, 30, 40, 40],
        })

        # Deduplicate all columns
        dedup_all = DataCleaningService.deduplicate_exact(df)
        assert len(dedup_all) == 5  # Only the (4, D, 40) is exact duplicate

        # Deduplicate by subset (ID)
        dedup_id = DataCleaningService.deduplicate_exact(df, subset=["ID"], keep="first")
        assert len(dedup_id) == 4
        assert dedup_id["Score"].tolist() == [10, 20, 30, 40]

        dedup_last = DataCleaningService.deduplicate_exact(df, subset=["ID"], keep="last")
        assert dedup_last["Score"].tolist() == [10, 25, 30, 40]

    def test_deduplicate_fuzzy(self) -> None:
        df = pd.DataFrame({
            "Company": [
                "Acme Corp",
                "Acme Corporation",
                "Acme Corp Inc",
                "Globex Inc",
                "Globex Corporation",
                "Stark Industries",
            ],
            "Revenue": [100, 110, 120, 200, 210, 300],
        })

        # Threshold 80% should cluster Acme Corp / Acme Corp Inc / Acme Corporation
        cleaned = DataCleaningService.deduplicate_fuzzy(df, column="Company", threshold=75.0)
        assert len(cleaned) < len(df)
        assert "Acme Corp" in cleaned["Company"].values

    def test_standardize_dates(self) -> None:
        df = pd.DataFrame({
            "Dates": ["2026-05-12", "05/12/2026", "12 May 2026", "May 12, 2026", "invalid_date", None],
        })

        std = DataCleaningService.standardize_dates(df, columns=["Dates"], target_format="%Y-%m-%d")
        assert std["Dates"].iloc[0] == "2026-05-12"
        assert std["Dates"].iloc[1] == "2026-05-12"
        assert std["Dates"].iloc[2] == "2026-05-12"
        assert std["Dates"].iloc[3] == "2026-05-12"
        assert std["Dates"].iloc[4] == "invalid_date"
        assert pd.isna(std["Dates"].iloc[5])

    def test_standardize_phone_numbers(self) -> None:
        df = pd.DataFrame({
            "Phone": [
                "(415) 555-2671",
                "+1 415 555 2671",
                "4155552671",
                "1-415-555-2671",
                "not-a-phone",
                None,
            ],
        })

        std = DataCleaningService.standardize_phone_numbers(
            df, columns=["Phone"], default_region="US", format_type="E164"
        )
        assert std["Phone"].iloc[0] == "+14155552671"
        assert std["Phone"].iloc[1] == "+14155552671"
        assert std["Phone"].iloc[2] == "+14155552671"
        assert std["Phone"].iloc[3] == "+14155552671"
        assert std["Phone"].iloc[4] == "not-a-phone"

    def test_split_column(self) -> None:
        df = pd.DataFrame({
            "FullName": ["John Doe", "Jane Smith", "Bob"],
        })

        split_df = DataCleaningService.split_column(
            df, column="FullName", delimiter=" ", new_column_names=["FirstName", "LastName"]
        )
        assert "FirstName" in split_df.columns
        assert "LastName" in split_df.columns
        assert split_df["FirstName"].tolist() == ["John", "Jane", "Bob"]
        assert split_df["LastName"].iloc[0] == "Doe"
        assert split_df["LastName"].iloc[1] == "Smith"
        assert pd.isna(split_df["LastName"].iloc[2]) or split_df["LastName"].iloc[2] is None

    def test_merge_columns(self) -> None:
        df = pd.DataFrame({
            "First": ["John", "Jane"],
            "Last": ["Doe", "Smith"],
        })

        merged_df = DataCleaningService.merge_columns(
            df, columns=["First", "Last"], new_column_name="Full", separator=" ", drop_originals=True
        )
        assert "Full" in merged_df.columns
        assert "First" not in merged_df.columns
        assert merged_df["Full"].tolist() == ["John Doe", "Jane Smith"]

    def test_detect_outliers_iqr_and_zscore(self) -> None:
        # Standard values with a major outlier
        df = pd.DataFrame({
            "Values": [10, 12, 11, 13, 10, 11, 12, 14, 11, 1000],
        })

        iqr_res = DataCleaningService.detect_outliers(df, ["Values"], method="iqr", threshold=1.5)
        assert "Values" in iqr_res
        assert iqr_res["Values"]["outlier_count"] == 1
        assert 9 in iqr_res["Values"]["row_indices"]  # index of 1000

        z_res = DataCleaningService.detect_outliers(df, ["Values"], method="zscore", threshold=2.0)
        assert "Values" in z_res
        assert z_res["Values"]["outlier_count"] == 1

    def test_impute_missing_values(self) -> None:
        df = pd.DataFrame({
            "A": [10.0, 20.0, None, 40.0],
            "B": ["X", None, "X", "Y"],
        })

        # Mean imputation
        imputed_mean = DataCleaningService.impute_missing_values(df, ["A"], strategy="mean")
        assert imputed_mean["A"].iloc[2] == pytest.approx(23.333, rel=1e-2)

        # Mode imputation
        imputed_mode = DataCleaningService.impute_missing_values(df, ["B"], strategy="mode")
        assert imputed_mode["B"].iloc[1] == "X"

        # Constant imputation
        imputed_const = DataCleaningService.impute_missing_values(df, ["B"], strategy="constant", fill_value="Unknown")
        assert imputed_const["B"].iloc[1] == "Unknown"

    def test_filter_and_delete_rows(self) -> None:
        df = pd.DataFrame({
            "Name": ["Alice", "Bob", "Charlie", "David"],
            "Score": [95, 45, 80, 30],
        })

        # Delete rows where Score < 50
        filtered = DataCleaningService.filter_and_delete_rows(df, "Score", "<", 50)
        assert len(filtered) == 2
        assert filtered["Name"].tolist() == ["Alice", "Charlie"]
