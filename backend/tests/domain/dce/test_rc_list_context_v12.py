from dataclasses import replace
from hashlib import sha256
from uuid import uuid4

from app.modules.dce.application.analysis import RcAnalysisSourceFragment, _project_rc_requirements


def fragment(text, **changes):
    return replace(
        RcAnalysisSourceFragment(
            dce_document_id=uuid4(),
            extraction_id=uuid4(),
            fragment_id=uuid4(),
            ordinal=1,
            text=text,
            text_sha256=sha256(text.encode()).hexdigest(),
            document_family="RC",
        ),
        **changes,
    )


def test_list_context_is_visible_unknown_without_contaminating_another_document():
    uncertain = fragment(
        "Si le lot 2 est retenu :\n- Le mémoire technique est obligatoire.\n"
        "- La visite est obligatoire."
    )
    clear = fragment("Le format PDF est obligatoire.")
    result = _project_rc_requirements(sources=(uncertain, clear), analysis_version="12")
    assert result.status == "COMPLETED"
    pending = [x for x in result.observations if x.fragment_id == uncertain.fragment_id]
    assert pending and all(x.directive == "UNSPECIFIED" for x in pending)
    assert all(x.rule_id.endswith("_CONTEXT_REVIEW_V12") for x in pending)
    assert any(
        x.fragment_id == clear.fragment_id and x.directive == "REQUIRED_SIGNAL"
        for x in result.observations
    )
    for x in result.observations:
        source = uncertain if x.fragment_id == uncertain.fragment_id else clear
        assert source.text.encode()[x.start_byte_offset : x.end_byte_offset].decode() == x.excerpt


def test_parent_context_across_fragments_is_not_silently_inherited():
    head = fragment("Si le lot 2 est retenu :")
    child = fragment(
        "- Le mémoire technique est obligatoire.",
        dce_document_id=head.dce_document_id,
        extraction_id=head.extraction_id,
        ordinal=2,
    )
    later = fragment(
        "La visite est obligatoire.",
        dce_document_id=head.dce_document_id,
        extraction_id=head.extraction_id,
        ordinal=3,
    )
    result = _project_rc_requirements(sources=(head, child, later), analysis_version="12")
    assert result.status == "COMPLETED"
    assert result.observations and all(x.directive == "UNSPECIFIED" for x in result.observations)


def test_long_clause_is_a_bounded_unknown_not_a_truncated_certainty():
    source = fragment("Si " + "contexte " * 180 + "le mémoire technique est obligatoire.")
    result = _project_rc_requirements(sources=(source,), analysis_version="12")
    assert result.status == "COMPLETED" and result.observations
    for x in result.observations:
        assert x.directive == "UNSPECIFIED" and x.rule_id.endswith("_CONTEXT_REVIEW_V12")
        assert len(x.excerpt.encode()) <= 1000
        assert source.text.encode()[x.start_byte_offset : x.end_byte_offset].decode() == x.excerpt


def test_historical_projection_still_refuses_unproven_lists():
    source = fragment("Si le lot 2 est retenu :\n- Le mémoire technique est obligatoire.")
    result = _project_rc_requirements(sources=(source,))
    assert result.status == "FAILED_SAFE" and result.failure_code == "RC_LIST_CONTEXT_UNPROVEN"


def test_bounded_citation_survives_command_normalization_with_exact_byte_offsets():
    from app.modules.dce.application.analysis import _recording_command

    source = fragment("Préambule " * 100 + "mémoire technique" + " suite " * 300)
    projection = _project_rc_requirements(sources=(source,), analysis_version="12")
    command = _recording_command(dce_version_id=uuid4(), projection=projection)
    assert command.observations
    projected = {(x.fragment_id, x.rule_id): x for x in projection.observations}
    for observation in command.observations:
        anchor = observation.sources[0]
        expected = projected[anchor.fragment_id, observation.rule_id]
        assert observation.excerpt == expected.excerpt
        assert (
            source.text.encode()[anchor.start_byte_offset : anchor.end_byte_offset].decode()
            == observation.excerpt
        )
        assert observation.directive == "UNSPECIFIED"
