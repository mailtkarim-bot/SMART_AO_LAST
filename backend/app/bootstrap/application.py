"""FastAPI composition root for SMART_AO V8.

Business rules remain in module handlers. This composition root assembles only
technical adapters and public HTTP routes; it never performs a business
transition or directly queries an ORM record from a route.
"""

from __future__ import annotations

# ruff: noqa: E501
import os
import socket
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

import sqlalchemy as sa
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session, sessionmaker

from app.interfaces.http.routes.assignment_history import build_assignment_history_router
from app.interfaces.http.routes.assignment_interactions import (
    build_assignment_interaction_router,
)
from app.interfaces.http.routes.authentication import (
    AuthenticationHttpRuntime,
    build_authentication_router,
)
from app.interfaces.http.routes.case_analysis_summary import build_case_analysis_summary_router
from app.interfaces.http.routes.case_assigned import build_assigned_case_router
from app.interfaces.http.routes.case_closure import build_case_closure_router
from app.interfaces.http.routes.case_creation import build_case_creation_router
from app.interfaces.http.routes.case_dce_applicability import build_case_dce_applicability_router
from app.interfaces.http.routes.case_dce_reading import build_case_dce_reading_router
from app.interfaces.http.routes.case_handover import build_case_handover_routers
from app.interfaces.http.routes.case_partners import build_case_partner_router
from app.interfaces.http.routes.case_resolution import build_case_resolution_router
from app.interfaces.http.routes.cash_schedule import build_cash_schedule_router
from app.interfaces.http.routes.collaborator_capabilities import (
    build_collaborator_capability_router,
)
from app.interfaces.http.routes.collaborator_info_blockers import (
    build_collaborator_info_blocker_router,
)
from app.interfaces.http.routes.collaborator_work_tasks import (
    build_collaborator_work_task_router,
)
from app.interfaces.http.routes.consultations import (
    ConsultationSecurityRuntime,
    build_consultation_router,
)
from app.interfaces.http.routes.continuity import build_continuity_router
from app.interfaces.http.routes.dce_requirement_confirmations import (
    build_dce_requirement_confirmation_router,
)
from app.interfaces.http.routes.dce_staging import build_dce_staging_router
from app.interfaces.http.routes.dce_versions import build_dce_version_router
from app.interfaces.http.routes.invitations import build_invitation_router
from app.interfaces.http.routes.knowledge import build_knowledge_router
from app.interfaces.http.routes.market_watch import build_market_watch_router
from app.interfaces.http.routes.observability import build_observability_router
from app.interfaces.http.routes.patron_actions import build_patron_action_router
from app.interfaces.http.routes.patron_assignment_cockpit import (
    build_patron_assignment_cockpit_router,
)
from app.interfaces.http.routes.patron_assignment_management import (
    build_patron_assignment_management_router,
)
from app.interfaces.http.routes.patron_boamp_opportunities import (
    build_patron_boamp_opportunity_router,
)
from app.interfaces.http.routes.patron_business_method_profiles import (
    build_patron_business_method_profile_router,
)
from app.interfaces.http.routes.patron_capacity import build_patron_capacity_router
from app.interfaces.http.routes.patron_case_contract_changes import (
    build_operational_case_contract_change_router,
    build_patron_case_contract_change_router,
)
from app.interfaces.http.routes.patron_commitment_card import build_patron_commitment_card_router
from app.interfaces.http.routes.patron_consolidated_export_resumption import (
    build_patron_consolidated_export_resumption_router,
)
from app.interfaces.http.routes.patron_contract_baseline_impacts import (
    build_patron_contract_baseline_impact_router,
)
from app.interfaces.http.routes.patron_contract_execution_evidence import (
    build_patron_contract_execution_evidence_router,
)
from app.interfaces.http.routes.patron_contract_proof_reviews import (
    build_patron_contract_proof_review_router,
)
from app.interfaces.http.routes.patron_contract_query_export_audit import (
    build_patron_contract_query_export_audit_router,
)
from app.interfaces.http.routes.patron_contract_query_exports import (
    build_patron_contract_query_export_router,
)
from app.interfaces.http.routes.patron_contract_query_receipts import (
    build_patron_contract_query_receipt_router,
)
from app.interfaces.http.routes.patron_dce_contract_risks import (
    build_patron_dce_contract_risk_router,
)
from app.interfaces.http.routes.patron_decisions import build_patron_decision_router
from app.interfaces.http.routes.patron_enterprise_capabilities import (
    build_patron_enterprise_capability_router,
)
from app.interfaces.http.routes.patron_enterprise_library import (
    build_patron_enterprise_library_router,
)
from app.interfaces.http.routes.patron_enterprise_registry import (
    build_patron_enterprise_registry_router,
)
from app.interfaces.http.routes.patron_export_operational_handoff import (
    build_patron_export_operational_handoff_router,
)
from app.interfaces.http.routes.patron_export_verification_owner_acts import (
    build_patron_export_verification_owner_act_router,
)
from app.interfaces.http.routes.patron_export_verification_timeline import (
    build_patron_export_verification_timeline_router,
)
from app.interfaces.http.routes.patron_final_unknown_audit import (
    build_patron_final_unknown_audit_router,
)
from app.interfaces.http.routes.patron_financial_reports import (
    build_patron_financial_report_router,
)
from app.interfaces.http.routes.patron_human_resumption import build_patron_human_resumption_router
from app.interfaces.http.routes.patron_human_resumption_timeline import (
    build_patron_human_resumption_timeline_router,
)
from app.interfaces.http.routes.patron_opportunity_watch_profiles import (
    build_patron_opportunity_watch_profile_router,
)
from app.interfaces.http.routes.patron_partner_offer_line_comparisons import (
    build_patron_partner_offer_line_comparisons_router,
)
from app.interfaces.http.routes.patron_partner_offer_prices import (
    build_patron_partner_offer_prices_router,
)
from app.interfaces.http.routes.patron_partner_offer_scope_reviews import (
    build_patron_partner_offer_scope_reviews_router,
)
from app.interfaces.http.routes.patron_payment_collection_rejection_review import (
    build_patron_payment_collection_rejection_review_router,
)
from app.interfaces.http.routes.patron_payment_cycle import build_patron_payment_cycle_router
from app.interfaces.http.routes.patron_payment_cycle_qualification_write import (
    build_patron_payment_cycle_qualification_write_router,
)
from app.interfaces.http.routes.patron_payment_cycle_review_read import (
    build_patron_payment_cycle_review_read_router,
)
from app.interfaces.http.routes.patron_payment_cycle_review_write import (
    build_patron_payment_cycle_review_router,
)
from app.interfaces.http.routes.patron_payment_cycle_timeline import (
    build_patron_payment_cycle_timeline_router,
)
from app.interfaces.http.routes.patron_payment_cycle_write import (
    build_patron_payment_cycle_write_router,
)
from app.interfaces.http.routes.patron_payment_unknown_audit import (
    build_patron_payment_unknown_audit_router,
)
from app.interfaces.http.routes.patron_payment_unknown_audit_owner_act_read import (
    build_patron_payment_unknown_audit_owner_act_read_router,
)
from app.interfaces.http.routes.patron_payment_unknown_audit_owner_act_write import (
    build_patron_payment_unknown_audit_owner_act_router,
)
from app.interfaces.http.routes.patron_post_reception_obligations import (
    build_patron_post_reception_obligations_router,
)
from app.interfaces.http.routes.patron_pricing import build_patron_pricing_router
from app.interfaces.http.routes.patron_pricing_import import build_patron_pricing_import_router
from app.interfaces.http.routes.patron_pricing_positions import (
    build_patron_pricing_positions_router,
)
from app.interfaces.http.routes.patron_regulatory_profiles import (
    build_patron_regulatory_profile_router,
)
from app.interfaces.http.routes.patron_submission import build_patron_submission_router
from app.interfaces.http.routes.patron_submission_evidence import (
    build_patron_submission_evidence_router,
)
from app.interfaces.http.routes.patron_submission_signature import (
    build_patron_submission_signature_router,
)
from app.interfaces.http.routes.patron_unknown_audit_provenance import (
    build_patron_unknown_audit_provenance_router,
)
from app.interfaces.http.routes.preparation import (
    build_preparation_review_router,
    build_preparation_router,
)
from app.interfaces.http.routes.preparation_transmission import (
    build_preparation_transmission_router,
)
from app.interfaces.http.routes.shared_resources import build_shared_resource_router
from app.modules.case.application.link_consultation_handler import LinkCaseConsultationHandler
from app.modules.case.application.link_dce_version_handler import LinkCaseDceVersionHandler
from app.modules.case.application.regulatory_profile import RegulatoryProfileService
from app.modules.case.application.regulatory_profile_handler import (
    RegulatoryProfileReadService,
    regulatory_profile_handlers,
)
from app.modules.case.infrastructure.analysis_assessment_handler import (
    RecordAnalysisAssessmentHandler,
)
from app.modules.case.infrastructure.analysis_dossier_handler import RecordAnalysisDossierHandler
from app.modules.case.infrastructure.models.case import CaseRecord
from app.modules.case.infrastructure.repositories import SqlAlchemyCaseRepository
from app.modules.case.infrastructure.resolution_reader import SqlAlchemyCaseResolutionReader
from app.modules.dce.application.consolidated_export_resumption_handler import (
    ConsolidatedExportResumptionReadService,
)
from app.modules.dce.application.contract_baseline_handler import (
    ContractBaselineImpactReadService,
    ContractBaselineImpactWriteService,
    contract_baseline_handlers,
)
from app.modules.dce.application.contract_query_export_handler import (
    ContractQueryExportReadService,
    contract_query_export_handlers,
)
from app.modules.dce.application.contract_query_export_transition_handler import (
    ContractQueryExportAuditReadService,
    contract_query_export_transition_handlers,
)
from app.modules.dce.application.contract_query_receipt_handler import (
    ContractQueryReceiptReadService,
    contract_query_receipt_handlers,
)
from app.modules.dce.application.contract_review_handler import (
    ContractProofReviewReadService,
    contract_review_handlers,
)
from app.modules.dce.application.contract_risk_read import PatronDceContractRiskReadService
from app.modules.dce.application.export_operational_handoff_handler import (
    ExportOperationalHandoffReadService,
)
from app.modules.dce.application.export_verification_owner_act_handler import (
    ExportVerificationOwnerActReadService,
)
from app.modules.dce.application.export_verification_timeline_handler import (
    ExportVerificationTimelineReadService,
)
from app.modules.dce.application.final_unknown_audit_handler import FinalUnknownAuditReadService
from app.modules.dce.application.handlers import (
    ClaimDceStagedObjectUploadHandler,
    CreateConsultationHandler,
    ExpireDceStagedObjectHandler,
    PrepareDceStagingHandler,
    RecordCaseDceImpactRunHandler,
    RecordDceDocumentClassificationRunHandler,
    RecordDceDocumentExtractionHandler,
    RecordDceRcAnalysisHandler,
    RecordDceRequirementConfirmationHandler,
    RecordDceRequirementMaterializationRunHandler,
    RecordDceStagedObjectQuarantineHandler,
    RecordDceStagedObjectScanHandler,
    RegisterDceVersionHandler,
    RejectDceStagedObjectUploadHandler,
)
from app.modules.dce.application.human_resumption_handler import human_resumption_handlers
from app.modules.dce.application.human_resumption_read_handler import HumanResumptionReadService
from app.modules.dce.application.human_resumption_timeline_handler import (
    HumanResumptionTimelineReadService,
)
from app.modules.dce.application.impact import CaseDceImpactService
from app.modules.dce.application.queries import ConsultationProjection
from app.modules.dce.application.requirement_confirmation import (
    DceRequirementConfirmationService,
)
from app.modules.dce.application.unknown_audit_provenance_handler import (
    UnknownAuditProvenanceReadService,
)
from app.modules.dce.application.upload import DceUploadService
from app.modules.dce.infrastructure.case_assigned_reader import SqlAlchemyAssignedCaseReader
from app.modules.dce.infrastructure.case_dce_reading_reader import (
    SqlAlchemyCaseDceReadingReader,
)
from app.modules.dce.infrastructure.consultation_projection_reader import (
    SqlAlchemyConsultationProjectionReader,
)
from app.modules.dce.infrastructure.contract_risk_reader import (
    SqlAlchemyDceContractRiskSignalReader,
)
from app.modules.dce.infrastructure.models.consultation import ConsultationRecord
from app.modules.dce.infrastructure.models.dce_extraction import DceDocumentExtractionRecord
from app.modules.dce.infrastructure.models.dce_staging import DceStagedObjectRecord
from app.modules.dce.infrastructure.models.dce_version import DceDocumentRecord, DceVersionRecord
from app.modules.dce.infrastructure.quarantine import (
    ClamdTcpMalwareScanAdapter,
    LocalQuarantineStorageAdapter,
    PythonMagicContentInspectionAdapter,
)
from app.modules.dce.infrastructure.repositories import SqlAlchemyConsultationRepository
from app.modules.decision.application.finalize import (
    PatronDecisionFinalizationService,
    decision_finalization_handlers,
)
from app.modules.decision.application.lifecycle import (
    PatronDecisionLifecycleService,
    decision_lifecycle_handlers,
)
from app.modules.decision.application.patron_dossier import PatronDecisionDossierService
from app.modules.decision.application.risk import (
    PatronDecisionRiskService,
    PatronDecisionRiskTreatmentService,
    decision_risk_handlers,
)
from app.modules.decision.application.risk_read import PatronDecisionRiskReadService
from app.modules.decision.application.risk_requirement import (
    PatronDecisionRiskRequirementService,
    decision_risk_requirement_link_handlers,
)
from app.modules.decision.application.risk_requirement_read import (
    PatronDecisionRiskRequirementReadService,
)
from app.modules.decision.infrastructure.cctp_pricing_contradiction_reader import (
    SqlAlchemyDecisionCctpPricingContradictionReader,
)
from app.modules.decision.infrastructure.cctp_pricing_reader import (
    SqlAlchemyDecisionCctpPricingCrossingReader,
)
from app.modules.decision.infrastructure.commitment_service import (
    CommitmentCardService,
    LinkConditionAssessmentHandler,
)
from app.modules.decision.infrastructure.condition_repository import (
    SqlAlchemyDecisionConditionRepository,
)
from app.modules.decision.infrastructure.dossier_reader import SqlAlchemyDecisionDossierReader
from app.modules.decision.infrastructure.repositories import (
    SqlAlchemyDecisionLifecycleRepository,
    SqlAlchemyDecisionRepository,
)
from app.modules.decision.infrastructure.risk_repository import SqlAlchemyDecisionRiskRepository
from app.modules.decision.infrastructure.risk_requirement_reader import (
    SqlAlchemyDecisionRiskRequirementReader,
)
from app.modules.decision.infrastructure.risk_requirement_repository import (
    SqlAlchemyDecisionRiskRequirementLinkRepository,
)
from app.modules.decision.infrastructure.verified_context_reader import (
    SqlAlchemyDecisionVerifiedContextReader,
)
from app.modules.enterprise.application.business_method_profile_handler import (
    BusinessMethodProfileService,
    business_method_profile_handlers,
)
from app.modules.enterprise.application.enterprise_capability import (
    EnterpriseCapabilityService,
    enterprise_capability_handlers,
)
from app.modules.enterprise.application.enterprise_library import (
    EnterpriseLibraryService,
    enterprise_library_handlers,
)
from app.modules.enterprise.application.enterprise_upload import (
    EnterprisePrivateUploadService,
    enterprise_upload_handlers,
)
from app.modules.enterprise.application.ports import CompanyRegistryPort
from app.modules.enterprise.application.registry_lookup import EnterpriseRegistryLookupService
from app.modules.enterprise.infrastructure.capability_context_reader import (
    SqlAlchemyEnterpriseCapabilityContextReader,
)
from app.modules.enterprise.infrastructure.insee_registry import InseeSireneRegistry
from app.modules.enterprise.infrastructure.library_reader import SqlAlchemyEnterpriseLibraryReader
from app.modules.knowledge.application.service import KnowledgeRetrievalService
from app.modules.market_watch.application.ports import PublicNoticeSearchPort
from app.modules.market_watch.application.service import PublicNoticeSearchService
from app.modules.market_watch.infrastructure.boamp import BoampReadOnlySearch
from app.modules.membership.application.assignment import (
    AssignmentInteractionService,
    assignment_handlers,
)
from app.modules.membership.application.assignment_history import AssignmentHistoryService
from app.modules.membership.application.buyer_price_drafts import PatronBuyerPriceDraftService
from app.modules.membership.application.collab_capability import (
    CollaboratorCapabilityAssessmentService,
    collaborator_capability_handlers,
)
from app.modules.membership.application.collab_info_blockers import (
    CollaboratorInfoBlockerService,
    collaborator_info_blocker_handlers,
)
from app.modules.membership.application.collab_work_task import (
    CollaboratorWorkTaskService,
    collaborator_work_task_handlers,
)
from app.modules.membership.application.financial_report import PatronFinancialReportService
from app.modules.membership.application.financial_report_draft import (
    CreateFinancialReportDraftHandler,
    PatronFinancialReportDraftCreationService,
)
from app.modules.membership.application.financial_report_lines import (
    PatronFinancialReportLineService,
    financial_report_line_handlers,
)
from app.modules.membership.application.financial_report_publication import (
    PatronFinancialReportPublicationService,
    PublishFinancialReportHandler,
)
from app.modules.membership.application.mutation_service import MembershipMutationService
from app.modules.membership.application.patron_assignment import (
    PatronAssignmentManagementService,
    patron_assignment_handlers,
)
from app.modules.membership.application.patron_assignment_cockpit import (
    PatronAssignmentCockpitService,
)
from app.modules.membership.infrastructure.assignment_history_reader import (
    SqlAlchemyAssignmentHistoryReader,
)
from app.modules.membership.infrastructure.assignment_management_reader import (
    SqlAlchemyAssignmentManagementReader,
)
from app.modules.membership.infrastructure.buyer_price_drafts import (
    SaveBuyerPriceDraftHandler,
    SqlAlchemyBuyerPriceDraftReader,
)
from app.modules.membership.infrastructure.buyer_price_release import ReleaseBuyerPriceHandler
from app.modules.membership.infrastructure.collab_capability_reader import (
    SqlAlchemyCollaboratorCapabilityReader,
)
from app.modules.membership.infrastructure.collab_info_blockers_reader import (
    SqlAlchemyCollaboratorInfoBlockerReader,
)
from app.modules.membership.infrastructure.collab_work_task_reader import (
    SqlAlchemyCollaboratorWorkTaskReader,
)
from app.modules.membership.infrastructure.financial_draft_case_reader import (
    SqlAlchemyFinancialDraftCaseReader,
)
from app.modules.membership.infrastructure.financial_report_reader import (
    SqlAlchemyFinancialReportReader,
)
from app.modules.membership.infrastructure.financial_report_snapshot_reader import (
    SqlAlchemyFinancialReportSnapshotReader,
)
from app.modules.membership.infrastructure.native_buyer_price import (
    GenerateNativeBuyerPriceHandler,
    ReleaseNativeBuyerPriceHandler,
    SqlAlchemyNativeBuyerPriceReader,
)
from app.modules.membership.infrastructure.patron_assignment_cockpit_reader import (
    SqlAlchemyPatronAssignmentCockpitReader,
)
from app.modules.opportunity.application.boamp_case_creation import (
    BoampAwareCreateCaseHandler,
    BoampCaseCreationService,
)
from app.modules.opportunity.application.patron_watch_profile import (
    PatronWatchProfileService,
    opportunity_watch_profile_handlers,
)
from app.modules.opportunity.infrastructure.boamp_qualification_repository import (
    BoampQualificationRepository,
)
from app.modules.opportunity.infrastructure.case_unknown_reader import (
    SqlAlchemyBoampCaseUnknownReader,
)
from app.modules.optimization.infrastructure.dated_service import (
    DatedCapacityService,
    RecordDatedCapacityHandler,
)
from app.modules.partner.application.partner_handler import (
    CasePartnerService,
    partner_event_handlers,
)
from app.modules.patron_action.application.case_handover import (
    CaseHandoverService,
    case_handover_handlers,
)
from app.modules.patron_action.application.case_interview_handler import (
    CaseInterviewService,
    case_interview_handlers,
)
from app.modules.patron_action.application.order import CaseOrderService, case_order_handlers
from app.modules.patron_action.application.outcome import CaseOutcomeService, case_outcome_handlers
from app.modules.patron_action.application.service import (
    PatronActionService,
    PatronActionWriter,
    patron_action_handlers,
)
from app.modules.patron_action.application.teaching_applicability_handler import (
    CaseTeachingApplicabilityService,
    case_teaching_applicability_handlers,
)
from app.modules.patron_action.application.transition_service import (
    PatronActionTransitionService,
    patron_action_transition_handlers,
)
from app.modules.patron_action.infrastructure.handover_reader import (
    SqlAlchemyCaseHandoverReader,
)
from app.modules.preparation.application.review import (
    PreparationReviewService,
    preparation_review_handlers,
)
from app.modules.preparation.application.service import PreparationService, preparation_handlers
from app.modules.preparation.application.transmission import (
    PreparationTransmissionService,
    preparation_transmission_handlers,
)
from app.modules.preparation.infrastructure.dce_preparation_reader import (
    SqlAlchemyPreparationDceReader,
)
from app.modules.preparation.infrastructure.document_storage import (
    GeneratedDocumentStorage,
    LocalGeneratedDocumentStorage,
)
from app.modules.preparation.infrastructure.response_plan_reader import (
    SqlAlchemyPreparationResponsePlanSourceReader,
)
from app.modules.preparation.infrastructure.submission_source_reader import (
    PreparationSubmissionSourceReader,
)
from app.modules.pricing.application.case_closure import CaseClosureService, closure_handlers
from app.modules.pricing.application.case_contract_change import (
    CaseContractChangeService,
    case_contract_change_handlers,
)
from app.modules.pricing.application.case_contract_change_evidence_upload import (
    MAX_EVIDENCE_BYTES,
    CaseContractChangeEvidenceUploadService,
)
from app.modules.pricing.application.contract_execution_evidence_handler import (
    contract_execution_evidence_handlers,
)
from app.modules.pricing.application.contract_execution_evidence_read_handler import (
    ContractExecutionEvidenceReadService,
    ContractInstrumentSupersessionReadService,
    ContractInstrumentVersionReadService,
)
from app.modules.pricing.application.contract_execution_evidence_requalification_handler import (
    contract_execution_evidence_requalification_handlers,
)
from app.modules.pricing.application.contract_execution_evidence_requalification_read_handler import (
    ContractExecutionEvidenceRequalificationReadService,
)
from app.modules.pricing.application.contract_execution_evidence_timeline_read_handler import (
    ContractExecutionEvidenceTimelineReadService,
)
from app.modules.pricing.application.contract_instrument_supersession_handler import (
    contract_instrument_supersession_handlers,
)
from app.modules.pricing.application.contract_instrument_version_handler import (
    contract_instrument_version_handlers,
)
from app.modules.pricing.application.file_security import LibmagicClamdPricingFileSecurity
from app.modules.pricing.application.import_creation import PricingImportCreationService
from app.modules.pricing.application.import_creation_handler import pricing_import_creation_handlers
from app.modules.pricing.application.import_handler import pricing_import_handlers
from app.modules.pricing.application.import_preview import PricingImportPreviewService
from app.modules.pricing.application.import_read import PricingImportReadService
from app.modules.pricing.application.import_service import PricingImportService
from app.modules.pricing.application.partner_offer_line_comparison_handler import (
    PartnerOfferLineComparisonService,
    partner_offer_line_comparison_handlers,
)
from app.modules.pricing.application.partner_offer_price_handler import (
    PartnerOfferPriceService,
    partner_offer_price_handlers,
)
from app.modules.pricing.application.partner_offer_scope_review_handler import (
    PartnerOfferScopeReviewService,
    partner_offer_scope_review_handlers,
)
from app.modules.pricing.application.payment_collection_rejection_review_handler import (
    payment_collection_rejection_review_handlers,
)
from app.modules.pricing.application.payment_collection_rejection_review_read_handler import (
    PaymentCollectionRejectionReviewReadService,
)
from app.modules.pricing.application.payment_cycle_handler import (
    PaymentCycleReadService,
    PaymentCycleWriteService,
    payment_cycle_handlers,
)
from app.modules.pricing.application.payment_cycle_review_handler import (
    payment_cycle_review_handlers,
)
from app.modules.pricing.application.payment_cycle_review_read_handler import (
    PaymentCycleReviewReadService,
)
from app.modules.pricing.application.payment_unknown_audit_owner_act_handler import (
    payment_unknown_audit_owner_act_handlers,
)
from app.modules.pricing.application.payment_unknown_audit_owner_act_read_handler import (
    PaymentUnknownAuditOwnerActReadService,
)
from app.modules.pricing.application.post_reception_obligation_handler import (
    post_reception_obligation_handlers,
)
from app.modules.pricing.application.post_reception_obligation_read_handler import (
    PostReceptionObligationReadService,
)
from app.modules.pricing.application.post_reception_obligation_transition_handler import (
    post_reception_obligation_transition_handlers,
)
from app.modules.pricing.application.scenario_handler import pricing_scenario_handlers
from app.modules.pricing.application.service import PricingScenarioService
from app.modules.pricing.application.transition_handler import pricing_scenario_transition_handlers
from app.modules.pricing.application.transition_service import PricingScenarioTransitionService
from app.modules.pricing.infrastructure.case_closure_reader import SqlAlchemyCaseClosureReader
from app.modules.pricing.infrastructure.case_contract_change_evidence_repository import (
    SqlAlchemyCaseContractChangeEvidenceRepository,
)
from app.modules.pricing.infrastructure.case_contract_change_reader import (
    SqlAlchemyCaseContractChangeReader,
)
from app.modules.pricing.infrastructure.case_reader import SqlAlchemyCaseExistenceReader
from app.modules.pricing.infrastructure.cash_schedule import (
    RecordCashScheduleHandler,
    SqlAlchemyCashScheduleReader,
)
from app.modules.pricing.infrastructure.import_reader import SqlAlchemyImportPreviewReader
from app.modules.pricing.infrastructure.position_handler import RecordPricingPositionReviewHandler
from app.modules.pricing.infrastructure.position_service import PricingPositionService
from app.modules.pricing.infrastructure.scenario_reader import SqlAlchemyPricingScenarioReader
from app.modules.pricing.public.cash_schedule_contracts import RecordCashScheduleCommand
from app.modules.submission.application.calendar import SubmissionDeadlineCalendarPort
from app.modules.submission.application.evidence_service import (
    SubmissionEvidenceService,
    submission_evidence_handlers,
)
from app.modules.submission.application.notifications import SubmissionExportNotificationPort
from app.modules.submission.application.service import SubmissionPackageService, submission_handlers
from app.modules.submission.application.signature_service import (
    SubmissionSignatureReadService,
    SubmissionSignatureService,
    submission_signature_handlers,
)
from app.modules.submission.infrastructure.decision_gate_reader import (
    SqlAlchemySubmissionDecisionGateReader,
)
from app.modules.submission.infrastructure.ics_calendar import IcsSubmissionDeadlineCalendar
from app.modules.submission.infrastructure.signature_reader import (
    SqlAlchemySubmissionSignatureReader,
)
from app.modules.submission.infrastructure.smtp_notifications import (
    AioSmtpSubmissionExportNotifier,
)
from app.platform.events.dispatcher import CommandDispatcher, CommandHandler
from app.platform.observability.http import RequestObservabilityMiddleware
from app.platform.persistence.schema import EXPECTED_ALEMBIC_HEAD
from app.platform.security.audit import AuditedAuthorizationPolicy, SecurityAuditWriter
from app.platform.security.authorization import AuthorizationPolicy
from app.platform.security.continuity import ContinuityGovernanceService
from app.platform.security.headers import SecurityHeadersMiddleware
from app.platform.security.invitations import InvitationService
from app.platform.security.resource_sharing import ResourceSharingService
from app.platform.storage.object_storage import S3PrivateObjectStorage


