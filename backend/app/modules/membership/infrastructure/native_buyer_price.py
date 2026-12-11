"""Tenant-scoped native price versions and fresh human acts on exact XLSX bytes."""

from __future__ import annotations

import json
import re
from decimal import Decimal
from hashlib import sha256
from typing import Any, Literal, cast
from uuid import UUID

import sqlalchemy as sa
from pydantic import BaseModel, ConfigDict, Field, model_validator
from sqlalchemy.orm import sessionmaker

from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.dce.infrastructure.models.dce_staging import DceStagedObjectRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
from app.modules.membership.application.buyer_price_draft_commands import BuyerPriceItemInput
from app.modules.membership.application.buyer_price_preview import build_buyer_price_preview
from app.modules.membership.application.native_buyer_price import (
    GenerateNativeBuyerPriceCommand,
    NativePriceBinding,
)
from app.modules.membership.infrastructure.buyer_price_drafts import _require_owner
from app.modules.membership.infrastructure.financial_report_reader import (
    SqlAlchemyFinancialReportReader,
)
from app.modules.membership.infrastructure.native_price_xlsx import (
    inspect_native_price,
    render_native_price,
)
from app.modules.membership.public.buyer_price_contracts import BuyerPriceLineResponse
from app.modules.preparation.infrastructure.buyer_xlsx import MIME
from app.modules.preparation.public.contracts import BuyerDocxTemplateReference
from app.modules.pricing.infrastructure.models.financial import FinancialReportSnapshotRecord
from app.modules.pricing.infrastructure.models.native_buyer_price import (
    native_price_artifacts as artifacts,
)
from app.modules.pricing.infrastructure.models.native_buyer_price import (
    native_price_releases as releases,
)
from app.platform.events.dispatcher import CommandExecutionError, HandlerOutcome, PendingDomainEvent


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def digest(value):
    return sha256(value).hexdigest()


def _case(session, tenant, case_id, *, lock=False):
    query = sa.select(CaseRecord).where(CaseRecord.tenant_id == tenant, CaseRecord.id == case_id)
    row = session.scalar(query.with_for_update() if lock else query.with_for_update(read=True))
    if row is None:
        raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
    if (
        row.lifecycle != "ACTIVE"
        or row.dce_freshness != "CURRENT"
        or not row.applicable_dce_version_id
        or not isinstance(row.scope_fingerprint, str)
        or not re.fullmatch(r"[a-f0-9]{64}", row.scope_fingerprint)
    ):
        raise CommandExecutionError("NATIVE_PRICE_CASE_STALE")
    return row


def _template(session, case, reference):
    version = session.scalar(
        sa.select(DceVersionRecord)
        .where(
            DceVersionRecord.tenant_id == case.tenant_id,
            DceVersionRecord.id == case.applicable_dce_version_id,
        )
        .with_for_update(read=True)
    )
    doc = session.scalar(
        sa.select(DceDocumentRecord)
        .where(
            DceDocumentRecord.tenant_id == case.tenant_id,
            DceDocumentRecord.id == reference.document_id,
            DceDocumentRecord.dce_version_id == case.applicable_dce_version_id,
        )
        .with_for_update(read=True)
    )
    if (
        not version
        or version.lifecycle != "ADMITTED"
        or version.integrity != "VERIFIED"
        or str(reference.dce_version_id) != str(version.id)
        or not doc
        or doc.sha256 != reference.sha256
        or doc.media_type != MIME
        or doc.byte_size > 5 * 1024 * 1024
    ):
        raise CommandExecutionError("NATIVE_PRICE_TEMPLATE_STALE")
    staged = session.scalar(
        sa.select(DceStagedObjectRecord)
        .where(
            DceStagedObjectRecord.tenant_id == case.tenant_id,
            DceStagedObjectRecord.id == doc.storage_object_id,
        )
        .with_for_update(read=True)
    )
    if (
        not staged
        or staged.state != "CONSUMED"
        or staged.scan_verdict != "CLEAN"
        or staged.consumed_by_dce_version_id != version.id
        or staged.sha256 != doc.sha256
    ):
        raise CommandExecutionError("NATIVE_PRICE_TEMPLATE_STALE")
    return doc


