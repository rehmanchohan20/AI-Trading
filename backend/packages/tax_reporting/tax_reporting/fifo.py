from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Iterable


@dataclass(frozen=True)
class TaxLot:
    symbol: str
    quantity: float
    cost_basis: float
    acquisition_date: datetime

    @property
    def unit_cost(self) -> float:
        if self.quantity <= 0:
            raise ValueError("tax lot quantity must be positive")
        return self.cost_basis / self.quantity


@dataclass(frozen=True)
class RealizedLot:
    symbol: str
    quantity: float
    proceeds: float
    cost_basis: float
    gain_loss: float
    acquisition_date: datetime
    disposal_date: datetime
    method: str = "FIFO"


class TaxLotBook:
    def __init__(self, lots: Iterable[TaxLot] = ()) -> None:
        self._lots: list[TaxLot] = sorted(lots, key=lambda lot: lot.acquisition_date)

    @property
    def lots(self) -> tuple[TaxLot, ...]:
        return tuple(self._lots)

    def acquire(self, lot: TaxLot) -> None:
        if lot.quantity <= 0 or lot.cost_basis <= 0:
            raise ValueError("tax lot quantity and cost basis must be positive")
        self._lots.append(lot)
        self._lots.sort(key=lambda item: item.acquisition_date)

    def dispose_fifo(
        self,
        *,
        symbol: str,
        quantity: float,
        proceeds: float,
        disposal_date: datetime,
    ) -> tuple[RealizedLot, ...]:
        if quantity <= 0 or proceeds < 0:
            raise ValueError("quantity must be positive and proceeds cannot be negative")

        remaining = quantity
        realized: list[RealizedLot] = []
        updated_lots: list[TaxLot] = []
        symbol_lots = [lot for lot in self._lots if lot.symbol == symbol]
        available = sum(lot.quantity for lot in symbol_lots)
        if available + 1e-12 < quantity:
            raise ValueError("insufficient tax lots for disposal")

        for lot in self._lots:
            if lot.symbol != symbol or remaining <= 0:
                updated_lots.append(lot)
                continue

            used = min(lot.quantity, remaining)
            cost_basis = used * lot.unit_cost
            lot_proceeds = proceeds * (used / quantity)
            realized.append(
                RealizedLot(
                    symbol=symbol,
                    quantity=used,
                    proceeds=lot_proceeds,
                    cost_basis=cost_basis,
                    gain_loss=lot_proceeds - cost_basis,
                    acquisition_date=lot.acquisition_date,
                    disposal_date=disposal_date,
                )
            )
            remaining -= used

            leftover = lot.quantity - used
            if leftover > 1e-12:
                updated_lots.append(
                    TaxLot(
                        symbol=lot.symbol,
                        quantity=leftover,
                        cost_basis=leftover * lot.unit_cost,
                        acquisition_date=lot.acquisition_date,
                    )
                )

        self._lots = updated_lots
        return tuple(realized)

    def export_csv_rows(self, realized: Iterable[RealizedLot]) -> list[dict[str, str]]:
        rows: list[dict[str, str]] = []
        for lot in realized:
            rows.append(
                {
                    "symbol": lot.symbol,
                    "quantity": f"{lot.quantity:.12f}",
                    "proceeds": f"{lot.proceeds:.2f}",
                    "cost_basis": f"{lot.cost_basis:.2f}",
                    "gain_loss": f"{lot.gain_loss:.2f}",
                    "acquisition_date": lot.acquisition_date.isoformat(),
                    "disposal_date": lot.disposal_date.isoformat(),
                    "method": lot.method,
                }
            )
        return rows
