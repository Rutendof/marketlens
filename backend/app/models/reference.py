import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.db import Base
from app.models.enums import MarketType, values


class Dataset(Base):
    """A logical source dataset (e.g. FAOSTAT Producer Prices). Each file imported into it is an import log."""

    __tablename__ = "datasets"
    __table_args__ = (UniqueConstraint("source_name", "dataset_name"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    dataset_name: Mapped[str] = mapped_column(String(200))
    source_name: Mapped[str] = mapped_column(String(200))
    source_url: Mapped[str] = mapped_column(Text)
    licence: Mapped[str] = mapped_column(String(100))
    attribution: Mapped[str] = mapped_column(Text)
    description: Mapped[str | None] = mapped_column(Text)
    # Metadata of the most recently imported file; full history is in data_import_logs.
    file_name: Mapped[str | None] = mapped_column(String(300))
    source_last_modified: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    downloaded_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    imported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Commodity(Base):
    __tablename__ = "commodities"
    __table_args__ = (UniqueConstraint("source_code_system", "source_code"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(300), index=True)
    category: Mapped[str] = mapped_column(String(100), index=True)
    description: Mapped[str | None] = mapped_column(Text)
    source_code: Mapped[str] = mapped_column(String(50))
    source_code_system: Mapped[str] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Market(Base):
    """A place prices are reported for. For FAOSTAT this is a whole country (a national average price).

    `source_name` is the name shown in the interface. `display_label` ("Market A", ...) is a stable short
    code from when the interface hid country names; it is still assigned on import but no longer shown."""

    __tablename__ = "markets"
    __table_args__ = (CheckConstraint(f"market_type IN ({values(MarketType)})", name="market_type_valid"),)

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    display_label: Mapped[str] = mapped_column(String(50), unique=True)
    source_name: Mapped[str] = mapped_column(String(200))
    source_market_id: Mapped[str] = mapped_column(String(100), unique=True)
    source_country_code: Mapped[str | None] = mapped_column(String(10))
    market_type: Mapped[str] = mapped_column(String(20))
    region_label: Mapped[str | None] = mapped_column(String(50))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Country(Base):
    """ISO 3166 countries, seeded by migration from app/reference/countries.csv. Static reference data: it links
    FAOSTAT markets (M49 codes) and WFP markets (ISO3 codes) to one country for reporting."""

    __tablename__ = "countries"

    iso3: Mapped[str] = mapped_column(String(3), primary_key=True)
    m49: Mapped[str] = mapped_column(String(3), unique=True)
    name: Mapped[str] = mapped_column(String(100))
