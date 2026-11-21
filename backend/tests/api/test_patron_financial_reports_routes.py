from dataclasses import dataclass
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast
from uuid import uuid4

import pytest
from app.interfaces.http.routes.consultations import ConsultationSecurityRuntime
from app.interfaces.http.routes.patron_financial_reports import (
    build_patron_financial_report_router,
)
from app.platform.events.dispatcher import (
    CommandExecutionError,
    CommandInProgressError,
    IdempotencyKeyReusedError,
)
from app.platform.security.authenticated_context import (
    UnauthenticatedError,
)
from app.platform.security.authorization import AuthorizationPolicyPort
from app.platform.security.context import ActorContext, ActorKind, MembershipState
from fastapi import FastAPI
from fastapi.testclient import TestClient

NOW = datetime(2026, 8, 19, 12, 0, tzinfo=UTC)


@dataclass
class _Resolver:
    error: Exception | None = None

    def resolve(self, *, access_token: str) -> ActorContext:
        assert access_token == "test-token"
        if self.error is not None:
            raise self.error
        return _actor()


def _actor() -> ActorContext:
    return ActorContext(
        actor_id=uuid4(),
        identity_id=uuid4(),
        tenant_id=uuid4(),
        membership_id=uuid4(),
        actor_kind=ActorKind.PATRON_ADMIN,
        membership_state=MembershipState.ACTIVE,
        capabilities=frozenset(),
        assigned_case_ids=frozenset(),
        session_id=uuid4(),
        authenticated_at=NOW,
        mfa_verified_at=NOW,
        correlation_id=uuid4(),
    )


def _runtime(*, resolver_error=None):
    return ConsultationSecurityRuntime(
        context_resolver=cast(Any, _Resolver(error=resolver_error)),
        policy=cast(AuthorizationPolicyPort, SimpleNamespace()),
    )


def _client(
    *,
    service=None,
    line_service=None,
    draft_service=None,
    publication_service=None,
    resolver_error=None,
    price_draft_service=None,
):
    app = FastAPI()
    app.include_router(
        build_patron_financial_report_router(
            service=service or cast(Any, _ReportService()),
            line_service=line_service or _FinancialCommandService(),
            draft_creation_service=draft_service or cast(Any, _FinancialCommandService()),
            publication_service=publication_service or cast(Any, _FinancialCommandService()),
            security_runtime=_runtime(resolver_error=resolver_error),
            price_draft_service=price_draft_service,
        )
    )
    return TestClient(app, raise_server_exceptions=False)


def _result(*, code, replayed=False):
    return SimpleNamespace(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        result_code=code,
        aggregate_refs=[
            {
                "aggregate_type": "FinancialReportSnapshot",
                "aggregate_id": str(uuid4()),
                "aggregate_revision": 2,
            }
        ],
        event_ids=[str(uuid4())],
        replayed=replayed,
    )


def _draft_payload():
    return {
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "correlation_id": str(uuid4()),
        "currency_code": "EUR",
        "ruleset_version": 1,
    }


def _line_payload():
    return {
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "correlation_id": str(uuid4()),
        "expected_revision": 1,
        "category": "SALES",
        "label": "Chiffre d’affaires prévisionnel",
        "quantity_decimal": "10.5",
        "unit": "DAY",
        "amount_minor": 125000,
    }


def _publish_payload():
    return {
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "correlation_id": str(uuid4()),
        "expected_revision": 2,
    }


@dataclass
class _Line:
    line_id: object
    category: str
    label: str
    quantity_decimal: str
    unit: str
    amount_minor: int
    currency_code: str


