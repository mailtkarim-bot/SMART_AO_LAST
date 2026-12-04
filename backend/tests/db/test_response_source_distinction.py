"""Owner-approved source distinction: current buyer clauses are not company evidence."""

# ruff: noqa: F401,F811
from uuid import uuid4

import pytest
import sqlalchemy as sa
from app.modules.membership.infrastructure.records import CaseAssignmentRecord
from app.modules.preparation.infrastructure.models import PreparationPackageRecord
from app.platform.security.capabilities import Capability
from tests.db.test_response_contributions_workflow import response_case


@pytest.mark.parametrize(
    "response_case",
    [
        "Lot 6 : le DC1 est obligatoire.",
        "Le critère prix (40%) et la valeur technique (60%) sont annoncés.",
        "Le dépôt électronique est obligatoire sur https://achat.example.test/ecole.",
    ],
    indirect=True,
)
def test_buyer_clause_draft_keeps_company_unknown_and_enters_exact_review(
    response_case, session_factory
):
    w = response_case
    with session_factory.begin() as session:
        assignment = session.get(CaseAssignmentRecord, w.source.assignment_id)
        assignment.scope_actions_json = sorted(
            {
                *assignment.scope_actions_json,
                Capability.PREPARATION_REVIEW_REQUEST.value,
                Capability.PREPARATION_READINESS_WRITE.value,
            }
        )
    plan = w.client.post(
        f"/api/v1/preparation/{w.package_id}/response-plans",
        headers=w.headers,
        json={
            "command_id": str(uuid4()),
            "idempotency_key": str(uuid4()),
            "plan_id": str(w.plan_id),
            "expected_package_revision": 0,
            "items": [
                {
                    "requirement_id": str(w.requirement_id),
                    "section_code": "METHOD",
                    "source_kind": "DCE_REQUIREMENT",
                    "source_proposal_id": None,
                }
            ],
        },
    )
    assert plan.status_code == 201, plan.text
    read = w.client.get(f"/api/v1/preparation/{w.package_id}/response-plans", headers=w.headers)
    exact = read.json()["plans"][0]
    assert exact["state"] == "SOURCES_CURRENT" and exact["content"]["schema_version"] == 2
    item = exact["content"]["items"][0]
    assert item["source_kind"] == "DCE_REQUIREMENT"
    assert item["source_proposal_id"] is None and item["source_capability_version_id"] is None
    assert item["source_validity_state"] == item["source_evidence_state"] == "UNKNOWN"
    assert item["buyer_source_state"] == "CURRENT" and item["applicability_state"] == "UNKNOWN"
    draft_id = str(uuid4())
    body = {
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "plan_schema_version": 2,
        "expected_package_revision": 1,
        "draft_id": draft_id,
        "source_document_id": str(w.generated_document_id),
        "section_codes": ["METHOD"],
        "source_refs": [],
        "contributions": [
            {
                "requirement_id": str(w.requirement_id),
                "section_code": "METHOD",
                "content": (
                    "Le document doit être préparé et relu ; aucune conformité n’est attestée."
                ),
                "missing": "Pièce finale, signature et applicabilité à la portée non confirmées.",
            }
        ],
    }
    draft = w.client.post(
        f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers, json=body
    )
    assert draft.status_code == 201, draft.text
    assert (
        w.client.post(
            f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers, json=body
        ).status_code
        == 200
    )
    response = w.client.get(f"/api/v1/collaborator/preparation/{w.package_id}", headers=w.headers)
    assert response.status_code == 200, response.text
    package = response.json()
    saved = next(d for d in package["response_drafts"] if d["draft_id"] == draft_id)
    assert not saved.get("working_only", False)
    assert saved["content"] is not None
    assert "Consigne acheteur" in saved["content"] and "UNKNOWN" in saved["content"]
    coverage = w.client.post(
        f"/api/v1/collaborator/preparation/{w.package_id}/response-coverage",
        headers=w.headers,
        json={
            "draft_id": draft_id,
            "version": saved["version"],
            "content_sha256": saved["content_sha256"],
        },
    )
    assert coverage.status_code == 200, coverage.text
    view = coverage.json()
    assert view["cited_annexes"] == []
    assert view["coverage"] == view["signature"] == "UNKNOWN"
    assert len(view["requirements"]) == 1
    assert view["requirements"][0]["response_state"] == "TEXT_WITH_GAPS"

    review = w.client.post(
        f"/api/v1/preparation/{w.package_id}/reviews",
        headers=w.headers,
        json={
            "command_id": str(uuid4()),
            "idempotency_key": str(uuid4()),
            "review_id": str(uuid4()),
            "expected_package_revision": 2,
            "target_draft_id": draft_id,
            "target_draft_version": saved["version"],
            "target_content_sha256": saved["content_sha256"],
        },
    )
    assert review.status_code == 201, review.text


