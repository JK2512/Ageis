
from dataclasses import dataclass
from threading import RLock
from typing import Dict


@dataclass(frozen=True)
class AssetMetadata:
    symbol: str
    asset_type: str
    risk_level: int
    sector: str


class AssetRegistry:
    """Authoritative registry of assets permitted in Aegis."""

    def __init__(self):
        self._assets: Dict[str, AssetMetadata] = {}
        self._lock = RLock()

    @staticmethod
    def _validate_text(value, field_name: str) -> None:
        if (
            not isinstance(value, str)
            or not value
            or value.strip() != value
        ):
            raise ValueError(f"Invalid asset {field_name}")

    @staticmethod
    def _validate_metadata(asset: AssetMetadata) -> None:
        if not isinstance(asset, AssetMetadata):
            raise ValueError("Asset must be an AssetMetadata instance")

        AssetRegistry._validate_text(asset.symbol, "symbol")
        AssetRegistry._validate_text(asset.asset_type, "type")
        AssetRegistry._validate_text(asset.sector, "sector")

        if (
            isinstance(asset.risk_level, bool)
            or not isinstance(asset.risk_level, int)
            or not 1 <= asset.risk_level <= 5
        ):
            raise ValueError("Risk level must be an integer between 1 and 5")

    def register(self, asset: AssetMetadata) -> None:
        self._validate_metadata(asset)

        with self._lock:
            if asset.symbol in self._assets:
                raise ValueError("Asset already registered")

            self._assets[asset.symbol] = asset

    def resolve(self, symbol: str) -> AssetMetadata:
        self._validate_text(symbol, "symbol")

        with self._lock:
            if symbol not in self._assets:
                raise ValueError("UNKNOWN_ASSET")

            return self._assets[symbol]

    def all_assets(self):
        with self._lock:
            return tuple(self._assets.values())


def create_default_registry() -> AssetRegistry:
    registry = AssetRegistry()

    assets = (
        AssetMetadata("SIM_BOND", "BOND", 1, "FIXED_INCOME"),
        AssetMetadata("SIM_SHORT_TREASURY", "ETF", 1, "SHORT_TERM_GOVERNMENT"),
        AssetMetadata("SIM_TREASURY", "ETF", 2, "INTERMEDIATE_GOVERNMENT"),
        AssetMetadata("SIM_TIPS", "ETF", 2, "INFLATION_PROTECTED_BONDS"),
        AssetMetadata("SIM_CORP_BOND", "ETF", 2, "INVESTMENT_GRADE_CREDIT"),
        AssetMetadata("SIM_LONG_TREASURY", "ETF", 3, "LONG_TERM_GOVERNMENT"),
        AssetMetadata("SIM_EQUITY", "ETF", 3, "BROAD_EQUITY"),
        AssetMetadata("SIM_INTL", "ETF", 3, "INTERNATIONAL_EQUITY"),
        AssetMetadata("SIM_EMERGING", "ETF", 4, "EMERGING_MARKETS"),
        AssetMetadata("SIM_GROWTH", "ETF", 4, "GROWTH_EQUITY"),
    )

    for asset in assets:
        registry.register(asset)

    return registry
