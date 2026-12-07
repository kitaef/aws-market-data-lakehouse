import pandas as pd
import pytest
import requests

from src.extractor import fetch_exchange_rates
from src.transformer import transform_rates
from src.validator import DataQualityError, validate_rates


@pytest.fixture
def valid_payload():
    return {
        "amount": 1,
        "base": "USD",
        "date": "2024-01-15",
        "rates": {"EUR": 0.91, "GBP": 0.79, "JPY": 148.2},
    }


def test_json_to_dataframe(valid_payload):
    df = transform_rates(valid_payload)

    assert list(df.columns) == [
        "base_currency",
        "target_currency",
        "rate",
        "rate_date",
        "ingested_at",
    ]
    assert len(df) == 3
    assert set(df["target_currency"]) == {"EUR", "GBP", "JPY"}
    assert (df["rate"] > 0).all()


def test_non_object_api_payload_raises_type_error(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = b"[]"
    monkeypatch.setattr(requests.Session, "get", lambda *args, **kwargs: response)

    with pytest.raises(TypeError, match="non-object JSON payload"):
        fetch_exchange_rates("2024-01-15")


def test_fetch_uses_frankfurter_v1_endpoint(monkeypatch):
    response = requests.Response()
    response.status_code = 200
    response._content = (
        b'{"amount":1,"base":"USD","date":"2024-01-15","rates":{"EUR":0.91}}'
    )
    request = {}

    def fake_get(_session, url, **kwargs):
        request["url"] = url
        request["params"] = kwargs["params"]
        return response

    monkeypatch.setattr(requests.Session, "get", fake_get)

    fetch_exchange_rates("2024-01-15", base_currency="eur")

    assert request == {
        "url": "https://api.frankfurter.dev/v1/2024-01-15",
        "params": {"from": "EUR"},
    }


def test_valid_data_passes_quality_gate(valid_payload):
    df = transform_rates(valid_payload)
    validate_rates(df)


def test_negative_rate_raises_data_quality_error(valid_payload):
    df = transform_rates(valid_payload)
    df.loc[df.index[0], "rate"] = -1
    with pytest.raises(DataQualityError):
        validate_rates(df)


def test_missing_columns_raise_data_quality_error():
    df = pd.DataFrame({"base_currency": ["USD"], "rate": [1.0]})
    with pytest.raises(DataQualityError):
        validate_rates(df)


def test_duplicate_records_raise_data_quality_error(valid_payload):
    df = transform_rates(valid_payload)
    df = pd.concat([df, df.iloc[[0]]], ignore_index=True)
    with pytest.raises(DataQualityError):
        validate_rates(df)