def _decision_risk_requirement_link_repository(_session: object):
    return SqlAlchemyDecisionRiskRequirementLinkRepository()


@dataclass(frozen=True, slots=True)
class DceStagedObjectUploadTarget:
    """Internal facts required to authorize and stream one staged DCE object."""

    tenant_id: UUID
    consultation_id: UUID
    storage_key: str
    expected_byte_size: int
    state: str


@dataclass(frozen=True, slots=True)
class AppRuntime:
    """Technical dependencies shared by HTTP routes in the current slice."""

    session_factory: sessionmaker[Session]
    dispatcher: CommandDispatcher
    dce_upload_service: DceUploadService
    preparation_storage: GeneratedDocumentStorage
    submission_preparation_source_reader: PreparationSubmissionSourceReader
    company_registry: CompanyRegistryPort | None = None
    submission_export_notifier: SubmissionExportNotificationPort | None = None
    submission_deadline_calendar: SubmissionDeadlineCalendarPort | None = None
    public_notice_search: PublicNoticeSearchPort | None = None
    boamp_qualification_repository: BoampQualificationRepository | None = None

    @classmethod
    def create(
        cls,
        *,
        session_factory: sessionmaker[Session],
        dce_upload_service_factory: Callable[[CommandDispatcher], DceUploadService] | None = None,
    ) -> AppRuntime:
        preparation_storage = _build_preparation_storage()
        company_registry = _build_company_registry()
        submission_export_notifier = _build_submission_export_notifier()
        submission_deadline_calendar = _build_submission_deadline_calendar()
        public_notice_search = _build_public_notice_search()
        review_handlers = preparation_review_handlers(
            storage=preparation_storage,
            source_reader=SqlAlchemyPreparationResponsePlanSourceReader(
                capability_reader=SqlAlchemyCollaboratorCapabilityReader(session_factory)
            ),
            source_storage=LocalQuarantineStorageAdapter(
                root=Path(
                    os.getenv(
                        "SMART_AO_DCE_QUARANTINE_ROOT",
                        "/var/lib/smart_ao/dce-quarantine",
                    )
                )
            ),
        )
        preparation_transmission_handler = preparation_transmission_handlers(
            storage=preparation_storage,
            review_handler=review_handlers["CreateTechnicalResponseDraft"],
        )["CreatePreparationSnapshot"]
        submission_preparation_source_reader = PreparationSubmissionSourceReader(
            review_handler=review_handlers["CreateTechnicalResponseDraft"],
            transmission_handler=preparation_transmission_handler,
        )
        handlers: dict[str, CommandHandler] = {
            **enterprise_upload_handlers(),
            "ClaimDceStagedObjectUpload": ClaimDceStagedObjectUploadHandler(),
            "CreateConsultation": CreateConsultationHandler(),
            "CreateCase": BoampAwareCreateCaseHandler(
                repository_factory=SqlAlchemyCaseRepository,
                consultation_reader_factory=SqlAlchemyConsultationRepository,
            ),
            "LinkCaseDceVersion": LinkCaseDceVersionHandler(),
            "LinkCaseConsultation": LinkCaseConsultationHandler(),
            **regulatory_profile_handlers(),
            "RecordAnalysisAssessment": RecordAnalysisAssessmentHandler(),
            "RecordAnalysisDossier": RecordAnalysisDossierHandler(session_factory),
            **contract_baseline_handlers(),
            **contract_review_handlers(),
            **contract_query_receipt_handlers(),
            **contract_query_export_handlers(),
            **contract_query_export_transition_handlers(),
            **human_resumption_handlers(),
            **payment_cycle_handlers(),
            **closure_handlers(),
            RecordCashScheduleCommand.command_type: RecordCashScheduleHandler(),
            **post_reception_obligation_handlers(),
            **post_reception_obligation_transition_handlers(),
            **contract_execution_evidence_handlers(),
            **case_contract_change_handlers(storage=preparation_storage),
            **contract_instrument_version_handlers(),
            **contract_instrument_supersession_handlers(),
            **contract_execution_evidence_requalification_handlers(),
            **payment_cycle_review_handlers(),
            **payment_collection_rejection_review_handlers(),
            **payment_unknown_audit_owner_act_handlers(),
            "ExpireDceStagedObject": ExpireDceStagedObjectHandler(),
            "PrepareDceStaging": PrepareDceStagingHandler(),
            "RecordDceStagedObjectQuarantine": RecordDceStagedObjectQuarantineHandler(),
            "RecordDceStagedObjectScan": RecordDceStagedObjectScanHandler(),
            "RecordDceDocumentClassificationRun": RecordDceDocumentClassificationRunHandler(),
            "RecordDceDocumentExtraction": RecordDceDocumentExtractionHandler(),
            "RecordDceRcAnalysis": RecordDceRcAnalysisHandler(),
            "RecordCaseDceImpactRun": RecordCaseDceImpactRunHandler(),
            "RecordDceRequirementMaterializationRun": (
                RecordDceRequirementMaterializationRunHandler()
            ),
            "RecordDceRequirementConfirmation": RecordDceRequirementConfirmationHandler(),
            "GenerateNativeBuyerPrice": GenerateNativeBuyerPriceHandler(
                LocalQuarantineStorageAdapter(
                    root=Path(
                        os.getenv(
                            "SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"
                        )
                    )
                )
            ),
            "ReleaseNativeBuyerPrice": ReleaseNativeBuyerPriceHandler(),
            "ReleaseBuyerPrice": ReleaseBuyerPriceHandler(
                SqlAlchemyFinancialReportReader(session_factory)
            ),
            "SaveBuyerPriceDraft": SaveBuyerPriceDraftHandler(
                SqlAlchemyFinancialReportReader(session_factory)
            ),
            "CreateFinancialReportDraft": CreateFinancialReportDraftHandler(),
            "PublishFinancialReport": PublishFinancialReportHandler(),
            **financial_report_line_handlers(),
            **enterprise_capability_handlers(),
            **business_method_profile_handlers(),
            **enterprise_library_handlers(),
            "RejectDceStagedObjectUpload": RejectDceStagedObjectUploadHandler(),
            "RegisterDceVersion": RegisterDceVersionHandler(),
            **assignment_handlers(),
            **collaborator_work_task_handlers(),
            **collaborator_capability_handlers(),
            **collaborator_info_blocker_handlers(),
            **patron_assignment_handlers(),
            **preparation_handlers(
                storage=preparation_storage,
                dce_reader=SqlAlchemyPreparationDceReader(),
            ),
            **preparation_transmission_handlers(
                action_writer=PatronActionWriter(),
                storage=preparation_storage,
                review_handler=review_handlers["CreateTechnicalResponseDraft"],
            ),
            **patron_action_handlers(),
            **case_outcome_handlers(),
            **case_order_handlers(),
            **case_handover_handlers(storage=preparation_storage),
            **case_interview_handlers(),
            **case_teaching_applicability_handlers(),
            **partner_event_handlers(),
            **partner_offer_price_handlers(),
            **partner_offer_line_comparison_handlers(),
            **partner_offer_scope_review_handlers(),
            **patron_action_transition_handlers(),
            **decision_risk_handlers(
                repository_factory=lambda _session: SqlAlchemyDecisionRiskRepository(),
                action_writer=PatronActionWriter(),
            ),
            **decision_risk_requirement_link_handlers(
                repository_factory=_decision_risk_requirement_link_repository,
                action_writer=PatronActionWriter(),
            ),
            **decision_lifecycle_handlers(
                lifecycle_repository=SqlAlchemyDecisionLifecycleRepository(),
                repository_factory=lambda session: SqlAlchemyDecisionRepository(session),
                condition_repository=SqlAlchemyDecisionConditionRepository(),
            ),
            **decision_finalization_handlers(
                repository_factory=lambda session: SqlAlchemyDecisionRepository(session),
                verified_context_reader=SqlAlchemyDecisionVerifiedContextReader(),
                condition_repository=SqlAlchemyDecisionConditionRepository(),
            ),
            **pricing_scenario_handlers(),
            **pricing_scenario_transition_handlers(),
            **pricing_import_creation_handlers(),
            "RecordPricingPositionReview": RecordPricingPositionReviewHandler(),
            "RecordDatedCapacity": RecordDatedCapacityHandler(),
            "LinkDecisionConditionAssessment": LinkConditionAssessmentHandler(),
            **pricing_import_handlers(),
            **opportunity_watch_profile_handlers(),
            **review_handlers,
            **submission_handlers(
                decision_gate_reader=SqlAlchemySubmissionDecisionGateReader(),
                preparation_source_reader=submission_preparation_source_reader,
            ),
            **submission_evidence_handlers(),
            **submission_signature_handlers(),
        }
        dispatcher = CommandDispatcher(session_factory=session_factory, handlers=handlers)
        upload_service = (
            dce_upload_service_factory(dispatcher)
            if dce_upload_service_factory is not None
            else _default_dce_upload_service(dispatcher=dispatcher)
        )
        return cls(
            session_factory=session_factory,
            dispatcher=dispatcher,
            dce_upload_service=upload_service,
            preparation_storage=preparation_storage,
            submission_preparation_source_reader=submission_preparation_source_reader,
            company_registry=company_registry,
            submission_export_notifier=submission_export_notifier,
            submission_deadline_calendar=submission_deadline_calendar,
            public_notice_search=public_notice_search,
            boamp_qualification_repository=BoampQualificationRepository(),
        )

    def get_dce_staged_object_upload_target(
        self,
        *,
        storage_object_id: UUID,
    ) -> DceStagedObjectUploadTarget | None:
        """Return the private upload facts needed only after bearer resolution."""

        with self.session_factory() as session:
            record = session.scalar(
                sa.select(DceStagedObjectRecord).where(
                    DceStagedObjectRecord.id == storage_object_id
                )
            )
            if record is None:
                return None
            return DceStagedObjectUploadTarget(
                tenant_id=record.tenant_id,
                consultation_id=record.consultation_id,
                storage_key=record.storage_key,
                expected_byte_size=record.expected_byte_size,
                state=record.state,
            )

    def get_case_tenant_id(self, *, case_id: UUID) -> UUID | None:
        """Return only the Case owner tenant required before SEC-01 authorization."""

        with self.session_factory() as session:
            return session.scalar(sa.select(CaseRecord.tenant_id).where(CaseRecord.id == case_id))

    def get_case_analysis_summary(self, *, tenant_id: UUID, case_id: UUID):
        from app.modules.case.infrastructure.analysis_dossier_reader import read_analysis_dossier

        with self.session_factory() as session:
            session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
            return read_analysis_dossier(
                session, session_factory=self.session_factory, tenant_id=tenant_id, case_id=case_id
            )

    def get_case_analysis_dossier_history(
        self, *, tenant_id: UUID, case_id: UUID, before_revision: int | None = None
    ):
        from app.modules.case.infrastructure.analysis_dossier_reader import (
            read_analysis_dossier_history,
        )

        with self.session_factory() as session:
            return read_analysis_dossier_history(
                session, tenant_id=tenant_id, case_id=case_id, before_revision=before_revision
            )

    def get_case_dce_reading(
        self, *, tenant_id: UUID, case_id: UUID, source_requirement_id: UUID | None = None
    ):
        """Return the closed B projection scoped to one trusted tenant and Case."""

        with self.session_factory() as session:
            return SqlAlchemyCaseDceReadingReader(session).get(
                tenant_id=tenant_id,
                case_id=case_id,
                source_requirement_id=source_requirement_id,
            )

    def get_case_resolution_index(
        self, *, tenant_id: UUID, case_id: UUID, membership_id: UUID | None
    ):
        """Return the closed partial « À résoudre » index for one Case."""

        with self.session_factory() as session:
            return SqlAlchemyCaseResolutionReader(
                session,
                contract_risk_reader=SqlAlchemyDceContractRiskSignalReader(self.session_factory),
                contradiction_reader=SqlAlchemyDecisionCctpPricingContradictionReader(
                    self.session_factory
                ),
                unknown_reader=SqlAlchemyBoampCaseUnknownReader(self.session_factory),
            ).get(
                tenant_id=tenant_id,
                case_id=case_id,
                membership_id=membership_id,
            )

    def get_assigned_case_candidates(self, *, tenant_id: UUID):
        """Return closed same-tenant candidates for the audited ReBAC route."""

        with self.session_factory() as session:
            return SqlAlchemyAssignedCaseReader(session).list(tenant_id=tenant_id)

    def run_case_dce_impact(
        self,
        *,
        tenant_id: UUID,
        case_id: UUID,
        predecessor_dce_version_id: UUID,
        successor_dce_version_id: UUID,
    ):
        """Run the internal SYSTEM impact preparation for one Case rectification."""

        return CaseDceImpactService(
            session_factory=self.session_factory,
            dispatcher=self.dispatcher,
        ).run(
            tenant_id=tenant_id,
            case_id=case_id,
            predecessor_dce_version_id=predecessor_dce_version_id,
            successor_dce_version_id=successor_dce_version_id,
        )

    def get_dce_version_tenant_id(self, *, dce_version_id: UUID) -> UUID | None:
        """Return only the owning tenant needed to authorize a DceVersion read."""

        with self.session_factory() as session:
            statement = sa.select(DceVersionRecord.tenant_id).where(
                DceVersionRecord.id == dce_version_id
            )
            return session.scalar(statement)

    def get_dce_version_metadata(
        self,
        *,
        tenant_id: UUID,
        dce_version_id: UUID,
    ) -> DceVersionRecord | None:
        """Return the tenant-filtered root whose approved fields form DCE-READ-01."""

        with self.session_factory() as session:
            statement = sa.select(DceVersionRecord).where(
                DceVersionRecord.tenant_id == tenant_id,
                DceVersionRecord.id == dce_version_id,
            )
            return session.scalar(statement)

    def get_dce_document_inventory(
        self,
        *,
        tenant_id: UUID,
        dce_version_id: UUID,
    ) -> list[tuple[DceDocumentRecord, DceDocumentExtractionRecord | None]]:
        """Return admitted originals with the latest deterministic reading attempt."""

        with self.session_factory() as session:
            latest_extraction_id = (
                sa.select(DceDocumentExtractionRecord.id)
                .where(
                    DceDocumentExtractionRecord.tenant_id == tenant_id,
                    DceDocumentExtractionRecord.dce_document_id == DceDocumentRecord.id,
                )
                .order_by(
                    DceDocumentExtractionRecord.created_at.desc(),
                    DceDocumentExtractionRecord.id.desc(),
                )
                .limit(1)
                .correlate(DceDocumentRecord)
                .scalar_subquery()
            )
            statement = (
                sa.select(DceDocumentRecord, DceDocumentExtractionRecord)
                .outerjoin(
                    DceDocumentExtractionRecord,
                    sa.and_(
                        DceDocumentExtractionRecord.tenant_id == tenant_id,
                        DceDocumentExtractionRecord.id == latest_extraction_id,
                    ),
                )
                .where(
                    DceDocumentRecord.tenant_id == tenant_id,
                    DceDocumentRecord.dce_version_id == dce_version_id,
                )
                .order_by(DceDocumentRecord.original_filename, DceDocumentRecord.id)
            )
            return list(session.execute(statement).all())

    def get_consultation_tenant_id(self, *, consultation_id: UUID) -> UUID | None:
        """Return only the owner tenant needed to authorize a requested Consultation."""

        with self.session_factory() as session:
            statement = sa.select(ConsultationRecord.tenant_id).where(
                ConsultationRecord.id == consultation_id
            )
            return session.scalar(statement)

    def list_unlinked_consultations(
        self, *, tenant_id: UUID, actor_id: UUID
    ) -> list[dict[str, object]]:
        from app.modules.dce.infrastructure.models.consultation import ConsultationRecord

        with self.session_factory() as session:
            linked = (
                sa.select(CaseRecord.id)
                .where(
                    CaseRecord.tenant_id == tenant_id,
                    CaseRecord.consultation_id == ConsultationRecord.id,
                )
                .exists()
            )
            rows = session.scalars(
                sa.select(ConsultationRecord)
                .where(
                    ConsultationRecord.tenant_id == tenant_id,
                    ConsultationRecord.created_by_actor_id == actor_id,
                    ConsultationRecord.lifecycle == "OPEN",
                    ~linked,
                )
                .order_by(ConsultationRecord.created_at.desc(), ConsultationRecord.id)
                .limit(50)
            ).all()
            return [
                {
                    key: getattr(row, key)
                    for key in (
                        "id",
                        "aggregate_revision",
                        "buyer_legal_name",
                        "object_label",
                        "external_reference",
                        "source_reference",
                        "source_received_at",
                    )
                }
                for row in rows
            ]

    def get_consultation_projection(
        self,
        *,
        tenant_id: UUID | str,
        consultation_id: UUID | str,
    ) -> ConsultationProjection | None:
        with self.session_factory() as session:
            return SqlAlchemyConsultationProjectionReader(session).get(
                tenant_id=tenant_id,
                consultation_id=consultation_id,
            )