def _plan(w, *, source_kind="DCE_REQUIREMENT", requirement_id=None, version=2):
    return w.client.post(
        f"/api/v1/preparation/{w.package_id}/response-plans",
        headers=w.headers,
        json={
            "command_id": str(uuid4()),
            "idempotency_key": str(uuid4()),
            "plan_id": str(w.plan_id),
            "expected_package_revision": 0,
            "source_model_version": version,
            "items": [
                {
                    "requirement_id": str(requirement_id or w.requirement_id),
                    "section_code": "METHOD",
                    "source_kind": source_kind,
                    "source_proposal_id": None,
                }
            ],
        },
    )


def _draft_body(w):
    return {
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "draft_id": str(uuid4()),
        "plan_schema_version": 2,
        "expected_package_revision": 1,
        "source_document_id": str(w.generated_document_id),
        "section_codes": ["METHOD"],
        "source_refs": [],
        "contributions": [
            {
                "requirement_id": str(w.requirement_id),
                "section_code": "METHOD",
                "content": "Consigne identifiée, réponse proposée à relire.",
                "missing": "Justificatif et applicabilité non établis.",
            }
        ],
    }


def test_enterprise_source_without_its_proof_stays_unknown(response_case):
    w = response_case
    assert _plan(w, source_kind="ENTERPRISE_PROPOSAL").status_code == 201
    read = w.client.get(
        f"/api/v1/preparation/{w.package_id}/response-plans", headers=w.headers
    ).json()
    assert read["plans"][0]["state"] == "UNKNOWN"
    assert (
        w.client.post(
            f"/api/v1/preparation/{w.package_id}/response-drafts",
            headers=w.headers,
            json=_draft_body(w),
        ).status_code
        == 422
    )


def test_foreign_or_unknown_requirement_cannot_become_a_buyer_source(response_case):
    assert _plan(response_case, requirement_id=uuid4()).status_code == 404


def test_scope_change_requires_a_new_source_plan(response_case, session_factory):
    from app.modules.case.infrastructure.models.case import CaseRecord

    w = response_case
    assert _plan(w).status_code == 201
    with session_factory.begin() as session:
        case = session.get(CaseRecord, w.case_id)
        case.scope_fingerprint = ("a" if case.scope_fingerprint != "a" * 64 else "b") * 64
    response = w.client.post(
        f"/api/v1/preparation/{w.package_id}/response-drafts",
        headers=w.headers,
        json=_draft_body(w),
    )
    assert response.status_code == 422


def test_dce_source_cannot_launder_private_human_text_or_an_enterprise_reference(response_case):
    w = response_case
    invalid = {
        "command_id": str(uuid4()),
        "idempotency_key": str(uuid4()),
        "plan_id": str(w.plan_id),
        "expected_package_revision": 0,
        "items": [
            {
                "requirement_id": str(w.requirement_id),
                "section_code": "METHOD",
                "source_kind": "DCE_REQUIREMENT",
                "source_proposal_id": str(w.source.id),
            }
        ],
    }
    assert (
        w.client.post(
            f"/api/v1/preparation/{w.package_id}/response-plans", headers=w.headers, json=invalid
        ).status_code
        == 422
    )
    assert _plan(w).status_code == 201
    body = _draft_body(w)
    body["contributions"][0]["content"] = "Notre marge interne est de 45%."
    assert (
        w.client.post(
            f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers, json=body
        ).status_code
        == 422
    )


