"""Source-bound RC heading variants without adopting private DCE fixtures."""

from hashlib import sha256
from uuid import uuid4

import pytest
from app.modules.dce.application.classification import (
    ClassificationDocument,
    ClassificationFragment,
    project_dce_classification,
)


def classify(text):
    fragment = ClassificationFragment(
        extraction_id=uuid4(),
        fragment_id=uuid4(),
        ordinal=0,
        text=text,
        text_sha256=sha256(text.encode()).hexdigest(),
    )
    result = project_dce_classification(
        documents=(
            ClassificationDocument(
                dce_document_id=uuid4(),
                fragments=(fragment,),
            ),
        )
    ).results[0]
    for evidence in result.evidence:
        assert (
            text.encode()[evidence.start_byte_offset : evidence.end_byte_offset].decode()
            == evidence.excerpt
        )
    return result


@pytest.mark.parametrize(
    "title",
    [
        "REGLEMENT DE CONSULTATION (R.C)",
        "Règlement de la consultation (R.C.)",
        "REGLEMENT DE CONSULTATION (RC)",
    ],
)
def test_explicit_rc_abbreviation_on_title_retains_rc_over_body_references(title):
    result = classify(title + "\nConsultation locale\nPièces citées : CCTP, CCTP, CCAP.")
    assert (result.status, result.classification) == ("CLASSIFIED", "RC")
    assert len(result.evidence) == 1


@pytest.mark.parametrize("suffix", ["(guide)", "(R.C. et CCTP)"])
def test_unrecognized_parenthesis_is_not_a_title_override(suffix):
    result = classify("REGLEMENT DE CONSULTATION " + suffix + "\nPièces citées : CCTP, CCTP.")
    assert result.classification == "CCTP"


def test_two_adjacent_family_titles_still_require_review():
    result = classify("REGLEMENT DE CONSULTATION (R.C)\nCCAP\n")
    assert result.status == "REVIEW_REQUIRED"
    assert result.classification is None
