from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock
from uuid import uuid4

from app.modules.membership.application.financial_report import (
    FinancialReportLineProjection,
    FinancialReportProjection,
    PatronFinancialReportService,
)
from app.platform.security.capabilities import Capability
from app.platform.security.context import ActorContext, ActorKind

NOW = datetime(2026, 8, 27, 12, 0, tzinfo=UTC)


def test_financial_report_service_reads_through_application_port() -> None:
    tenant_id = uuid4()
    case_id = uuid4()
    report_id = uuid4()
    reader = Mock()
    reader.get.return_value = FinancialReportProjection(
        report_id=report_id,
        case_id=case_id,
        currency_code="EUR",
        calculated_at=NOW,
        ruleset_version=1,
        summary={"gross_margin_minor": 125_000},
        lines=(
            FinancialReportLineProjection(
                line_id=uuid4(),
                category="SALES",
                label="Prévisionnel",
                quantity_decimal="1",
                unit="forfait",
                amount_minor=125_000,
                currency_code="EUR",
            ),
        ),
        status="DRAFT",
        aggregate_revision=1,
    )
    policy = Mock()
    policy.authorize.return_value = SimpleNamespace(allowed=True)
    actor = SimpleNamespace(
        actor_kind=ActorKind.PATRON_ADMIN,
        membership_id=uuid4(),
        tenant_id=tenant_id,
    )

    projection = PatronFinancialReportService(reader=reader, policy=policy).get_draft(
        actor=cast(ActorContext, actor),
        case_id=case_id,
        report_id=report_id,
        now=NOW,
    )

    assert projection.report_id == report_id
    reader.get.assert_called_once_with(
        tenant_id=tenant_id,
        case_id=case_id,
        report_id=report_id,
        state="DRAFT",
    )
    authorization_request = policy.authorize.call_args.kwargs["request"]
    assert authorization_request.action is Capability.FINANCIAL_REPORT_READ
    assert authorization_request.resource.resource_id == report_id


def test_report_list_checks_financial_authority_before_resolving_any_reference() -> None:
    import pytest

    reader, policy = Mock(), Mock()
    policy.authorize.return_value = SimpleNamespace(allowed=False)
    service = PatronFinancialReportService(reader=reader, policy=policy)
    actor = SimpleNamespace(actor_kind=ActorKind.COLLABORATEUR, membership_id=uuid4())
    with pytest.raises(PermissionError, match="FORBIDDEN"):
        service.list_reports(actor=cast(ActorContext, actor), case_id=uuid4(), now=NOW)
    policy.authorize.assert_not_called()
    reader.list_options.assert_not_called()
    actor.actor_kind = ActorKind.PATRON_ADMIN
    actor.tenant_id = uuid4()
    with pytest.raises(PermissionError, match="FORBIDDEN"):
        service.list_reports(actor=cast(ActorContext, actor), case_id=uuid4(), now=NOW)
    reader.list_options.assert_not_called()
    request = policy.authorize.call_args.kwargs["request"]
    assert request.action is Capability.FINANCIAL_REPORT_READ
    assert request.resource.classification.value == "FINANCIAL_PRIVATE"