def _published(session, case, report_id, revision):
    latest = session.scalar(
        sa.select(FinancialReportSnapshotRecord)
        .where(
            FinancialReportSnapshotRecord.tenant_id == case.tenant_id,
            FinancialReportSnapshotRecord.case_id == case.id,
            FinancialReportSnapshotRecord.state == "PUBLISHED",
        )
        .order_by(
            FinancialReportSnapshotRecord.published_at.desc(),
            FinancialReportSnapshotRecord.id.desc(),
        )
        .limit(1)
        .with_for_update(read=True)
    )
    if not latest or latest.id != report_id or latest.aggregate_revision != revision:
        raise CommandExecutionError("NATIVE_PRICE_SOURCE_STALE")
    report = SqlAlchemyFinancialReportReader(sessionmaker(bind=session.get_bind())).get_in_session(
        session, tenant_id=case.tenant_id, case_id=case.id, report_id=report_id, state="PUBLISHED"
    )
    if report is None:
        raise CommandExecutionError("NATIVE_PRICE_SOURCE_STALE")
    if report.currency_code != "EUR":
        raise CommandExecutionError("NATIVE_PRICE_CURRENCY_UNSUPPORTED")
    return report


def _project(report, command, template):
    rows: list[dict[str, Any]] = []
    for start in range(0, len(command.items), 50):
        preview = build_buyer_price_preview(
            report,
            command.expected_report_revision,
            [i.selection() for i in command.items[start : start + 50]],
        )
        rows.extend(cast(list[dict[str, Any]], preview["lines"]))
    source = {
        "schema_version": 1,
        "coverage": "UNKNOWN",
        "gate_effect": "NONE",
        "case_id": str(report.case_id),
        "report_id": str(report.report_id),
        "report_revision": report.aggregate_revision,
        "currency_code": report.currency_code,
        "template": command.template.model_dump(mode="json"),
        "items": [i.model_dump(mode="json") for i in command.items],
        "bindings": [b.model_dump(mode="json") for b in command.bindings],
        "lines": rows,
    }
    text = canonical(source)
    if len(text.encode()) > 262144:
        raise ValueError("NATIVE_PRICE_INPUT_LIMIT")
    by_id = {r["source_line_id"]: r for r in rows}
    values = []
    missing = [f"{r['source_line_id']}:{reason}" for r in rows for reason in r["missing"]]
    for b in command.bindings:
        row = by_id.get(str(b.source_line_id))
        value = None
        if b.value_kind == "SELECTED_TOTAL_HT":
            group = (
                rows if b.source_line_ids is None else [by_id[str(i)] for i in b.source_line_ids]
            )
            if not any(r["missing"] for r in group):
                value = format(Decimal(sum(r["amount_minor"] for r in group)).scaleb(-2), "f")
        elif row is None:
            raise ValueError("NATIVE_PRICE_SOURCE_LINE_UNKNOWN")
        elif b.value_kind == "QUANTITY":
            if "QUANTITY_UNKNOWN" not in row["missing"]:
                value = row["quantity_decimal"]
        elif b.value_kind == "UNIT_PRICE_HT":
            if row["unit_price_ht_minor"] is not None and row["amount_basis"] == "HT":
                value = format(Decimal(row["unit_price_ht_minor"]).scaleb(-2), "f")
        elif row["amount_basis"] == "HT":
            value = format(Decimal(row["amount_minor"]).scaleb(-2), "f")
        values.append({**b.model_dump(mode="json"), "value": value})
    rendered = render_native_price(template, values)
    missing.extend(
        f"{c['locator']}:VALUE_UNKNOWN" for c in rendered["cells"] if c["state"] == "MISSING"
    )
    review = {
        "cells": rendered["cells"],
        "formulas": rendered["formulas"],
        "lines": rows,
        "currency_code": "EUR",
        "coverage": "UNKNOWN",
        "gate_effect": "NONE",
        "unbound_cells": "NOT_ASSESSED",
        "formula_values": "PRESERVED_NOT_RECALCULATED",
    }
    return text, rendered, review, missing


class _StoredPriceLine(BuyerPriceLineResponse):
    model_config = ConfigDict(extra="forbid", strict=True)


