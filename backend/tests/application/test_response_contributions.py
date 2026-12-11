import json
from typing import Any
from uuid import uuid4

import pytest
from app.modules.preparation.application.document_content import (
    ResponsePlanDraftItem,
    build_response_plan_draft,
)
from app.modules.preparation.public.contracts import CreateTechnicalResponseDraftRequest


def test_native_draft_request_accepts_typed_human_contributions():
    request = CreateTechnicalResponseDraftRequest.model_validate(
        dict(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            draft_id=uuid4(),
            source_document_id=uuid4(),
            expected_package_revision=1,
            section_codes=["METHOD"],
            source_refs=[uuid4()],
            contributions=[
                dict(
                    requirement_id=uuid4(),
                    section_code="METHOD",
                    content="Accès maintenu sans interruption.",
                    missing="Planning horaire à confirmer",
                )
            ],
        )
    )
    assert request.contributions[0].content == "Accès maintenu sans interruption."


def test_assembly_preserves_human_text_missing_parts_and_exact_requirement():
    from app.modules.preparation.public.contracts import ResponseContribution

    requirement = uuid4()
    item = ResponsePlanDraftItem(
        requirement_id=requirement,
        section_code="METHOD",
        capability_name="Site occupé",
        capability_title="Accès",
        capability_version_number=2,
        verified_source_count=1,
    )
    contribution = ResponseContribution(
        requirement_id=requirement,
        section_code="METHOD",
        content="Pas de fermeture. Si livraison : un signaleur accompagne le véhicule.",
        missing="Horaire et responsable à confirmer",
    )
    text = build_response_plan_draft(
        plan_version=3, draft_version=1, items=(item,), contributions=(contribution,)
    )
    assert str(requirement) in text
    assert contribution.content in text
    assert contribution.missing in text
    assert "Rédaction humaine" in text and "UNKNOWN" in text
    with pytest.raises(ValueError, match="CONTRIBUTION_PLAN_MISMATCH"):
        build_response_plan_draft(
            plan_version=3,
            draft_version=1,
            items=(item,),
            contributions=(contribution.model_copy(update={"requirement_id": uuid4()}),),
        )


@pytest.mark.parametrize(
    "values",
    [
        dict(content="", missing=""),
        dict(content="Marge de 20 %", missing=""),
        dict(content="Budget financier", missing=""),
    ],
)
def test_contributions_refuse_silent_empty_or_private_financial_wording(values):
    from app.modules.preparation.public.contracts import ResponseContribution
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        ResponseContribution(requirement_id=uuid4(), section_code="METHOD", **values)


def test_native_contribution_manifest_refuses_malformed_or_changed_provenance(monkeypatch):
    import json

    from app.modules.preparation.infrastructure import contribution_sources as sources
    from app.platform.events.dispatcher import CommandExecutionError

    requirement = uuid4()
    buyer = {"requirement_id": str(requirement), "source_state": "CURRENT_SOURCE"}
    monkeypatch.setattr(
        sources, "contribution_source_snapshots", lambda *a, **k: {requirement: buyer}
    )
    content = "- Sources résolues côté serveur : " + json.dumps(
        {"buyer": buyer, "human_content_present": True, "section_code": "METHOD"}
    )
    sources.validate_contribution_sources(
        None, tenant_id=uuid4(), case_id=uuid4(), dce_version_id=uuid4(), content=content
    )
    with pytest.raises(CommandExecutionError, match="CONTRIBUTION_SOURCE_UNKNOWN"):
        sources.validate_contribution_sources(
            None,
            tenant_id=uuid4(),
            case_id=uuid4(),
            dce_version_id=uuid4(),
            content=content.replace("CURRENT_SOURCE", "UNKNOWN"),
        )
    with pytest.raises(CommandExecutionError, match="CONTRIBUTION_SOURCE_UNKNOWN"):
        sources.validate_contribution_sources(
            None,
            tenant_id=uuid4(),
            case_id=uuid4(),
            dce_version_id=uuid4(),
            content="- Sources résolues côté serveur : nope",
        )


def test_legacy_draft_command_keeps_its_pre_contributions_payload():
    from app.modules.preparation.application.review_commands import (
        CreateTechnicalResponseDraftCommand,
    )

    command = CreateTechnicalResponseDraftCommand(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        draft_id=uuid4(),
        package_id=uuid4(),
        source_document_id=uuid4(),
        expected_package_revision=1,
        section_codes=["METHOD"],
        source_refs=[uuid4()],
    )
    assert "contributions" not in command.model_dump(mode="json")