_ALLOWED_DCE_MEDIA_TYPES = frozenset(
    {
        "application/pdf",
        "application/msword",
        "application/vnd.ms-excel",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        "application/vnd.oasis.opendocument.text",
        "application/vnd.oasis.opendocument.spreadsheet",
        "application/zip",
        "image/jpeg",
        "image/png",
        "image/tiff",
    }
)


def _default_dce_upload_service(*, dispatcher: CommandDispatcher) -> DceUploadService:
    storage = LocalQuarantineStorageAdapter(
        root=Path(os.getenv("SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"))
    )
    return DceUploadService(
        dispatcher=dispatcher,
        storage=storage,
        inspector=PythonMagicContentInspectionAdapter(storage=storage),
        scanner=ClamdTcpMalwareScanAdapter(
            storage=storage,
            host=os.getenv("SMART_AO_CLAMD_HOST", "clamav"),
            port=int(os.getenv("SMART_AO_CLAMD_PORT", "3310")),
            timeout_seconds=float(os.getenv("SMART_AO_CLAMD_TIMEOUT_SECONDS", "30")),
        ),
        allowed_media_types=_ALLOWED_DCE_MEDIA_TYPES,
        max_bytes=int(os.getenv("SMART_AO_DCE_MAX_BYTES", "150000000")),
    )