class _StoredNativeSource(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    schema_version: int = Field(ge=1, le=1, strict=True)
    coverage: Literal["UNKNOWN"]
    gate_effect: Literal["NONE"]
    case_id: UUID
    report_id: UUID
    report_revision: int = Field(ge=0, strict=True)
    currency_code: Literal["EUR"]
    template: BuyerDocxTemplateReference
    items: list[BuyerPriceItemInput] = Field(min_length=1, max_length=200)
    bindings: list[NativePriceBinding] = Field(min_length=1, max_length=601)
    lines: list[_StoredPriceLine] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def links(self):
        ids = [i.source_line_id for i in self.items]
        if (
            len(set(ids)) != len(ids)
            or ids != [line.source_line_id for line in self.lines]
            or len({b.locator for b in self.bindings}) != len(self.bindings)
            or any(
                b.source_line_id is not None
                and b.source_line_id not in ids
                or any(i not in ids for i in (b.source_line_ids or []))
                for b in self.bindings
            )
        ):
            raise ValueError("NATIVE_PRICE_INTEGRITY_UNKNOWN")
        return self


def decode_source(text):
    try:
        return _StoredNativeSource.model_validate_json(text).model_dump(mode="json")
    except (ValueError, TypeError) as error:
        raise CommandExecutionError("NATIVE_PRICE_INTEGRITY_UNKNOWN") from error


def _artifact(session, tenant, case_id, artifact_id):
    row = (
        session.execute(
            sa.select(artifacts).where(
                artifacts.c.tenant_id == tenant,
                artifacts.c.case_id == case_id,
                artifacts.c.id == artifact_id,
            )
        )
        .mappings()
        .one_or_none()
    )
    if row is None:
        raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
    if (
        digest(row["content"]) != row["content_sha256"]
        or digest(row["template_content"]) != row["template_sha256"]
        or digest(row["source_json"].encode()) != row["source_sha256"]
    ):
        raise CommandExecutionError("NATIVE_PRICE_INTEGRITY_UNKNOWN")
    source = decode_source(row["source_json"])
    if (
        source.get("case_id") != str(case_id)
        or source.get("report_id") != str(row["report_id"])
        or source.get("report_revision") != row["report_revision"]
        or source["template"]["document_id"] != str(row["template_document_id"])
        or source["template"]["dce_version_id"] != str(row["dce_version_id"])
        or source["template"]["sha256"] != row["template_sha256"]
        or not isinstance(row["review_json"], dict)
        or not isinstance(row["missing_json"], list)
    ):
        raise CommandExecutionError("NATIVE_PRICE_INTEGRITY_UNKNOWN")
    try:
        source = decode_source(row["source_json"])
        reference = BuyerDocxTemplateReference(**source["template"])
        report = SqlAlchemyFinancialReportReader(
            sessionmaker(bind=session.get_bind())
        ).get_in_session(
            session,
            tenant_id=tenant,
            case_id=case_id,
            report_id=row["report_id"],
            state="PUBLISHED",
        )
        if report is None or report.currency_code != "EUR":
            raise CommandExecutionError("NATIVE_PRICE_INTEGRITY_UNKNOWN")
        command = GenerateNativeBuyerPriceCommand(
            command_id=row["id"],
            idempotency_key=row["id"],
            case_id=case_id,
            document_id=row["document_id"],
            expected_version=row["version"] - 1,
            expected_case_revision=row["case_revision"],
            report_id=row["report_id"],
            expected_report_revision=row["report_revision"],
            template=reference,
            items=source["items"],
            bindings=source["bindings"],
        )
        text, rendered, review, missing = _project(report, command, row["template_content"])
        if (
            text != row["source_json"]
            or rendered["content"] != row["content"]
            or review != row["review_json"]
            or missing != row["missing_json"]
        ):
            raise CommandExecutionError("NATIVE_PRICE_INTEGRITY_UNKNOWN")
    except (ValueError, KeyError, TypeError) as error:
        raise CommandExecutionError("NATIVE_PRICE_INTEGRITY_UNKNOWN") from error
    return row


def current_native_artifact(session, tenant, case_id, artifact_id):
    from app.modules.preparation.public.contracts import BuyerDocxTemplateReference

    row = _artifact(session, tenant, case_id, artifact_id)
    case = _case(session, tenant, case_id)
    latest = session.scalar(
        sa.select(sa.func.max(artifacts.c.version)).where(
            artifacts.c.tenant_id == tenant, artifacts.c.document_id == row["document_id"]
        )
    )
    if (
        latest != row["version"]
        or case.aggregate_revision != row["case_revision"]
        or case.scope_fingerprint != row["case_scope_fingerprint"]
        or case.applicable_dce_version_id != row["dce_version_id"]
    ):
        raise CommandExecutionError("NATIVE_PRICE_SOURCE_STALE")
    source = decode_source(row["source_json"])
    reference = BuyerDocxTemplateReference(**source["template"])
    _template(session, case, reference)
    _published(session, case, row["report_id"], row["report_revision"])
    return row


def _outcome(command, kind, version, code):
    return HandlerOutcome(
        result_code=code,
        aggregate_refs=(
            {
                "aggregate_type": kind,
                "aggregate_id": str(command.command_id),
                "aggregate_revision": version,
            },
        ),
        events=(
            PendingDomainEvent(
                aggregate_type=kind,
                aggregate_id=command.command_id,
                aggregate_revision=version,
                event_type=code,
                payload={
                    "document_id": str(command.document_id)
                    if hasattr(command, "document_id")
                    else str(command.artifact_id)
                },
                topic="cockpit_projection",
            ),
        ),
    )


class GenerateNativeBuyerPriceHandler:
    def __init__(self, storage):
        self._storage = storage

    def execute(self, *, session, command, context):
        try:
            _require_owner(
                session,
                tenant_id=context.tenant_id,
                membership_id=context.membership_id,
                identity_id=context.identity_id,
                actor_kind=context.actor_kind,
            )
        except PermissionError as error:
            raise CommandExecutionError("FORBIDDEN") from error
        case = _case(session, context.tenant_id, command.case_id, lock=True)
        if case.aggregate_revision != command.expected_case_revision:
            raise CommandExecutionError("VERSION_CONFLICT")
        previous = session.execute(
            sa.select(artifacts.c.case_id, artifacts.c.version)
            .where(
                artifacts.c.tenant_id == context.tenant_id,
                artifacts.c.document_id == command.document_id,
            )
            .order_by(artifacts.c.version.desc())
            .limit(1)
        ).one_or_none()
        if previous and previous.case_id != case.id:
            raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
        if (previous.version if previous else 0) != command.expected_version:
            raise CommandExecutionError("VERSION_CONFLICT")
        doc = _template(session, case, command.template)
        report = _published(session, case, command.report_id, command.expected_report_revision)
        try:
            raw = self._storage.read_verified_bytes(
                storage_key=doc.storage_key, max_bytes=5 * 1024 * 1024
            )
            if digest(raw) != doc.sha256 or len(raw) != doc.byte_size:
                raise ValueError("NATIVE_PRICE_TEMPLATE_INTEGRITY")
            text, rendered, review, missing = _project(report, command, raw)
        except (OSError, ValueError) as error:
            raise CommandExecutionError(
                str(error) if isinstance(error, ValueError) else "NATIVE_PRICE_TEMPLATE_UNAVAILABLE"
            ) from error
        session.execute(
            artifacts.insert().values(
                tenant_id=context.tenant_id,
                id=command.command_id,
                document_id=command.document_id,
                version=command.expected_version + 1,
                case_id=case.id,
                case_revision=case.aggregate_revision,
                case_scope_fingerprint=case.scope_fingerprint,
                dce_version_id=case.applicable_dce_version_id,
                report_id=report.report_id,
                report_revision=report.aggregate_revision,
                template_document_id=doc.id,
                template_sha256=doc.sha256,
                template_content=raw,
                source_json=text,
                source_sha256=digest(text.encode()),
                content=rendered["content"],
                content_sha256=rendered["sha256"],
                review_json=review,
                missing_json=missing,
                patron_membership_id=context.membership_id,
                created_at=context.received_at,
            )
        )
        return _outcome(
            command,
            "NativeBuyerPrice",
            command.expected_version + 1,
            "NATIVE_BUYER_PRICE_GENERATED",
        )


class ReleaseNativeBuyerPriceHandler:
    def execute(self, *, session, command, context):
        try:
            _require_owner(
                session,
                tenant_id=context.tenant_id,
                membership_id=context.membership_id,
                identity_id=context.identity_id,
                actor_kind=context.actor_kind,
            )
        except PermissionError as error:
            raise CommandExecutionError("FORBIDDEN") from error
        case = _case(session, context.tenant_id, command.case_id, lock=True)
        row = current_native_artifact(session, context.tenant_id, case.id, command.artifact_id)
        if (
            command.expected_case_revision != case.aggregate_revision
            or command.expected_private_sha256 != row["source_sha256"]
            or command.expected_commercial_sha256 != row["content_sha256"]
        ):
            raise CommandExecutionError("NATIVE_PRICE_REVIEW_CHANGED")
        if row["missing_json"]:
            raise CommandExecutionError("NATIVE_PRICE_INCOMPLETE")
        session.execute(
            releases.insert().values(
                tenant_id=context.tenant_id,
                id=command.command_id,
                case_id=case.id,
                artifact_id=row["id"],
                source_sha256=row["source_sha256"],
                content_sha256=row["content_sha256"],
                justification=command.justification,
                patron_membership_id=context.membership_id,
                created_at=context.received_at,
            )
        )
        return _outcome(command, "NativeBuyerPriceRelease", 1, "NATIVE_BUYER_PRICE_RELEASED")


class SqlAlchemyNativeBuyerPriceReader:
    def __init__(self, sessions, storage):
        self._sessions = sessions
        self._storage = storage

    def _owner(self, session, actor):
        _require_owner(
            session,
            tenant_id=actor.tenant_id,
            membership_id=actor.membership_id,
            identity_id=actor.identity_id,
            actor_kind=actor.actor_kind.value,
        )

    def templates(self, *, actor, case_id):
        with self._sessions() as s:
            self._owner(s, actor)
            case = _case(s, actor.tenant_id, case_id)
            docs = s.scalars(
                sa.select(DceDocumentRecord)
                .where(
                    DceDocumentRecord.tenant_id == actor.tenant_id,
                    DceDocumentRecord.dce_version_id == case.applicable_dce_version_id,
                    DceDocumentRecord.media_type == MIME,
                )
                .order_by(DceDocumentRecord.id)
                .limit(50)
            ).all()
            return {
                "case_id": str(case_id),
                "case_revision": case.aggregate_revision,
                "templates": [
                    {
                        "document_id": str(d.id),
                        "dce_version_id": str(d.dce_version_id),
                        "sha256": d.sha256,
                        "filename": d.original_filename,
                    }
                    for d in docs
                ],
            }

    def inspect(self, *, actor, case_id, document_id):
        from app.modules.preparation.public.contracts import BuyerDocxTemplateReference

        with self._sessions() as s:
            self._owner(s, actor)
            case = _case(s, actor.tenant_id, case_id)
            doc = s.scalar(
                sa.select(DceDocumentRecord).where(
                    DceDocumentRecord.tenant_id == actor.tenant_id,
                    DceDocumentRecord.id == document_id,
                    DceDocumentRecord.dce_version_id == case.applicable_dce_version_id,
                )
            )
            if not doc:
                raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
            ref = BuyerDocxTemplateReference(
                document_id=doc.id, dce_version_id=doc.dce_version_id, sha256=doc.sha256
            )
            _template(s, case, ref)
            try:
                raw = self._storage.read_verified_bytes(
                    storage_key=doc.storage_key, max_bytes=5 * 1024 * 1024
                )
            except (OSError, ValueError) as error:
                raise CommandExecutionError("NATIVE_PRICE_TEMPLATE_UNAVAILABLE") from error
            if digest(raw) != doc.sha256 or len(raw) != doc.byte_size:
                raise CommandExecutionError("NATIVE_PRICE_TEMPLATE_INTEGRITY")
            return {
                "case_id": str(case_id),
                "case_revision": case.aggregate_revision,
                "template": ref.model_dump(mode="json"),
                "filename": doc.original_filename,
                **inspect_native_price(raw),
            }

    def list_versions(self, *, actor, case_id):
        with self._sessions() as s:
            self._owner(s, actor)
            if not s.scalar(
                sa.select(CaseRecord.id).where(
                    CaseRecord.tenant_id == actor.tenant_id, CaseRecord.id == case_id
                )
            ):
                raise CommandExecutionError("NOT_FOUND_OR_FORBIDDEN")
            rows = (
                s.execute(
                    sa.select(
                        artifacts.c.id,
                        artifacts.c.document_id,
                        artifacts.c.version,
                        artifacts.c.content_sha256,
                        artifacts.c.created_at,
                    )
                    .where(artifacts.c.tenant_id == actor.tenant_id, artifacts.c.case_id == case_id)
                    .order_by(artifacts.c.created_at.desc(), artifacts.c.id.desc())
                    .limit(50)
                )
                .mappings()
                .all()
            )
            return {"case_id": str(case_id), "items": [dict(r) for r in rows]}

    def get(self, *, actor, case_id, artifact_id, download=False):
        with self._sessions() as s:
            self._owner(s, actor)
            row = _artifact(s, actor.tenant_id, case_id, artifact_id)
            if download:
                return row["content"], row["content_sha256"]
            try:
                current_native_artifact(s, actor.tenant_id, case_id, artifact_id)
                state = "CURRENT"
            except CommandExecutionError as error:
                if str(error) not in {
                    "NATIVE_PRICE_CASE_STALE",
                    "NATIVE_PRICE_SOURCE_STALE",
                    "NATIVE_PRICE_TEMPLATE_STALE",
                }:
                    raise
                state = "STALE"
            acts = (
                s.execute(
                    sa.select(
                        releases.c.id,
                        releases.c.source_sha256,
                        releases.c.content_sha256,
                        releases.c.justification,
                        releases.c.created_at,
                    )
                    .where(
                        releases.c.tenant_id == actor.tenant_id,
                        releases.c.case_id == case_id,
                        releases.c.artifact_id == artifact_id,
                    )
                    .order_by(releases.c.created_at.desc())
                    .limit(50)
                )
                .mappings()
                .all()
            )
            filename = s.scalar(
                sa.select(DceDocumentRecord.original_filename).where(
                    DceDocumentRecord.tenant_id == actor.tenant_id,
                    DceDocumentRecord.id == row["template_document_id"],
                )
            )
            return {
                "template_filename": filename,
                "case_id": str(case_id),
                "artifact_id": str(artifact_id),
                "document_id": str(row["document_id"]),
                "version": row["version"],
                "case_revision": row["case_revision"],
                "report_id": str(row["report_id"]),
                "report_revision": row["report_revision"],
                "source_state": state,
                "source_sha256": row["source_sha256"],
                "sha256": row["content_sha256"],
                "byte_size": len(row["content"]),
                "request": decode_source(row["source_json"]),
                "review": row["review_json"],
                "missing": row["missing_json"],
                "release_acts": [dict(a) for a in acts],
            }

    def file(self, *, actor, case_id, artifact_id):
        return self.get(actor=actor, case_id=case_id, artifact_id=artifact_id, download=True)


def read_native_released_price(*, session, tenant_id, case_id, release_id):
    act = (
        session.execute(
            sa.select(releases).where(
                releases.c.tenant_id == tenant_id,
                releases.c.case_id == case_id,
                releases.c.id == release_id,
            )
        )
        .mappings()
        .one_or_none()
    )
    if not act:
        raise CommandExecutionError("BUYER_PRICE_RELEASE_UNKNOWN")
    row = current_native_artifact(session, tenant_id, case_id, act["artifact_id"])
    if (
        row["missing_json"]
        or act["source_sha256"] != row["source_sha256"]
        or act["content_sha256"] != row["content_sha256"]
    ):
        raise CommandExecutionError("BUYER_PRICE_RELEASE_UNKNOWN")
    return {
        "kind": "RELEASED_BUYER_PRICE",
        "release_id": str(act["id"]),
        "report_id": str(row["report_id"]),
        "report_revision": row["report_revision"],
        "document_id": str(row["document_id"]),
        "version": row["version"],
        "sha256": row["content_sha256"],
        "byte_size": len(row["content"]),
        "archive_path": "buyer-price.xlsx",
        "media_type": MIME,
    }, row["content"]
