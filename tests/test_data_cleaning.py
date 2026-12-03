"""Tests for the cleaning pipeline: one test per recorded decision or rule."""
import pandas as pd
import pytest

from src.data_cleaning import UNKNOWN, clean, drop_out_of_window, rename_columns, validate

RAW_COLUMNS = [
    "Order Date",
    "Purchase Price Per Unit",
    "Quantity",
    "Shipping Address State",
    "Title",
    "ASIN/ISBN (Product Code)",
    "Category",
    "Survey ResponseID",
]


def row(date="2020-05-01", price=10.0, qty=1.0, state="NJ", title="Item",
        code="B0001", category="PET_FOOD", customer="R_1"):
    """One raw purchase line with sensible defaults; override only what a test needs."""
    return [date, price, qty, state, title, code, category, customer]


def make_raw(*rows):
    """Build a small raw table with the original column names."""
    df = pd.DataFrame(list(rows), columns=RAW_COLUMNS)
    df["Order Date"] = pd.to_datetime(df["Order Date"])
    return df


def test_rename_columns_uses_snake_case():
    renamed = rename_columns(make_raw(row()))
    assert list(renamed.columns) == [
        "order_date", "unit_price", "quantity", "shipping_state",
        "title", "product_code", "category", "customer_id",
    ]


def test_validate_accepts_valid_data():
    df = rename_columns(make_raw(row()))
    assert validate(df) is df


def test_validate_rejects_price_of_zero():
    df = rename_columns(make_raw(row(price=0.0)))
    with pytest.raises(ValueError, match="prices"):
        validate(df)


def test_validate_rejects_fractional_quantity():
    df = rename_columns(make_raw(row(qty=1.5)))
    with pytest.raises(ValueError, match="quantities"):
        validate(df)


def test_validate_rejects_missing_customer_id():
    df = rename_columns(make_raw(row(customer=None)))
    with pytest.raises(ValueError, match="customer"):
        validate(df)


def test_out_of_window_record_is_dropped_but_late_2023_is_kept():
    """D-002: the 2024 record goes, the late-2023 records stay."""
    df = rename_columns(make_raw(row(date="2023-09-01"), row(date="2024-08-15")))
    result = drop_out_of_window(df)
    assert list(result["order_date"].dt.year) == [2023]


def test_duplicate_rows_are_kept():
    """D-006: exact duplicates are real purchase lines."""
    cleaned = clean(make_raw(row(), row()))
    assert len(cleaned) == 2


def test_extreme_prices_and_quantities_are_kept_unchanged():
    """D-008: nothing is capped or deleted."""
    cleaned = clean(make_raw(row(price=6398.95), row(price=0.15, qty=339.0)))
    assert 6398.95 in cleaned["unit_price"].values
    assert 339 in cleaned["quantity"].values


def test_gift_cards_are_flagged():
    """D-007: any category containing GIFT_CARD is flagged; missing categories are not."""
    categories = ["GIFT_CARD", "ABIS_GIFT_CARD", "ELECTRONIC_GIFT_CARD", "PET_FOOD", None]
    raw = make_raw(*[row(category=c, customer=f"R_{i}") for i, c in enumerate(categories)])
    cleaned = clean(raw)
    assert cleaned["is_gift_card"].tolist() == [True, True, True, False, False]


def test_missing_state_and_category_are_labelled_unknown_but_title_is_not():
    """D-009: state and category get an explicit label; titles stay missing."""
    cleaned = clean(make_raw(row(state=None, category=None, title=None)))
    assert cleaned.loc[0, "shipping_state"] == UNKNOWN
    assert cleaned.loc[0, "category"] == UNKNOWN
    assert pd.isna(cleaned.loc[0, "title"])


def test_line_value_is_price_times_quantity():
    cleaned = clean(make_raw(row(price=2.5, qty=4.0)))
    assert cleaned.loc[0, "line_value"] == 10.0


def test_quantity_is_stored_as_whole_numbers():
    cleaned = clean(make_raw(row(qty=3.0)))
    assert cleaned["quantity"].dtype == "int64"


def test_clean_does_not_modify_its_input():
    """The raw data is never changed, only copied and transformed."""
    raw = make_raw(row(), row(date="2024-08-15"))
    before = raw.copy(deep=True)
    clean(raw)
    pd.testing.assert_frame_equal(raw, before)