@pytest.mark.parametrize(
    "response_case",
    ["Le critère prix (40%) et la valeur technique (60%) sont annoncés."],
    indirect=True,
)
def test_only_exact_provenance_quote_is_exempted_from_privacy_filter(
    response_case, session_factory
):
    import json

    from app.bootstrap.application import _build_preparation_storage
    from app.modules.preparation.infrastructure.contribution_sources import (
        CONTRIBUTION_SOURCE_PREFIX,
        response_text_contains_private_data,
    )
    from app.modules.preparation.infrastructure.models import TechnicalResponseDraftRecord
    from app.platform.events.dispatcher import CommandExecutionError

    w = response_case
    assert _plan(w).status_code == 201
    body = _draft_body(w)
    result = w.client.post(
        f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers, json=body
    )
    assert result.status_code == 201, result.text
    with session_factory() as session:
        row = session.scalar(
            sa.select(TechnicalResponseDraftRecord).where(
                TechnicalResponseDraftRecord.tenant_id == w.actor.tenant_id
            )
        )
        text = _build_preparation_storage().read(storage_key=row.storage_key).decode()
        kwargs = dict(
            tenant_id=w.actor.tenant_id,
            case_id=w.case_id,
            dce_version_id=session.get(PreparationPackageRecord, w.package_id).dce_version_id,
            expected_plan=(str(w.plan_id), 1, str(w.package_id)),
        )
        assert not response_text_contains_private_data(session, content=text, **kwargs)
        assert response_text_contains_private_data(
            session, content=text + "\nNotre marge interne est de 45%.\n", **kwargs
        )
        quote = next(
            line for line in text.splitlines() if line.startswith(CONTRIBUTION_SOURCE_PREFIX)
        )
        source = json.loads(quote[len(CONTRIBUTION_SOURCE_PREFIX) :])
        source["buyer"]["buyer_excerpt"] = "Notre marge interne est de 45%."
        forged = text.replace(
            quote,
            CONTRIBUTION_SOURCE_PREFIX + json.dumps(source, ensure_ascii=False, sort_keys=True),
        )
        with pytest.raises(CommandExecutionError, match="CONTRIBUTION_SOURCE_UNKNOWN"):
            response_text_contains_private_data(session, content=forged, **kwargs)