def _default_case_contract_change_evidence_upload_service(
    *, session_factory: sessionmaker[Session], policy
) -> CaseContractChangeEvidenceUploadService:
    storage = LocalQuarantineStorageAdapter(
        root=Path(os.getenv("SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"))
    )
    return CaseContractChangeEvidenceUploadService(
        repository=SqlAlchemyCaseContractChangeEvidenceRepository(session_factory=session_factory),
        policy=policy,
        storage=storage,
        inspector=PythonMagicContentInspectionAdapter(storage=storage),
        scanner=ClamdTcpMalwareScanAdapter(
            storage=storage,
            host=os.getenv("SMART_AO_CLAMD_HOST", "clamav"),
            port=int(os.getenv("SMART_AO_CLAMD_PORT", "3310")),
            timeout_seconds=float(os.getenv("SMART_AO_CLAMD_TIMEOUT_SECONDS", "30")),
        ),
        max_bytes=int(os.getenv("SMART_AO_C5_EVIDENCE_MAX_BYTES", str(MAX_EVIDENCE_BYTES))),
    )


def _default_enterprise_private_upload_service(
    *, session_factory: sessionmaker[Session], dispatcher: CommandDispatcher, policy
) -> EnterprisePrivateUploadService:
    storage = LocalQuarantineStorageAdapter(
        root=Path(os.getenv("SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"))
    )
    return EnterprisePrivateUploadService(
        session_factory=session_factory,
        dispatcher=dispatcher,
        policy=policy,
        storage=storage,
        inspector=PythonMagicContentInspectionAdapter(storage=storage),
        scanner=ClamdTcpMalwareScanAdapter(
            storage=storage,
            host=os.getenv("SMART_AO_CLAMD_HOST", "clamav"),
            port=int(os.getenv("SMART_AO_CLAMD_PORT", "3310")),
            timeout_seconds=float(os.getenv("SMART_AO_CLAMD_TIMEOUT_SECONDS", "30")),
        ),
        allowed_media_types=_ALLOWED_DCE_MEDIA_TYPES,
    )


