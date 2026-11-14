import asyncio
from types import SimpleNamespace
from typing import cast
from unittest.mock import Mock
from uuid import uuid4

import pytest
from app.modules.dce.application.analysis import DceRcAnalysisService
from app.modules.dce.application.classification import DceDocumentClassificationService
from app.modules.dce.application.extraction import DceDocumentExtractionService
from app.modules.dce.application.requirements import DceRequirementsService
from app.workers.dce_processing import process_version


def test_processing_uses_exact_tenant_and_source_order_without_human_acts():
    tenant, version, first, second, analysis_id = (uuid4() for _ in range(5))
    calls = []

    class Extract:
        async def extract(self, **kw):
            calls.append(("extract", kw))

    class Classify:
        def classify(self, **kw):
            calls.append(("classify", kw))

    class Analyze:
        def analyze(self, **kw):
            calls.append(("analyze", kw))
            return SimpleNamespace(
                aggregate_refs=(
                    {"aggregate_type": "DCE_RC_ANALYSIS", "aggregate_id": str(analysis_id)},
                )
            )

    class Requirements:
        def materialize(self, **kw):
            calls.append(("requirements", kw))

    asyncio.run(
        process_version(
            tenant_id=tenant,
            version_id=version,
            document_ids=[first, second],
            extraction=cast(DceDocumentExtractionService, Extract()),
            classification=cast(DceDocumentClassificationService, Classify()),
            analysis=cast(DceRcAnalysisService, Analyze()),
            requirements=cast(DceRequirementsService, Requirements()),
        )
    )
    assert calls == [
        ("extract", dict(tenant_id=tenant, dce_document_id=first)),
        ("extract", dict(tenant_id=tenant, dce_document_id=second)),
        ("classify", dict(tenant_id=tenant, dce_version_id=version)),
        ("analyze", dict(tenant_id=tenant, dce_version_id=version)),
        (
            "requirements",
            dict(tenant_id=tenant, dce_version_id=version, dce_rc_analysis_id=analysis_id),
        ),
    ]


def test_extraction_failure_does_not_materialize_unproven_analysis():
    class Broken:
        async def extract(self, **kw):
            raise OSError("private detail never reported")

    classification = Mock(spec=DceDocumentClassificationService)
    analysis = Mock(spec=DceRcAnalysisService)
    requirements = Mock(spec=DceRequirementsService)
    with pytest.raises(OSError):
        asyncio.run(
            process_version(
                tenant_id=uuid4(),
                version_id=uuid4(),
                document_ids=[uuid4()],
                extraction=cast(DceDocumentExtractionService, Broken()),
                classification=classification,
                analysis=analysis,
                requirements=requirements,
            )
        )

    classification.classify.assert_not_called()
    analysis.analyze.assert_not_called()
    requirements.materialize.assert_not_called()
