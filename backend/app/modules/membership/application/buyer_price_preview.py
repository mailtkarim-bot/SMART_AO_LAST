"""Explicit private preview; no publication, storage or submission authority."""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from decimal import Decimal
from uuid import UUID

from app.modules.membership.application.financial_report import FinancialReportProjection

_MAX_SAFE_MINOR = 9_007_199_254_740_991
_QUANTITY = re.compile(r"(?:0|[1-9][0-9]{0,11})(?:\.[0-9]{1,6})?\Z")


@dataclass(frozen=True, slots=True)
class BuyerPriceSelection:
    source_line_id: UUID
    lot_reference: str
    buyer_label: str
    amount_is_ht: bool = False
    unit_price_ht_minor: int | None = None


def build_buyer_price_preview(
    report: FinancialReportProjection,
    expected_revision: int,
    selections: list[BuyerPriceSelection],
) -> dict[str, object]:
    if report.status != "PUBLISHED":
        raise ValueError("PUBLISHED_REPORT_REQUIRED")
    if report.aggregate_revision != expected_revision:
        raise ValueError("VERSION_CONFLICT")
    ids = [item.source_line_id for item in selections]
    if not 1 <= len(ids) <= 200 or len(set(ids)) != len(ids):
        raise ValueError("INVALID_SELECTION")
    sources = {line.line_id: line for line in report.lines}
    rows = []
    for item in selections:
        source = sources.get(item.source_line_id)
        if (
            source is None
            or source.category != "SALES"
            or source.currency_code != report.currency_code
            or not 0 <= source.amount_minor <= _MAX_SAFE_MINOR
            or not item.lot_reference.strip()
            or not item.buyer_label.strip()
            or len(item.lot_reference) > 40
            or len(item.buyer_label) > 160
            or item.unit_price_ht_minor is not None
            and not 0 <= item.unit_price_ht_minor <= _MAX_SAFE_MINOR
        ):
            raise ValueError("INVALID_SELECTION")
        missing = []
        if not item.amount_is_ht:
            missing.append("AMOUNT_HT_UNKNOWN")
        if item.unit_price_ht_minor is None:
            missing.append("UNIT_PRICE_UNKNOWN")
        quantity = (
            Decimal(source.quantity_decimal)
            if _QUANTITY.fullmatch(source.quantity_decimal)
            else None
        )
        if quantity is None or quantity <= 0:
            missing.append("QUANTITY_UNKNOWN")
        if not source.unit.strip():
            missing.append("UNIT_UNKNOWN")
        if item.amount_is_ht and item.unit_price_ht_minor is not None and quantity is not None:
            total = quantity * item.unit_price_ht_minor
            if total != source.amount_minor:
                missing.append("TOTAL_RECONCILIATION_REQUIRED")
        # Only explicitly authored buyer text enters this projection, never the internal label.
        rows.append(
            {
                "source_line_id": str(source.line_id),
                "lot_reference": item.lot_reference.strip(),
                "buyer_label": item.buyer_label.strip(),
                "quantity_decimal": source.quantity_decimal,
                "unit": source.unit,
                "amount_minor": source.amount_minor,
                "amount_basis": "HT" if item.amount_is_ht else "UNKNOWN",
                "unit_price_ht_minor": item.unit_price_ht_minor,
                "missing": missing,
            }
        )
    body: dict[str, object] = {
        "schema_version": 1,
        "case_id": str(report.case_id),
        "report_id": str(report.report_id),
        "report_revision": report.aggregate_revision,
        "currency_code": report.currency_code,
        "state": "PRIVATE_PREVIEW",
        "coverage": "UNKNOWN",
        "gate_effect": "NONE",
        "lines": rows,
    }
    digest = hashlib.sha256(
        json.dumps(body, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    return {**body, "content_sha256": digest}


def build_buyer_price_release_content(
    report: FinancialReportProjection,
    expected_revision: int,
    selections: list[BuyerPriceSelection],
) -> bytes:
    """Build the exact commercial bytes for review before any release act."""
    preview = build_buyer_price_preview(report, expected_revision, selections)
    return project_commercial_price(preview)


def project_commercial_price(preview: dict[str, object]) -> bytes:
    """Project an already verified private preview into buyer-facing bytes."""
    rows = preview["lines"]
    if not isinstance(rows, list) or not rows or any(row["missing"] for row in rows):
        raise ValueError("BUYER_PRICE_INCOMPLETE")
    content = {
        "schema_version": 1,
        "currency_code": preview["currency_code"],
        "lines": [
            {
                "lot_reference": row["lot_reference"],
                "buyer_label": row["buyer_label"],
                "quantity_decimal": row["quantity_decimal"],
                "unit": row["unit"],
                "total_ht_minor": row["amount_minor"],
                "unit_price_ht_minor": row["unit_price_ht_minor"],
            }
            for row in rows
        ],
    }
    return json.dumps(content, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
        "utf-8"
    )