def _build_company_registry() -> CompanyRegistryPort | None:
    if os.getenv("SMART_AO_INSEE_ENABLED", "0") != "1":
        return None
    token = os.getenv("SMART_AO_INSEE_API_TOKEN", "").strip()
    if not token:
        raise RuntimeError("SMART_AO_INSEE_API_TOKEN is required when INSEE is enabled")
    return InseeSireneRegistry(
        token=token,
        base_url=os.getenv("SMART_AO_INSEE_BASE_URL", "https://api.insee.fr/api-sirene/3.11"),
        timeout_seconds=float(os.getenv("SMART_AO_INSEE_TIMEOUT_SECONDS", "5")),
    )


def _build_submission_export_notifier() -> SubmissionExportNotificationPort | None:
    if os.getenv("SMART_AO_SMTP_ENABLED", "0") != "1":
        return None
    hostname = os.getenv("SMART_AO_SMTP_HOST", "").strip()
    sender = os.getenv("SMART_AO_SMTP_FROM", "").strip()
    if not hostname:
        raise RuntimeError("SMART_AO_SMTP_HOST is required when SMTP is enabled")
    if not sender:
        raise RuntimeError("SMART_AO_SMTP_FROM is required when SMTP is enabled")
    username = os.getenv("SMART_AO_SMTP_USERNAME") or None
    password = os.getenv("SMART_AO_SMTP_PASSWORD") or None
    start_tls_value = os.getenv("SMART_AO_SMTP_START_TLS", "")
    return AioSmtpSubmissionExportNotifier(
        hostname=hostname,
        port=int(os.getenv("SMART_AO_SMTP_PORT", "587")),
        sender=sender,
        username=username,
        password=password,
        use_tls=os.getenv("SMART_AO_SMTP_USE_TLS", "0") == "1",
        start_tls=(start_tls_value == "1") if start_tls_value else None,
        timeout_seconds=float(os.getenv("SMART_AO_SMTP_TIMEOUT_SECONDS", "10")),
    )