@pytest.mark.parametrize("response_case", ["Le critère prix (40%) est annoncé."], indirect=True)
def test_schema2_correction_keeps_exact_sources_and_requires_a_new_review(
    response_case, session_factory
):
    from app.platform.security.models import TenantMembershipRecord

    w = response_case
    assert _plan(w).status_code == 201
    body = _draft_body(w)
    assert (
        w.client.post(
            f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers, json=body
        ).status_code
        == 201
    )
    with session_factory.begin() as session:
        membership = session.get(TenantMembershipRecord, w.actor.membership_id)
        membership.role = "PATRON_ADMIN"
    drafts = w.client.get(
        f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers
    ).json()["drafts"]
    original = drafts[0]
    target = dict(
        target_draft_id=original["draft_id"],
        target_draft_version=original["version"],
        target_content_sha256=original["content_sha256"],
    )
    review_id = str(uuid4())
    reviewed = w.client.post(
        f"/api/v1/preparation/{w.package_id}/reviews",
        headers=w.headers,
        json=dict(
            command_id=str(uuid4()),
            idempotency_key=str(uuid4()),
            review_id=review_id,
            expected_package_revision=2,
            **target,
        ),
    )
    assert reviewed.status_code == 201, reviewed.text
    returned = w.client.post(
        f"/api/v1/preparation/{w.package_id}/reviews/{review_id}/decision",
        headers=w.headers,
        json=dict(
            command_id=str(uuid4()),
            idempotency_key=str(uuid4()),
            review_id=review_id,
            expected_review_revision=1,
            decision_code="CORRECTIONS_REQUIRED",
            **target,
        ),
    )
    assert returned.status_code == 201, returned.text
    correction = dict(
        command_id=str(uuid4()),
        idempotency_key=str(uuid4()),
        review_id=review_id,
        plan_schema_version=2,
        correction_code="WORDING_UNCLEAR",
        instruction="Préciser la réserve.",
        corrected_content=original["content"]
        + "\nPrécision humaine : applicabilité toujours UNKNOWN.\n",
        **target,
    )
    for tampered in (
        correction["corrected_content"] + "\nMarge privée : 45%.\n",
        correction["corrected_content"].replace(
            "Le critère prix (40%) est annoncé.", "Budget privé : 5000 euros."
        ),
    ):
        rejected = w.client.post(
            f"/api/v1/preparation/{w.package_id}/reviews/{review_id}/corrections",
            headers=w.headers,
            json={
                **correction,
                "command_id": str(uuid4()),
                "idempotency_key": str(uuid4()),
                "corrected_content": tampered,
            },
        )
        assert rejected.status_code == 422, rejected.text
    result = w.client.post(
        f"/api/v1/preparation/{w.package_id}/reviews/{review_id}/corrections",
        headers=w.headers,
        json=correction,
    )
    assert result.status_code == 201, result.text
    replay = w.client.post(
        f"/api/v1/preparation/{w.package_id}/reviews/{review_id}/corrections",
        headers=w.headers,
        json=correction,
    )
    assert replay.status_code == 200
    after = w.client.get(
        f"/api/v1/preparation/{w.package_id}/response-drafts", headers=w.headers
    ).json()["drafts"]
    assert len(after) == 2
    assert after[0]["content"] == original["content"]
    assert after[1]["state"] == "DRAFT" and after[1]["version"] == 2
    assert after[1]["content_sha256"] != original["content_sha256"]
    corrected = after[1]
    target2 = dict(
        target_draft_id=corrected["draft_id"],
        target_draft_version=2,
        target_content_sha256=corrected["content_sha256"],
    )
    with session_factory.begin() as session:
        revision = session.get(PreparationPackageRecord, w.package_id).aggregate_revision
        session.get(TenantMembershipRecord, w.actor.membership_id).role = "COLLABORATEUR"
    selected = dict(
        draft_id=corrected["draft_id"], version=2, content_sha256=corrected["content_sha256"]
    )

    def snapshot_payload():
        return dict(
            command_id=str(uuid4()),
            idempotency_key=str(uuid4()),
            package_id=str(w.package_id),
            snapshot_id=str(uuid4()),
            expected_package_revision=revision,
            selected_response_draft=selected,
        )

    blocked = w.client.post(
        f"/api/v1/collaborator/preparation/{w.package_id}/snapshots",
        headers=w.headers,
        json=snapshot_payload(),
    )
    assert blocked.status_code == 422, blocked.text
    with session_factory.begin() as session:
        session.get(TenantMembershipRecord, w.actor.membership_id).role = "PATRON_ADMIN"
    new_review_id = review_id
    reviews = w.client.get(f"/api/v1/preparation/{w.package_id}/reviews", headers=w.headers).json()[
        "reviews"
    ]
    assert len(reviews) == 1
    assert reviews[0]["state"] == "REQUESTED"
    assert reviews[0]["target_content_sha256"] == corrected["content_sha256"]
    assert reviews[0]["target_draft_version"] == 2 and reviews[0]["decision_code"] is None
    accepted = w.client.post(
        f"/api/v1/preparation/{w.package_id}/reviews/{new_review_id}/decision",
        headers=w.headers,
        json=dict(
            command_id=str(uuid4()),
            idempotency_key=str(uuid4()),
            review_id=new_review_id,
            expected_review_revision=reviews[0]["revision"],
            decision_code="ACCEPTED",
            **target2,
        ),
    )
    assert accepted.status_code == 201, accepted.text
    with session_factory.begin() as session:
        revision = session.get(PreparationPackageRecord, w.package_id).aggregate_revision
        session.get(TenantMembershipRecord, w.actor.membership_id).role = "COLLABORATEUR"
    snapshot = snapshot_payload()
    frozen = w.client.post(
        f"/api/v1/collaborator/preparation/{w.package_id}/snapshots",
        headers=w.headers,
        json=snapshot,
    )
    assert frozen.status_code == 201, frozen.text
    with session_factory.begin() as session:
        revision = session.get(PreparationPackageRecord, w.package_id).aggregate_revision
    transmission = dict(
        command_id=str(uuid4()),
        idempotency_key=str(uuid4()),
        package_id=str(w.package_id),
        snapshot_id=snapshot["snapshot_id"],
        transmission_id=str(uuid4()),
        expected_package_revision=revision,
    )
    sent = w.client.post(
        f"/api/v1/collaborator/preparation/{w.package_id}/transmissions",
        headers=w.headers,
        json=transmission,
    )
    assert sent.status_code == 201, sent.text
    retry = w.client.post(
        f"/api/v1/collaborator/preparation/{w.package_id}/transmissions",
        headers=w.headers,
        json=transmission,
    )
    assert retry.status_code == 200
