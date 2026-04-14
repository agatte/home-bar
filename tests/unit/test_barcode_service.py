"""Tests for barcode service — volume parsing, product parsing, mocked lookups."""
import pytest

from backend.services.barcode_service import BarcodeService


class TestParseVolume:

    def setup_method(self):
        self.service = BarcodeService()

    def test_ml(self):
        assert self.service._parse_volume("750 ml") == 750

    def test_cl(self):
        assert self.service._parse_volume("70 cl") == 700

    def test_liters(self):
        assert self.service._parse_volume("1 l") == 1000

    def test_liters_decimal(self):
        assert self.service._parse_volume("1.75 l") == 1750

    def test_default(self):
        assert self.service._parse_volume("") == 750

    def test_no_match(self):
        assert self.service._parse_volume("unknown") == 750


class TestParseProduct:

    def setup_method(self):
        self.service = BarcodeService()

    def test_extracts_fields(self):
        product = {
            "product_name": "Maker's Mark",
            "brands": "Maker's Mark",
            "quantity": "750 ml",
        }
        result = self.service._parse_product(product, "012345678901")
        assert result is not None
        assert result["name"] == "Maker's Mark"
        assert result["brand"] == "Maker's Mark"
        assert result["volume_ml"] == 750
        assert result["barcode"] == "012345678901"

    def test_no_name_returns_none(self):
        product = {"brands": "Test"}
        result = self.service._parse_product(product, "012345678901")
        assert result is None

    def test_empty_name_returns_none(self):
        product = {"product_name": ""}
        result = self.service._parse_product(product, "012345678901")
        assert result is None

    def test_optional_fields_default(self):
        product = {"product_name": "Test Bottle"}
        result = self.service._parse_product(product, "012345678901")
        assert result is not None
        assert result["brand"] is None
        assert result["volume_ml"] == 750