def _build_submission_deadline_calendar() -> SubmissionDeadlineCalendarPort | None:
    if os.getenv("SMART_AO_CALENDAR_ENABLED", "0") != "1":
        return None
    return IcsSubmissionDeadlineCalendar()


def _build_public_notice_search() -> PublicNoticeSearchPort | None:
    if os.getenv("SMART_AO_BOAMP_ENABLED", "0") != "1":
        return None
    return BoampReadOnlySearch(
        base_url=os.getenv(
            "SMART_AO_BOAMP_BASE_URL",
            "https://www.boamp.fr/api/explore/v2.1/catalog/datasets/boamp/records",
        ),
        timeout_seconds=float(os.getenv("SMART_AO_BOAMP_TIMEOUT_SECONDS", "5")),
    )


def _build_preparation_storage() -> GeneratedDocumentStorage:
    if os.getenv("SMART_AO_OBJECT_STORAGE_ENABLED", "0") != "1":
        return LocalGeneratedDocumentStorage(
            root=Path(os.getenv("SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"))
        )
    bucket = os.getenv("SMART_AO_OBJECT_STORAGE_BUCKET", "").strip()
    if not bucket:
        raise RuntimeError(
            "SMART_AO_OBJECT_STORAGE_BUCKET is required when object storage is enabled"
        )
    return S3PrivateObjectStorage(
        bucket=bucket,
        endpoint_url=os.getenv("SMART_AO_OBJECT_STORAGE_ENDPOINT_URL") or None,
        region_name=os.getenv("SMART_AO_OBJECT_STORAGE_REGION") or None,
        server_side_encryption=os.getenv("SMART_AO_OBJECT_STORAGE_SSE", "AES256") or None,
    )