def test_unknown_missing_only_manifest_cannot_authorize_later_corrected_text(monkeypatch):
    import json

    from app.modules.preparation.infrastructure import contribution_sources as sources
    from app.platform.events.dispatcher import CommandExecutionError

    requirement = uuid4()
    buyer = {"requirement_id": str(requirement), "source_state": "UNKNOWN"}

    def current(*args, **kwargs):
        if kwargs["contributions"][0].content:
            raise CommandExecutionError("CONTRIBUTION_SOURCE_UNKNOWN")
        return {requirement: buyer}

    monkeypatch.setattr(sources, "contribution_source_snapshots", current)
    text = (
        "- Sources résolues côté serveur : "
        + json.dumps({"buyer": buyer, "human_content_present": False, "section_code": "METHOD"})
        + "\nUne correction ajoute désormais une réponse."
    )
    with pytest.raises(CommandExecutionError, match="CONTRIBUTION_SOURCE_UNKNOWN"):
        sources.validate_contribution_sources(
            None, tenant_id=uuid4(), case_id=uuid4(), dce_version_id=uuid4(), content=text
        )


def test_source_nature_preserves_legacy_intent_and_rejects_mixed_authority():
    from app.modules.preparation.application.plan_commands import (
        CreatePreparationResponsePlanCommand,
    )
    from app.modules.preparation.public.contracts import CreatePreparationResponsePlanRequest
    from pydantic import BaseModel, ValidationError

    requirement, proposal = uuid4(), uuid4()
    payload: dict[str, Any] = dict(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        plan_id=uuid4(),
        package_id=uuid4(),
        expected_package_revision=0,
        items=[
            dict(requirement_id=requirement, section_code="METHOD", source_proposal_id=proposal)
        ],
    )
    legacy = CreatePreparationResponsePlanCommand(**payload).model_dump(mode="json")
    assert "source_model_version" not in legacy
    assert "source_kind" not in legacy["items"][0]
    explicit = CreatePreparationResponsePlanCommand(
        **{**payload, "items": [{**payload["items"][0], "source_kind": "ENTERPRISE_PROPOSAL"}]}
    ).model_dump(mode="json")
    assert explicit == legacy
    models: list[tuple[type[BaseModel], dict[str, Any]]] = [
        (CreatePreparationResponsePlanCommand, payload),
        (
            CreatePreparationResponsePlanRequest,
            {k: v for k, v in payload.items() if k != "package_id"},
        ),
    ]
    for model, data in models:
        with pytest.raises(ValidationError):
            model.model_validate(
                {**data, "items": [{**data["items"][0], "source_kind": "DCE_REQUIREMENT"}]}
            )


def test_one_requirement_cannot_silently_change_source_nature_between_sections():
    from app.modules.preparation.public.contracts import CreatePreparationResponsePlanRequest
    from pydantic import ValidationError

    requirement = uuid4()
    with pytest.raises(ValidationError, match="RESPONSE_PLAN_SOURCE_KIND_CONFLICT"):
        CreatePreparationResponsePlanRequest(
            command_id=uuid4(),
            idempotency_key=uuid4(),
            plan_id=uuid4(),
            expected_package_revision=0,
            items=[
                dict(requirement_id=requirement, section_code="METHOD", source_proposal_id=None),
                dict(
                    requirement_id=requirement,
                    section_code="SOURCES",
                    source_proposal_id=None,
                    source_kind="DCE_REQUIREMENT",
                ),
            ],
        )


def test_legacy_correction_keeps_its_payload_and_financial_refusal():
    from app.modules.preparation.application.review_commands import AddPreparationCorrectionCommand
    from pydantic import ValidationError

    fields = dict(
        command_id=uuid4(),
        idempotency_key=uuid4(),
        review_id=uuid4(),
        package_id=uuid4(),
        correction_code="WORDING_UNCLEAR",
        instruction="Préciser.",
    )
    command = AddPreparationCorrectionCommand(**fields, corrected_content="Texte corrigé.")
    assert "plan_schema_version" not in command.model_dump(mode="json")
    with pytest.raises(ValidationError, match="FINANCIAL_DATA_FORBIDDEN"):
        AddPreparationCorrectionCommand(**fields, corrected_content="Marge privée : 45%.")


def test_unresolved_source_context_is_kept_as_a_missing_item_in_the_exact_wording():
    from app.modules.preparation.infrastructure.response_artifact import source_contributions
    from app.modules.preparation.public.contracts import ResponseContribution

    requirement = uuid4()
    item = ResponsePlanDraftItem(
        requirement_id=requirement,
        section_code="METHOD",
        capability_name=None,
        capability_title=None,
        capability_version_number=None,
        verified_source_count=0,
        source_kind="DCE_REQUIREMENT",
        buyer_source_state="CURRENT",
        source_snapshot=json.dumps({"buyer": {"context_review_state": "REVIEW_REQUIRED"}}),
    )
    content = build_response_plan_draft(
        plan_version=1,
        draft_version=1,
        items=(item,),
        contributions=(
            ResponseContribution(
                requirement_id=requirement,
                section_code="METHOD",
                content="Méthode proposée à relire.",
                missing="",
            ),
        ),
    )
    missing = source_contributions(content.encode())[(str(requirement), "METHOD")].missing
    assert "Contexte source à relire" in missing
    assert "aucune obligation héritée" in missing
