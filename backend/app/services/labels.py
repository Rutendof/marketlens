def neutral_market_label(index: int) -> str:
    """0 -> "Market A", 25 -> "Market Z", 26 -> "Market AA" (spreadsheet-column style)."""
    if index < 0:
        raise ValueError("index must be non-negative")
    letters = ""
    n = index + 1
    while n:
        n, remainder = divmod(n - 1, 26)
        letters = chr(ord("A") + remainder) + letters
    return f"Market {letters}"