class _ReportService:
    def __init__(self, *, error=None):
        self.error = error

    def _projection(self, case_id, report_id):
        line = _Line(uuid4(), "SALES", "Ventes", "10", "DAY", 125000, "EUR")
        return SimpleNamespace(
            report_id=report_id,
            case_id=case_id,
            aggregate_revision=2,
            currency_code="EUR",
            calculated_at=NOW,
            ruleset_version=1,
            summary={
                "sales_total_minor": 125000,
                "direct_cost_total_minor": 50000,
                "overhead_total_minor": 10000,
                "subcontracting_total_minor": 0,
                "contingency_total_minor": 5000,
                "gross_margin_minor": 60000,
                "gross_margin_rate_bps": 4800,
                "forecast_cashflow_minor": 60000,
            },
            lines=[line],
        )

    def get_draft(self, **kwargs):
        if self.error is not None:
            raise self.error
        return self._projection(kwargs["case_id"], kwargs["report_id"])

    def get(self, **kwargs):
        if self.error is not None:
            raise self.error
        return self._projection(kwargs["case_id"], kwargs["report_id"])


class _FinancialCommandService:
    def __init__(self, *, error=None):
        self.error = error
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return _result(code="FINANCIAL_REPORT_DRAFT_CREATED", replayed=self.calls > 1)

    def add_line(self, **kwargs):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return _result(code="FINANCIAL_REPORT_LINE_ADDED", replayed=self.calls > 1)

    def publish(self, **kwargs):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return _result(code="FINANCIAL_REPORT_PUBLISHED", replayed=self.calls > 1)


def _headers():
    return {"Authorization": "Bearer test-token"}


@pytest.mark.parametrize("authorization", [None, "Basic test-token", "Bearer"])
def test_financial_report_routes_reject_missing_or_malformed_bearer(authorization):
    client = _client()
    headers = {} if authorization is None else {"Authorization": authorization}

    response = client.get(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/{uuid4()}/draft",
        headers=headers,
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "UNAUTHENTICATED"}


def test_financial_report_routes_map_invalid_context_to_401():
    response = _client(resolver_error=UnauthenticatedError()).post(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/drafts",
        json=_draft_payload(),
        headers=_headers(),
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "UNAUTHENTICATED"}


def test_financial_command_routes_return_201_then_200_replay():
    draft_service = _FinancialCommandService()
    line_service = _FinancialCommandService()
    publication_service = cast(Any, _FinancialCommandService())
    client = _client(
        draft_service=draft_service,
        line_service=line_service,
        publication_service=publication_service,
    )
    case_id = uuid4()
    report_id = uuid4()
    first = client.post(
        f"/api/v1/patron/cases/{case_id}/financial-reports/drafts",
        json=_draft_payload(),
        headers=_headers(),
    )
    replay = client.post(
        f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}/lines",
        json=_line_payload(),
        headers=_headers(),
    )
    published = client.post(
        f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}/publications",
        json=_publish_payload(),
        headers=_headers(),
    )

    assert first.status_code == 201
    assert replay.status_code == 201
    assert published.status_code == 201
    assert first.json()["result_code"] == "FINANCIAL_REPORT_DRAFT_CREATED"
    assert replay.json()["result_code"] == "FINANCIAL_REPORT_LINE_ADDED"
    assert published.json()["result_code"] == "FINANCIAL_REPORT_PUBLISHED"


