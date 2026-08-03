MARKET_CONTEXTS = {
    "CA": ("CAD", "litre"),
    "US": ("USD", "gallon"),
}


def market_context(country_code: str | None) -> tuple[str, str] | None:
    return MARKET_CONTEXTS.get(country_code or "")