def create_app(
    *,
    runtime: AppRuntime | None = None,
    authentication_runtime: AuthenticationHttpRuntime | None = None,
    knowledge_service: KnowledgeRetrievalService | None = None,
    public_notice_search: PublicNoticeSearchPort | None = None,
    company_registry: CompanyRegistryPort | None = None,
    expose_api_docs: bool = True,
) -> FastAPI:
    app = FastAPI(
        title="SMART_AO V8",
        version="0.1.0",
        description="SaaS BTP d'analyse DCE et de décision d'appel d'offres.",
        openapi_url="/openapi.json" if expose_api_docs else None,
        docs_url="/docs" if expose_api_docs else None,
        redoc_url="/redoc" if expose_api_docs else None,
    )
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(RequestObservabilityMiddleware)
    app.include_router(build_observability_router())

    @app.get("/healthz", tags=["system"])
    def healthcheck() -> dict[str, str]:
        return {"status": "ok", "service": "smart-ao-v8"}

    @app.get("/healthz/live", tags=["system"])
    def liveness() -> dict[str, object]:
        return {"status": "ok", "service": "smart-ao-v8", "checks": {"process": "ok"}}

    @app.get("/healthz/ready", tags=["system"])
    def readiness() -> JSONResponse:
        checks: dict[str, str] = {
            "database": "unknown",
            "schema": "unknown",
            "clamav": "unknown",
        }
        if runtime is None:
            return JSONResponse(
                status_code=503,
                content={"status": "not_ready", "service": "smart-ao-v8", "checks": checks},
            )
        try:
            with runtime.session_factory() as session:
                session.execute(sa.text("SELECT 1"))
            checks["database"] = "ok"
        except sa.exc.SQLAlchemyError:
            checks["database"] = "failed"

        if checks["database"] == "ok":
            try:
                with runtime.session_factory() as session:
                    schema_head = session.scalar(sa.text("SELECT version_num FROM alembic_version"))
                checks["schema"] = "ok" if schema_head == EXPECTED_ALEMBIC_HEAD else "failed"
            except sa.exc.SQLAlchemyError:
                checks["schema"] = "failed"
        try:
            with socket.create_connection(
                (
                    os.getenv("SMART_AO_CLAMD_HOST", "clamav"),
                    int(os.getenv("SMART_AO_CLAMD_PORT", "3310")),
                ),
                timeout=float(os.getenv("SMART_AO_CLAMD_TIMEOUT_SECONDS", "3")),
            ):
                pass
            checks["clamav"] = "ok"
        except (OSError, ValueError):
            checks["clamav"] = "failed"
        ready = all(value == "ok" for value in checks.values())
        return JSONResponse(
            status_code=200 if ready else 503,
            content={
                "status": "ok" if ready else "not_ready",
                "service": "smart-ao-v8",
                "checks": checks,
            },
        )

    if authentication_runtime is not None:
        app.include_router(build_authentication_router(runtime=authentication_runtime))
    if runtime is not None and authentication_runtime is not None:
        security_policy = AuditedAuthorizationPolicy(
            policy=AuthorizationPolicy(),
            session_factory=runtime.session_factory,
            writer=SecurityAuditWriter(),
        )
        security_runtime = ConsultationSecurityRuntime(
            context_resolver=authentication_runtime.context_resolver,
            policy=security_policy,
        )
        requirement_confirmation_service = DceRequirementConfirmationService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        assignment_interaction_service = AssignmentInteractionService(
            reader=SqlAlchemyAssignmentManagementReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        collaborator_work_task_service = CollaboratorWorkTaskService(
            reader=SqlAlchemyCollaboratorWorkTaskReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        collaborator_info_blocker_service = CollaboratorInfoBlockerService(
            reader=SqlAlchemyCollaboratorInfoBlockerReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        collaborator_capability_service = CollaboratorCapabilityAssessmentService(
            reader=SqlAlchemyCollaboratorCapabilityReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        preparation_service = PreparationService(
            entry_reader=SqlAlchemyPreparationDceReader(),
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
            storage=runtime.preparation_storage,
        )
        preparation_review_service = PreparationReviewService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
            storage=runtime.preparation_storage,
        )
        preparation_transmission_service = PreparationTransmissionService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_action_service = PatronActionService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        case_outcome_service = CaseOutcomeService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        case_order_service = CaseOrderService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        case_handover_service = CaseHandoverService(
            dispatcher=runtime.dispatcher,
            reader=SqlAlchemyCaseHandoverReader(
                runtime.session_factory, storage=runtime.preparation_storage
            ),
            policy=security_policy,
            storage=runtime.preparation_storage,
        )
        case_interview_service = CaseInterviewService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        case_teaching_applicability_service = CaseTeachingApplicabilityService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        case_partner_service = CasePartnerService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        regulatory_profile_service = RegulatoryProfileService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        regulatory_profile_read_service = RegulatoryProfileReadService(
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        contract_baseline_impact_read_service = ContractBaselineImpactReadService(
            session_factory=runtime.session_factory, policy=security_policy
        )
        contract_baseline_impact_write_service = ContractBaselineImpactWriteService(
            dispatcher=runtime.dispatcher, policy=security_policy
        )
        contract_query_receipt_read_service = ContractQueryReceiptReadService(
            session_factory=runtime.session_factory, policy=security_policy
        )
        contract_query_export_read_service = ContractQueryExportReadService(
            session_factory=runtime.session_factory, policy=security_policy
        )
        contract_query_export_audit_read_service = ContractQueryExportAuditReadService(
            session_factory=runtime.session_factory, policy=security_policy
        )
        export_verification_owner_act_handler_service = ExportVerificationOwnerActReadService(
            session_factory=runtime.session_factory
        )
        export_verification_timeline_handler_service = ExportVerificationTimelineReadService(
            session_factory=runtime.session_factory
        )
        export_operational_handoff_handler_service = ExportOperationalHandoffReadService(
            session_factory=runtime.session_factory
        )
        human_resumption_read_service = HumanResumptionReadService(
            session_factory=runtime.session_factory
        )
        human_resumption_timeline_read_service = HumanResumptionTimelineReadService(
            session_factory=runtime.session_factory
        )
        unknown_audit_provenance_handler_service = UnknownAuditProvenanceReadService(
            session_factory=runtime.session_factory
        )
        final_unknown_audit_handler_service = FinalUnknownAuditReadService(
            session_factory=runtime.session_factory
        )
        payment_cycle_handler_service = PaymentCycleReadService(
            session_factory=runtime.session_factory
        )
        case_closure_service = CaseClosureService(
            reader=SqlAlchemyCaseClosureReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        payment_cycle_write_service = PaymentCycleWriteService(
            dispatcher=runtime.dispatcher, policy=security_policy
        )
        payment_cycle_review_read_service = PaymentCycleReviewReadService(
            session_factory=runtime.session_factory
        )
        consolidated_export_resumption_handler_service = ConsolidatedExportResumptionReadService(
            session_factory=runtime.session_factory
        )
        contract_proof_review_read_service = ContractProofReviewReadService(
            session_factory=runtime.session_factory, policy=security_policy
        )
        patron_action_transition_service = PatronActionTransitionService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_decision_dossier_service = PatronDecisionDossierService(
            reader=SqlAlchemyDecisionDossierReader(runtime.session_factory),
            policy=security_policy,
        )
        patron_decision_risk_service = PatronDecisionRiskService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_decision_risk_treatment_service = PatronDecisionRiskTreatmentService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_decision_risk_read_service = PatronDecisionRiskReadService(
            session_factory=runtime.session_factory,
            reader=SqlAlchemyDecisionRiskRepository(),
            policy=security_policy,
        )
        patron_decision_risk_requirement_service = PatronDecisionRiskRequirementService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        decision_risk_requirement_reader = SqlAlchemyDecisionRiskRequirementReader(
            runtime.session_factory
        )
        decision_cctp_pricing_crossing_reader = SqlAlchemyDecisionCctpPricingCrossingReader(
            runtime.session_factory
        )
        decision_document_contradiction_reader = SqlAlchemyDecisionCctpPricingContradictionReader(
            runtime.session_factory
        )
        patron_decision_risk_requirement_read_service = PatronDecisionRiskRequirementReadService(
            reader=decision_risk_requirement_reader,
            pricing_reader=decision_risk_requirement_reader,
            crossing_reader=decision_cctp_pricing_crossing_reader,
            contradiction_reader=decision_document_contradiction_reader,
            policy=security_policy,
        )
        patron_decision_finalization_service = PatronDecisionFinalizationService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_decision_lifecycle_service = PatronDecisionLifecycleService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        pricing_scenario_service = PricingScenarioService(
            reader=SqlAlchemyPricingScenarioReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        pricing_scenario_transition_service = PricingScenarioTransitionService(
            reader=SqlAlchemyPricingScenarioReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        partner_offer_price_service = PartnerOfferPriceService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        partner_offer_line_comparison_service = PartnerOfferLineComparisonService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        partner_offer_scope_review_service = PartnerOfferScopeReviewService(
            dispatcher=runtime.dispatcher,
            session_factory=runtime.session_factory,
            policy=security_policy,
        )
        pricing_file_security = LibmagicClamdPricingFileSecurity(
            host=os.getenv("SMART_AO_CLAMD_HOST", "clamav"),
            port=int(os.getenv("SMART_AO_CLAMD_PORT", "3310")),
            timeout_seconds=float(os.getenv("SMART_AO_CLAMD_TIMEOUT_SECONDS", "30")),
        )
        pricing_import_preview_service = PricingImportPreviewService(policy=security_policy)
        pricing_import_creation_service = PricingImportCreationService(
            case_reader=SqlAlchemyCaseExistenceReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        pricing_import_read_service = PricingImportReadService(
            reader=SqlAlchemyImportPreviewReader(runtime.session_factory),
            policy=security_policy,
        )
        pricing_position_service = PricingPositionService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        dated_capacity_service = DatedCapacityService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        commitment_card_service = CommitmentCardService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        pricing_import_service = PricingImportService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        opportunity_watch_profile_service = PatronWatchProfileService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        assignment_history_service = AssignmentHistoryService(
            session_factory=runtime.session_factory,
            reader_factory=SqlAlchemyAssignmentHistoryReader,
            policy=security_policy,
        )
        patron_assignment_management_service = PatronAssignmentManagementService(
            reader=SqlAlchemyAssignmentManagementReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        membership_mutation_service = MembershipMutationService(
            patron_assignments=patron_assignment_management_service,
            collaborator_assignments=assignment_interaction_service,
        )
        patron_assignment_cockpit_service = PatronAssignmentCockpitService(
            session_factory=runtime.session_factory,
            reader_factory=SqlAlchemyPatronAssignmentCockpitReader,
            policy=security_policy,
        )
        patron_financial_report_service = PatronFinancialReportService(
            reader=SqlAlchemyFinancialReportReader(runtime.session_factory),
            policy=security_policy,
        )
        patron_buyer_price_draft_service = PatronBuyerPriceDraftService(
            native_reader=SqlAlchemyNativeBuyerPriceReader(
                runtime.session_factory,
                LocalQuarantineStorageAdapter(
                    root=Path(
                        os.getenv(
                            "SMART_AO_DCE_QUARANTINE_ROOT", "/var/lib/smart_ao/dce-quarantine"
                        )
                    )
                ),
            ),
            reader=SqlAlchemyBuyerPriceDraftReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_financial_report_line_service = PatronFinancialReportLineService(
            reader=SqlAlchemyFinancialReportSnapshotReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_financial_report_draft_creation_service = PatronFinancialReportDraftCreationService(
            reader=SqlAlchemyFinancialDraftCaseReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        patron_financial_report_publication_service = PatronFinancialReportPublicationService(
            reader=SqlAlchemyFinancialReportSnapshotReader(runtime.session_factory),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        enterprise_library_service = EnterpriseLibraryService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
            reader=SqlAlchemyEnterpriseLibraryReader(runtime.session_factory),
        )
        enterprise_capability_service = EnterpriseCapabilityService(
            session_factory=runtime.session_factory,
            capability_context_reader=SqlAlchemyEnterpriseCapabilityContextReader(
                runtime.session_factory
            ),
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        business_method_profile_service = BusinessMethodProfileService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        enterprise_upload_service = _default_enterprise_private_upload_service(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
        )
        submission_evidence_service = SubmissionEvidenceService(
            dispatcher=runtime.dispatcher,
            policy=security_policy,
            session_factory=runtime.session_factory,
        )
        signature_provider = os.getenv("SMART_AO_SIGNATURE_PROVIDER", "").strip()
        signature_callback_secret = os.getenv("SMART_AO_SIGNATURE_CALLBACK_SECRET", "")
        submission_signature_service = None
        submission_signature_read_service = None
        if signature_provider and signature_callback_secret:
            submission_signature_service = SubmissionSignatureService(
                dispatcher=runtime.dispatcher,
                policy=security_policy,
                provider=signature_provider,
            )
            submission_signature_read_service = SubmissionSignatureReadService(
                reader=SqlAlchemySubmissionSignatureReader(
                    session_factory=runtime.session_factory,
                ),
                policy=security_policy,
            )
        submission_package_service = SubmissionPackageService(
            session_factory=runtime.session_factory,
            dispatcher=runtime.dispatcher,
            policy=security_policy,
            storage=runtime.preparation_storage,
            decision_gate_reader=SqlAlchemySubmissionDecisionGateReader(),
            preparation_source_reader=runtime.submission_preparation_source_reader,
        )
        app.include_router(
            build_case_dce_reading_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_case_dce_applicability_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_case_resolution_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_dce_contract_risk_router(
                service=PatronDceContractRiskReadService(
                    reader=SqlAlchemyDceContractRiskSignalReader(runtime.session_factory),
                    policy=security_policy,
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_regulatory_profile_router(
                service=regulatory_profile_service,
                read_service=regulatory_profile_read_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_contract_baseline_impact_router(
                service=contract_baseline_impact_read_service,
                write_service=contract_baseline_impact_write_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_contract_query_receipt_router(
                service=contract_query_receipt_read_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_contract_query_export_router(
                service=contract_query_export_read_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_contract_query_export_audit_router(
                service=contract_query_export_audit_read_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_export_verification_owner_act_router(
                service=export_verification_owner_act_handler_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_export_verification_timeline_router(
                service=export_verification_timeline_handler_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_export_operational_handoff_router(
                service=export_operational_handoff_handler_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_human_resumption_router(
                service=human_resumption_read_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_human_resumption_timeline_router(
                service=human_resumption_timeline_read_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_unknown_audit_provenance_router(
                service=unknown_audit_provenance_handler_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_final_unknown_audit_router(
                service=final_unknown_audit_handler_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_cash_schedule_router(
                service=CaseClosureService(
                    reader=SqlAlchemyCashScheduleReader(runtime.session_factory),
                    dispatcher=runtime.dispatcher,
                    policy=security_policy,
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_case_closure_router(
                service=case_closure_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_cycle_router(
                service=payment_cycle_handler_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_post_reception_obligations_router(
                dispatcher=runtime.dispatcher,
                service=PostReceptionObligationReadService(session_factory=runtime.session_factory),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_contract_execution_evidence_router(
                dispatcher=runtime.dispatcher,
                service=ContractExecutionEvidenceReadService(
                    session_factory=runtime.session_factory
                ),
                instrument_version_service=ContractInstrumentVersionReadService(
                    session_factory=runtime.session_factory
                ),
                supersession_service=ContractInstrumentSupersessionReadService(
                    session_factory=runtime.session_factory
                ),
                requalification_service=ContractExecutionEvidenceRequalificationReadService(
                    session_factory=runtime.session_factory
                ),
                timeline_service=ContractExecutionEvidenceTimelineReadService(
                    session_factory=runtime.session_factory
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_case_contract_change_router(
                service=CaseContractChangeService(
                    dispatcher=runtime.dispatcher,
                    reader=SqlAlchemyCaseContractChangeReader(
                        runtime.session_factory, storage=runtime.preparation_storage
                    ),
                    policy=security_policy,
                ),
                evidence_upload_service=_default_case_contract_change_evidence_upload_service(
                    session_factory=runtime.session_factory,
                    policy=security_policy,
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_operational_case_contract_change_router(
                service=CaseContractChangeService(
                    dispatcher=runtime.dispatcher,
                    reader=SqlAlchemyCaseContractChangeReader(
                        runtime.session_factory, storage=runtime.preparation_storage
                    ),
                    policy=security_policy,
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_payment_collection_rejection_review_router(
                dispatcher=runtime.dispatcher,
                service=PaymentCollectionRejectionReviewReadService(
                    session_factory=runtime.session_factory
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_payment_unknown_audit_router(
                service=payment_cycle_handler_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_unknown_audit_owner_act_router(
                dispatcher=runtime.dispatcher, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_unknown_audit_owner_act_read_router(
                service=PaymentUnknownAuditOwnerActReadService(
                    session_factory=runtime.session_factory
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_payment_cycle_timeline_router(
                service=payment_cycle_handler_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_cycle_review_router(
                dispatcher=runtime.dispatcher, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_cycle_write_router(
                service=payment_cycle_write_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_cycle_qualification_write_router(
                service=payment_cycle_write_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_payment_cycle_review_read_router(
                service=payment_cycle_review_read_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_consolidated_export_resumption_router(
                service=consolidated_export_resumption_handler_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_contract_proof_review_router(
                service=contract_proof_review_read_service, security_runtime=security_runtime
            )
        )
        if knowledge_service is not None:
            app.include_router(
                build_knowledge_router(
                    service=knowledge_service,
                    runtime=runtime,
                    security_runtime=security_runtime,
                )
            )
        if public_notice_search is not None:
            app.include_router(
                build_market_watch_router(
                    service=PublicNoticeSearchService(search_port=public_notice_search),
                    security_runtime=security_runtime,
                )
            )
        app.include_router(
            build_patron_opportunity_watch_profile_router(
                service=opportunity_watch_profile_service,
                security_runtime=security_runtime,
            )
        )
        if runtime.boamp_qualification_repository is not None:
            app.include_router(
                build_patron_boamp_opportunity_router(
                    runtime=runtime,
                    security_runtime=security_runtime,
                    case_creation_service=BoampCaseCreationService(
                        session_factory=runtime.session_factory,
                        dispatcher=runtime.dispatcher,
                    ),
                    source_search=runtime.public_notice_search,
                )
            )
        if company_registry is not None:
            app.include_router(
                build_patron_enterprise_registry_router(
                    service=EnterpriseRegistryLookupService(registry=company_registry),
                    security_runtime=security_runtime,
                )
            )
        app.include_router(
            build_case_creation_router(
                dispatcher=runtime.dispatcher,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_invitation_router(
                service=InvitationService(
                    session_factory=runtime.session_factory,
                    policy=security_policy,
                ),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_shared_resource_router(
                service=ResourceSharingService(session_factory=runtime.session_factory),
            )
        )
        app.include_router(
            build_continuity_router(
                service=ContinuityGovernanceService(session_factory=runtime.session_factory),
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_assigned_case_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_case_partner_router(
                service=case_partner_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_consultation_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_dce_staging_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_dce_version_router(
                runtime=runtime,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_dce_requirement_confirmation_router(
                service=requirement_confirmation_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_assignment_interaction_router(
                service=membership_mutation_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_collaborator_work_task_router(
                service=collaborator_work_task_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_collaborator_info_blocker_router(
                service=collaborator_info_blocker_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_collaborator_capability_router(
                service=collaborator_capability_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_preparation_router(
                service=preparation_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_preparation_review_router(
                service=preparation_review_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_preparation_transmission_router(
                service=preparation_transmission_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_action_router(
                service=patron_action_service,
                transition_service=patron_action_transition_service,
                outcome_service=case_outcome_service,
                order_service=case_order_service,
                interview_service=case_interview_service,
                teaching_applicability_service=case_teaching_applicability_service,
                security_runtime=security_runtime,
            )
        )
        handover_routers = build_case_handover_routers(
            service=case_handover_service, security_runtime=security_runtime
        )
        for router in handover_routers:
            app.include_router(router)
        app.include_router(
            build_case_analysis_summary_router(runtime=runtime, security_runtime=security_runtime)
        )
        app.include_router(
            build_patron_decision_router(
                service=patron_decision_dossier_service,
                risk_service=patron_decision_risk_service,
                risk_treatment_service=patron_decision_risk_treatment_service,
                risk_read_service=patron_decision_risk_read_service,
                risk_requirement_service=patron_decision_risk_requirement_service,
                risk_requirement_read_service=patron_decision_risk_requirement_read_service,
                finalization_service=patron_decision_finalization_service,
                lifecycle_service=patron_decision_lifecycle_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_pricing_router(
                service=pricing_scenario_service,
                transition_service=pricing_scenario_transition_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_partner_offer_prices_router(
                service=partner_offer_price_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_partner_offer_line_comparisons_router(
                service=partner_offer_line_comparison_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_partner_offer_scope_reviews_router(
                service=partner_offer_scope_review_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_pricing_positions_router(
                service=pricing_position_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_capacity_router(
                service=dated_capacity_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_commitment_card_router(
                service=commitment_card_service, security_runtime=security_runtime
            )
        )
        app.include_router(
            build_patron_pricing_import_router(
                service=pricing_import_preview_service,
                commit_service=pricing_import_service,
                creation_service=pricing_import_creation_service,
                read_service=pricing_import_read_service,
                file_security=pricing_file_security,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_assignment_history_router(
                service=assignment_history_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_assignment_management_router(
                service=membership_mutation_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_assignment_cockpit_router(
                service=patron_assignment_cockpit_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_financial_report_router(
                service=patron_financial_report_service,
                price_draft_service=patron_buyer_price_draft_service,
                line_service=patron_financial_report_line_service,
                draft_creation_service=patron_financial_report_draft_creation_service,
                publication_service=patron_financial_report_publication_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_submission_router(
                service=submission_package_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_submission_evidence_router(
                service=submission_evidence_service,
                security_runtime=security_runtime,
            )
        )
        if (
            submission_signature_service is not None
            and submission_signature_read_service is not None
        ):
            app.include_router(
                build_patron_submission_signature_router(
                    service=submission_signature_service,
                    read_service=submission_signature_read_service,
                    security_runtime=security_runtime,
                    callback_secret=signature_callback_secret,
                )
            )
        app.include_router(
            build_patron_enterprise_library_router(
                service=enterprise_library_service,
                upload_service=enterprise_upload_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_enterprise_capability_router(
                service=enterprise_capability_service,
                security_runtime=security_runtime,
            )
        )
        app.include_router(
            build_patron_business_method_profile_router(
                service=business_method_profile_service,
                security_runtime=security_runtime,
            )
        )
    return app


app = create_app()