def test_financial_command_route_replays_when_same_service_is_reused():
    service = _FinancialCommandService()
    client = _client(draft_service=service)
    path = f"/api/v1/patron/cases/{uuid4()}/financial-reports/drafts"
    first = client.post(path, json=_draft_payload(), headers=_headers())
    replay = client.post(path, json=_draft_payload(), headers=_headers())

    assert first.status_code == 201
    assert replay.status_code == 200
    assert replay.json()["replayed"] is True


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (PermissionError("NOT_FOUND_OR_FORBIDDEN"), 404, "NOT_FOUND_OR_FORBIDDEN"),
        (PermissionError("FINANCIAL_REPORT_PATRON_REQUIRED"), 403, "FORBIDDEN"),
        (IdempotencyKeyReusedError("reused"), 409, "IDEMPOTENCY_CONFLICT"),
        (CommandInProgressError("running"), 409, "IDEMPOTENCY_CONFLICT"),
        (CommandExecutionError("NOT_FOUND_OR_FORBIDDEN"), 404, "NOT_FOUND_OR_FORBIDDEN"),
        (CommandExecutionError("INVALID_LINE"), 422, "COMMAND_REJECTED"),
    ],
)
def test_financial_draft_creation_maps_service_errors(error, status_code, detail):
    response = _client(draft_service=_FinancialCommandService(error=error)).post(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/drafts",
        json=_draft_payload(),
        headers=_headers(),
    )

    assert response.status_code == status_code
    assert response.json() == {"detail": detail}


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (PermissionError("NOT_FOUND_OR_FORBIDDEN"), 404, "NOT_FOUND_OR_FORBIDDEN"),
        (PermissionError("FORBIDDEN"), 403, "FORBIDDEN"),
        (IdempotencyKeyReusedError("reused"), 409, "IDEMPOTENCY_CONFLICT"),
        (CommandInProgressError("running"), 409, "IDEMPOTENCY_CONFLICT"),
        (CommandExecutionError("VERSION_CONFLICT"), 409, "VERSION_CONFLICT"),
        (CommandExecutionError("INVALID_LINE"), 422, "COMMAND_REJECTED"),
    ],
)
def test_financial_line_and_publication_map_service_errors(error, status_code, detail):
    client = _client(
        line_service=_FinancialCommandService(error=error),
        publication_service=_FinancialCommandService(error=error),
    )
    line = client.post(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/{uuid4()}/lines",
        json=_line_payload(),
        headers=_headers(),
    )
    publication = client.post(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/{uuid4()}/publications",
        json=_publish_payload(),
        headers=_headers(),
    )

    assert line.status_code == status_code
    assert line.json() == {"detail": detail}
    assert publication.status_code == status_code
    assert publication.json() == {"detail": detail}


def test_get_draft_and_published_report_are_no_store_and_financially_complete():
    client = _client()
    case_id = uuid4()
    report_id = uuid4()
    draft = client.get(
        f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}/draft",
        headers=_headers(),
    )
    published = client.get(
        f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}",
        headers=_headers(),
    )

    assert draft.status_code == 200
    assert published.status_code == 200
    assert draft.headers["cache-control"] == "no-store"
    assert published.headers["cache-control"] == "no-store"
    assert draft.json()["status"] == "DRAFT"
    assert published.json()["status"] == "PUBLISHED"
    assert published.json()["aggregate_revision"] == 2
    assert draft.json()["summary"]["gross_margin_minor"] == 60000
    assert draft.json()["margin_calculation"]["state"] == "UNKNOWN"
    assert draft.json()["margin_calculation"]["gross_margin_minor"] is None
    assert published.json()["lines"][0]["amount_minor"] == 125000


@pytest.mark.parametrize("method", ["get_draft", "get"])
def test_financial_read_maps_permission_errors(method):
    client = _client(service=_ReportService(error=PermissionError("NOT_FOUND_OR_FORBIDDEN")))
    path = "/draft" if method == "get_draft" else ""
    response = client.get(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/{uuid4()}{path}",
        headers=_headers(),
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "NOT_FOUND_OR_FORBIDDEN"}


def test_financial_payload_rejects_tenant_and_collaborator_fields():
    response = _client().post(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/drafts",
        json={**_draft_payload(), "tenant_id": str(uuid4()), "assignment_id": str(uuid4())},
        headers=_headers(),
    )

    assert response.status_code == 422


