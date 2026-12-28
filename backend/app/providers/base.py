"""Provider-agnostic data abstraction layer interfaces and provenance metadata."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol


@dataclass(frozen=True)
class ProvenanceMeta:
    source: str
    data_status: str  # LIVE | DELAYED | DEMO_BASELINE
    quality_status: str  # VERIFIED | VERIFIED_BASELINE | STALE
    timestamp: datetime

    @classmethod
    def baseline(cls, source: str = "Gravity India Reference Baseline") -> "ProvenanceMeta":
        return cls(
            source=source,
            data_status="DEMO_BASELINE",
            quality_status="VERIFIED_BASELINE",
            timestamp=datetime.now(timezone.utc),
        )


class MarketDataProvider(Protocol):
    def get_provenance(self) -> ProvenanceMeta: ...
    def get_sectors(self) -> list[dict]: ...
    def get_stocks(self) -> list[dict]: ...
    def generate_ohlcv_bars(self, symbol: str, base_price: float, days: int = 260, drift: float = 0.0007, vol: float = 0.017, seed_offset: int = 0) -> list[dict]: ...


class MacroProvider(Protocol):
    def get_macro_indicators(self) -> list[dict]: ...
    def get_geopolitical_events(self) -> list[dict]: ...


class NewsProvider(Protocol):
    def get_news_items(self) -> list[dict]: ...
