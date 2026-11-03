from enum import StrEnum


class Frequency(StrEnum):
    ANNUAL = "annual"
    MONTHLY = "monthly"


class CurrencyScope(StrEnum):
    # An ISO currency (e.g. USD) means the same thing in every market.
    ISO = "iso"
    # A local currency (e.g. FAOSTAT's "LCU") differs per market, so it is only comparable within one.
    LOCAL = "local"


class PriceType(StrEnum):
    PRODUCER = "producer"
    WHOLESALE = "wholesale"
    RETAIL = "retail"


class MarketType(StrEnum):
    PRODUCER = "producer"
    WHOLESALE = "wholesale"
    RETAIL = "retail"


class RecordType(StrEnum):
    OBSERVED = "observed"
    ESTIMATED = "estimated"
    SYNTHETIC = "synthetic"


class ImportStatus(StrEnum):
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    SKIPPED = "skipped"


class ValidationStatus(StrEnum):
    PASSED = "passed"
    PASSED_WITH_WARNINGS = "passed_with_warnings"
    FAILED = "failed"


def values(enum: type[StrEnum]) -> str:
    """SQL list literal of an enum's values, for CHECK constraints."""
    return ", ".join(f"'{member.value}'" for member in enum)