def test_report_list_is_closed_partial_and_never_cacheable():
    @dataclass
    class Option:
        report_id: object
        status: str
        aggregate_revision: int
        currency_code: str
        created_at: datetime

    case_id, report_id = uuid4(), uuid4()
    service = SimpleNamespace(
        list_reports=lambda **kwargs: (Option(report_id, "DRAFT", 2, "EUR", NOW),)
    )
    response = _client(service=service).get(
        f"/api/v1/patron/cases/{case_id}/financial-reports",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    body = response.json()
    assert body["case_id"] == str(case_id)
    assert body["coverage"] == "PARTIAL"
    assert set(body["items"][0]) == {
        "report_id",
        "status",
        "aggregate_revision",
        "currency_code",
        "created_at",
    }
    assert body["items"][0]["report_id"] == str(report_id)


@pytest.mark.parametrize(
    "message,status_code", [("FORBIDDEN", 403), ("NOT_FOUND_OR_FORBIDDEN", 404)]
)
def test_report_list_denials_do_not_return_options(message, status_code):
    def denied(**kwargs):
        raise PermissionError(message)

    response = _client(service=SimpleNamespace(list_reports=denied)).get(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == status_code
    assert response.json() == {"detail": message}


def test_report_list_requires_an_authenticated_context():
    response = _client().get(f"/api/v1/patron/cases/{uuid4()}/financial-reports")
    assert response.status_code == 401


def _buyer_preview_setup():
    case_id, report_id = uuid4(), uuid4()
    report = _ReportService()._projection(case_id, report_id)
    report.status = "PUBLISHED"
    report.lines[0].label = "PRIVATE_SOURCE_LABEL"
    report.lines.append(_Line(uuid4(), "DIRECT_COST", "PRIVATE_COST", "1", "DAY", 999, "EUR"))
    service = SimpleNamespace(get=lambda **kwargs: report)
    commands = _FinancialCommandService()
    client = _client(service=service, line_service=commands, publication_service=commands)
    path = f"/api/v1/patron/cases/{case_id}/financial-reports/{report_id}/buyer-price-preview"
    payload = {
        "expected_revision": 2,
        "items": [
            {
                "source_line_id": str(report.lines[0].line_id),
                "lot_reference": "1",
                "buyer_label": "Prestation synthétique",
                "amount_is_ht": False,
                "unit_price_ht_minor": None,
            }
        ],
    }
    return client, path, payload, report, commands


def test_buyer_price_preview_is_explicit_private_and_deterministic():
    client, path, payload, report, commands = _buyer_preview_setup()
    first = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert first.status_code == 200
    assert first.headers["cache-control"] == "no-store"
    body = first.json()
    import hashlib
    import json

    canonical = {key: value for key, value in body.items() if key != "content_sha256"}
    assert (
        body["content_sha256"]
        == hashlib.sha256(
            json.dumps(canonical, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode(
                "utf-8"
            )
        ).hexdigest()
    )
    assert body["state"] == "PRIVATE_PREVIEW"
    assert body["coverage"] == "UNKNOWN" and body["gate_effect"] == "NONE"
    assert len(body["lines"]) == 1
    row = body["lines"][0]
    assert row["amount_basis"] == "UNKNOWN" and row["unit_price_ht_minor"] is None
    assert set(row["missing"]) == {"AMOUNT_HT_UNKNOWN", "UNIT_PRICE_UNKNOWN"}
    assert "PRIVATE_SOURCE_LABEL" not in first.text and "PRIVATE_COST" not in first.text
    assert "summary" not in body and "gross_margin_minor" not in first.text
    second = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert second.json() == body
    assert commands.calls == 0
    assert report.lines[0].category == "SALES"


@pytest.mark.parametrize(
    "change,expected",
    [
        ("cost", 422),
        ("foreign", 422),
        ("duplicate", 422),
        ("revision", 409),
        ("empty", 422),
        ("extra", 422),
    ],
)
def test_buyer_price_preview_refuses_non_sales_or_discordant_input(change, expected):
    client, path, payload, report, commands = _buyer_preview_setup()
    if change == "cost":
        payload["items"][0]["source_line_id"] = str(report.lines[1].line_id)
    elif change == "foreign":
        payload["items"][0]["source_line_id"] = str(uuid4())
    elif change == "duplicate":
        payload["items"].append(dict(payload["items"][0]))
    elif change == "revision":
        payload["expected_revision"] = 1
    elif change == "empty":
        payload["items"] = []
    else:
        payload["items"][0]["amount_minor"] = 1
    response = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert response.status_code == expected
    assert "PRIVATE" not in response.text and commands.calls == 0


def test_buyer_price_preview_never_infers_unit_price_or_ht_and_reports_mismatch():
    client, path, payload, _, _ = _buyer_preview_setup()
    payload["items"][0].update(amount_is_ht=True, unit_price_ht_minor=100)
    response = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["lines"][0]["missing"] == ["TOTAL_RECONCILIATION_REQUIRED"]
    assert body["coverage"] == "UNKNOWN" and body["state"] == "PRIVATE_PREVIEW"


@pytest.mark.parametrize("role", [ActorKind.COLLABORATEUR, ActorKind.PATRON_DELEGATE])
def test_buyer_price_preview_uses_real_financial_role_guard(monkeypatch, role):
    import sys
    from dataclasses import replace
    from unittest.mock import Mock

    from app.modules.membership.application.financial_report import PatronFinancialReportService

    actor = replace(_actor(), actor_kind=role)
    monkeypatch.setattr(sys.modules[__name__], "_actor", lambda: actor)
    reader = Mock()
    policy = Mock()
    client = _client(service=PatronFinancialReportService(reader=reader, policy=policy))
    response = client.post(
        f"/api/v1/patron/cases/{uuid4()}/financial-reports/{uuid4()}/buyer-price-preview",
        headers={"Authorization": "Bearer test-token"},
        json={
            "expected_revision": 2,
            "items": [
                {"source_line_id": str(uuid4()), "lot_reference": "1", "buyer_label": "Synthétique"}
            ],
        },
    )
    assert response.status_code == 403
    reader.get.assert_not_called()
    policy.authorize.assert_not_called()


@pytest.mark.parametrize(
    "error,status",
    [(PermissionError("NOT_FOUND_OR_FORBIDDEN"), 404), (PermissionError("FORBIDDEN"), 403)],
)
def test_buyer_price_preview_keeps_financial_scope_and_policy_refusals_closed(error, status):
    client, path, payload, _, _ = _buyer_preview_setup()
    client = _client(service=_ReportService(error=error))
    response = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert response.status_code == status
    assert "lines" not in response.json()


def test_buyer_price_preview_requires_authentication():
    client, path, payload, _, _ = _buyer_preview_setup()
    assert client.post(path, json=payload).status_code == 401


@pytest.mark.parametrize(
    "quantity,unit,amount,expected",
    [
        ("not-read", "", 125000, 200),
        ("0", "DAY", 125000, 200),
        ("10", "DAY", -1, 422),
        ("10", "DAY", 9007199254740992, 422),
    ],
)
def test_buyer_price_preview_bounds_money_and_preserves_unknown_inputs(
    quantity, unit, amount, expected
):
    client, path, payload, report, _ = _buyer_preview_setup()
    report.lines[0].quantity_decimal = quantity
    report.lines[0].unit = unit
    report.lines[0].amount_minor = amount
    response = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert response.status_code == expected
    if expected == 200:
        assert "QUANTITY_UNKNOWN" in response.json()["lines"][0]["missing"]
        assert response.json()["coverage"] == "UNKNOWN"


def test_buyer_price_preview_does_not_invent_a_rounding_agreement():
    client, path, payload, report, _ = _buyer_preview_setup()
    report.lines[0].quantity_decimal = "0.5"
    report.lines[0].amount_minor = 56
    payload["items"][0].update(amount_is_ht=True, unit_price_ht_minor=111)
    response = client.post(path, headers={"Authorization": "Bearer test-token"}, json=payload)
    assert response.status_code == 200
    assert response.json()["lines"][0]["missing"] == ["TOTAL_RECONCILIATION_REQUIRED"]


def test_commercial_review_download_binds_saved_version_and_bytes():
    import hashlib

    content = b'{"currency_code":"EUR","lines":[],"schema_version":1}'
    expected = hashlib.sha256(content).hexdigest()
    case_id, document_id = uuid4(), uuid4()

    def review(**kwargs):
        assert kwargs["case_id"] == case_id
        assert kwargs["document_id"] == document_id
        assert kwargs["version"] == 2
        return content

    response = _client(price_draft_service=SimpleNamespace(read_commercial_review=review)).get(
        f"/api/v1/patron/cases/{case_id}/buyer-price-drafts/{document_id}/versions/2/commercial-review",
        headers={"Authorization": "Bearer test-token"},
    )
    assert response.status_code == 200
    assert response.content == content
    assert response.headers["x-content-sha256"] == expected
    assert response.headers["cache-control"] == "no-store"
