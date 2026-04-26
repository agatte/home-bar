"""Tests for import pipeline — pure functions, no DB required."""
import pytest

from backend.services.import_pipeline import infer_cocktail_color, normalize_measurement


class TestNormalizeMeasurement:
    """Tests for normalize_measurement()."""

    def test_standard_oz(self):
        amount, unit = normalize_measurement("1 oz")
        assert amount == 1.0
        assert unit == "oz"

    def test_fractional_oz(self):
        amount, unit = normalize_measurement("1 1/2 oz")
        assert amount == 1.5
        assert unit == "oz"

    def test_fraction_with_space(self):
        # "1 1/2 oz" parses correctly as mixed fraction
        amount, unit = normalize_measurement("1 1/2 oz")
        assert amount == 1.5
        assert unit == "oz"

    def test_bare_fraction(self):
        # Bare fraction like "1/2 oz" parses as 0.5 oz (the regex uses a
        # lookahead so the whole-number group doesn't eat the numerator).
        amount, unit = normalize_measurement("1/2 oz")
        assert amount == 0.5
        assert unit == "oz"

    def test_decimal_under_one(self):
        # Sub-1 decimals like "0.5 oz" should parse cleanly, not as
        # whole=0 + remainder=".5 oz".
        amount, unit = normalize_measurement("0.5 oz")
        assert amount == 0.5
        assert unit == "oz"

    def test_unicode_fraction_half(self):
        amount, unit = normalize_measurement("1\u00bd oz")
        assert amount == 1.5
        assert unit == "oz"

    def test_unicode_fraction_quarter(self):
        amount, unit = normalize_measurement("\u00bc oz")
        assert amount == 0.25
        assert unit == "oz"

    def test_dashes(self):
        amount, unit = normalize_measurement("2 dashes")
        assert amount == 2.0
        assert unit == "dash"

    def test_cl(self):
        amount, unit = normalize_measurement("1 cl")
        assert amount == 1.0
        assert unit == "cl"

    def test_juice_of(self):
        amount, unit = normalize_measurement("Juice of 1")
        assert amount == 1.0
        assert unit == "whole"

    def test_juice_of_no_number(self):
        amount, unit = normalize_measurement("Juice of Lemon")
        assert amount == 1.0
        assert unit == "whole"

    def test_top_with(self):
        amount, unit = normalize_measurement("Top with")
        assert amount is None
        assert unit == "top"

    def test_empty_string(self):
        amount, unit = normalize_measurement("")
        assert amount is None
        assert unit is None

    def test_whitespace_only(self):
        amount, unit = normalize_measurement("   ")
        assert amount is None
        assert unit is None

    def test_rinse(self):
        amount, unit = normalize_measurement("Rinse glass")
        assert amount is None
        assert unit == "rinse"

    def test_to_taste(self):
        amount, unit = normalize_measurement("Salt to taste")
        assert amount is None
        assert unit == "to taste"

    def test_garnish(self):
        amount, unit = normalize_measurement("Garnish")
        assert amount is None
        assert unit == "garnish"

    def test_decimal_in_leading_position(self):
        # "2.5 oz" should parse as 2.5 oz (whole-number group requires a
        # following space, so it doesn't eat "2" from "2.5").
        amount, unit = normalize_measurement("2.5 oz")
        assert amount == 2.5
        assert unit == "oz"

    def test_no_unit(self):
        amount, unit = normalize_measurement("3")
        assert amount == 3.0
        assert unit is None

    def test_teaspoon(self):
        amount, unit = normalize_measurement("1 teaspoon")
        assert amount == 1.0
        assert unit == "tsp"

    def test_tablespoon(self):
        amount, unit = normalize_measurement("2 tablespoons")
        assert amount == 2.0
        assert unit == "tbsp"

    def test_splash(self):
        amount, unit = normalize_measurement("1 splash")
        assert amount == 1.0
        assert unit == "splash"

    def test_fill(self):
        amount, unit = normalize_measurement("Fill")
        assert amount is None
        assert unit == "top"


class TestInferCocktailColor:
    """Tests for infer_cocktail_color()."""

    def test_bourbon_ingredient(self):
        ingredients = [{"name": "Bourbon"}, {"name": "Simple Syrup"}]
        color = infer_cocktail_color(ingredients)
        assert color == "#c77d2a"

    def test_blue_curacao(self):
        ingredients = [{"name": "Vodka"}, {"name": "Blue Curacao"}]
        # Vodka matches first
        color = infer_cocktail_color(ingredients)
        assert color == "#e8e4df"

    def test_blue_curacao_first(self):
        ingredients = [{"name": "Blue Curacao"}, {"name": "Vodka"}]
        color = infer_cocktail_color(ingredients)
        assert color == "#1e90ff"

    def test_category_fallback(self):
        ingredients = [{"name": "Unknown Spirit"}]
        color = infer_cocktail_color(ingredients, category="tiki")
        assert color == "#ff8c00"

    def test_no_match_returns_none(self):
        ingredients = [{"name": "Unknown Thing"}]
        color = infer_cocktail_color(ingredients, category="nonexistent")
        assert color is None

    def test_empty_ingredients_with_category(self):
        color = infer_cocktail_color([], category="classic")
        assert color == "#c77d2a"

    def test_case_insensitive_match(self):
        ingredients = [{"name": "BOURBON"}]
        color = infer_cocktail_color(ingredients)
        assert color == "#c77d2a"

    def test_missing_name_key(self):
        ingredients = [{}]
        color = infer_cocktail_color(ingredients, category="classic")
        assert color == "#c77d2a"
