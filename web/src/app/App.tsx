import type {NativeGenerationIntents} from "../features/draft/nativePriceTypes";
import { PreparationOpeningPanel } from "../features/wizard/PreparationOpeningPanel";
import { useOwnedState } from "../shared/useOwnedState";
import { TeamAccessPanel } from "../features/auth/TeamAccessPanel";
import { InvitationAcceptancePanel } from "../features/auth/InvitationAcceptancePanel";
import { ConsultationOpeningPanel } from "../features/dce/ConsultationOpeningPanel";
import {CashSchedulePanel} from "../features/pricing/CashSchedulePanel";
import type {CashPendingStore} from "../features/pricing/cashScheduleTypes";
import type {BuyerPriceReleaseIntents} from "../features/draft/buyerPriceTypes";
import {BuyerDocxIntentStore} from "../features/wizard/BuyerDocxIntentStore";
import {CaseClosurePanel} from "../features/decision/CaseClosurePanel";
import type {ClosurePendingStore} from "../features/decision/closureTypes";
import {ChangeIntentStore} from "../features/decision/ChangeIntentStore";
import {AnalysisDossierPendingStore} from "../features/dce/analysisDossierPending";
import {AnalysisAssessmentPendingStore} from "../features/dce/analysisAssessmentPending";
import { CapabilityCandidatesPanel } from "../features/cases/CapabilityCandidatesPanel";
import { useCapabilityCandidates } from "../features/cases/useCapabilityCandidates";
import { CapabilityAssessmentsPanel } from "../features/cases/CapabilityAssessmentsPanel";
import { useCapabilityAssessments } from "../features/cases/useCapabilityAssessments";
import { useCapabilityProposal } from "../features/cases/useCapabilityProposal";
import { Suspense, lazy, useCallback, useEffect, useLayoutEffect, useRef, useState, useSyncExternalStore, type MouseEvent as ReactMouseEvent } from "react";
import { usePricingScenarios } from "../features/pricing/usePricingScenarios";
import {PricingPositionsPanel} from "../features/pricing/PricingPositionsPanel";
import {PricingPositionPendingStore} from "../features/pricing/pricingPositionPending";
import {CapacityPanel, CapacityPendingStore} from "../features/capacity/CapacityPanel";
import { PricingPanel } from "../features/pricing/PricingPanel";
import { CaseResolutionPanel } from "../features/cases/CaseResolutionPanel";
import { useCaseResolution } from "../features/cases/useCaseResolution";
import { formatMinorMoney as formatMoney } from "../shared/financialFormatting";
import { PartnerOfferPricesPanel } from "../features/pricing/PartnerOfferPricesPanel";
import { PaymentCyclePanel } from "../features/decision/PaymentCyclePanel";
import { CaseOutcomePanel } from "../features/results/CaseOutcomePanel";
import { CaseHandoverPanel } from "../features/results/CaseHandoverPanel";
import { HandoverIntentStore } from "../features/results/HandoverIntentStore";
import { CaseContractChangePanel } from "../features/decision/CaseContractChangePanel";
import { useCaseExecutionResults } from "../features/results/useCaseExecutionResults";
import { useCaseRex } from "../features/results/useCaseRex";
import { useCaseInterview } from "../features/results/useCaseInterviews";
import { ContractExecutionEvidenceRequalificationPanel } from "../features/decision/ContractExecutionEvidenceRequalificationPanel";
import { ContractInstrumentVersionsPanel } from "../features/decision/ContractInstrumentVersionsPanel";
import { usePaymentCycles } from "../features/pricing/usePaymentCycles";
import { usePaymentCycleReviews } from "../features/pricing/usePaymentCycleReviews";
import { usePaymentUnknownAudit } from "../features/pricing/usePaymentUnknownAudit";
import { usePaymentUnknownAuditOwnerAct } from "../features/pricing/usePaymentUnknownAuditOwnerAct";
import { usePaymentCollectionRejectionReview } from "../features/pricing/usePaymentCollectionRejectionReview";
import { usePostReceptionObligations } from "../features/pricing/usePostReceptionObligations";
import { useContractExecutionEvidence } from "../features/pricing/useContractExecutionEvidence";
import { useContractInstrumentVersions } from "../features/pricing/useContractInstrumentVersions";
import { usePricingImport } from "../features/pricing/usePricingImport";
import { SubmissionWorkspace } from "../features/submission/SubmissionPanel";
import { EnterpriseLibraryPanel } from "../features/enterprise/EnterpriseLibraryPanel";
import { BusinessMethodProfilePanel } from "../features/enterprise/BusinessMethodProfilePanel";
import { CaseInterviewsPanel } from "../features/enterprise/CaseInterviewsPanel";
import { useCaseTeachingApplicability } from "../features/enterprise/useCaseTeachingApplicability";
import { useCasePartnerEvents } from "../features/partners/useCasePartnerEvents";
import { useEnterpriseLibrary } from "../features/enterprise/useEnterpriseLibrary";
import { useBusinessMethodProfile } from "../features/enterprise/useBusinessMethodProfile";
import { CollaboratorWizardPanel } from "../features/wizard/CollaboratorWizardPanel";
import { useCollaboratorWizard } from "../features/wizard/useCollaboratorWizard";
import { PatronCockpitPanel } from "../features/cockpit/PatronCockpitPanel";
import { PatronDecisionPanel } from "../features/decision/PatronDecisionPanel";
import {CommitmentCardPanel,CommitmentPendingStore} from "../features/decision/CommitmentCardPanel";
import { DecisionRiskRequirementsPanel } from "../features/decision/DecisionRiskRequirementsPanel";
import { DecisionRisksPanel } from "../features/decision/DecisionRisksPanel";
import { DceContractRiskSignalsPanel } from "../features/decision/DceContractRiskSignalsPanel";
import { DecisionCrossChecksPanel } from "../features/decision/DecisionCrossChecksPanel";
import { RegulatoryProfilesPanel } from "../features/decision/RegulatoryProfilesPanel";
import { ContractBaselineImpactsPanel } from "../features/decision/ContractBaselineImpactsPanel";
import { useDecisionRiskRequirements } from "../features/decision/useDecisionRiskRequirements";
import { useDecisionRisks } from "../features/decision/useDecisionRisks";
import { useDceContractRiskSignals } from "../features/decision/useDceContractRiskSignals";
import { useDecisionCrossChecks } from "../features/decision/useDecisionCrossChecks";
import { useRegulatoryProfiles } from "../features/decision/useRegulatoryProfiles";
import { useContractBaselineImpacts } from "../features/decision/useContractBaselineImpacts";
import { useContractProofReviews } from "../features/decision/useContractProofReviews";
import { usePatronCockpit } from "../features/cockpit/usePatronCockpit";
import { BoampOpportunityPanel } from "../features/opportunities/BoampOpportunityPanel";
import { useBoampOpportunities } from "../features/opportunities/useBoampOpportunities";
import {BuyerPriceDraftsPanel} from "../features/draft/BuyerPriceDraftsPanel";
import { FinancialDraftPanel } from "../features/draft/FinancialDraftPanel";
import {FinancialReportPicker} from "../features/draft/FinancialReportPicker";
import { useFinancialDraft } from "../features/draft/useFinancialDraft";
import { CaseAnalysisSummaryPanel } from "../features/dce/CaseAnalysisSummaryPanel";
import { useCaseAnalysisSummary } from "../features/dce/useCaseAnalysisSummary";
import { DceKnowledgePanel } from "../features/dce/DceKnowledgePanel";
import { DceOpeningPanel } from "../features/dce/DceOpeningPanel";
import { useDceOpening } from "../features/dce/useDceOpening";
import { CreateCasePanel } from "../features/cases/CreateCasePanel";
import { useDceKnowledge } from "../features/dce/useDceKnowledge";
import { useAuthentication } from "../features/auth/useAuthentication";
import { MfaPanel } from "../features/auth/MfaPanel";
import { PreparationReviewPanel } from "../features/wizard/PreparationReviewPanel";
import { useBackendReadiness } from "../features/connection/useBackendReadiness";
import {
  assertRuntimeApiUrl,
  resolveApiBaseUrl,
} from "../infrastructure/runtimeConfig";
import type {
  AssignedCase,
  FinancialCategory,
  PatronAction,
  PatronDecisionDossier,
  FreezeDecisionContextRequest,
  ResolveDecisionConditionRequest,
  FinalizeGoNoGoDecisionRequest,
  StructuredRiskProjection,
  TransitionStructuredRiskTreatmentInput,
  DceContractRiskSignal,
  RegisterStructuredRiskInput,
  CreateCaseInput,
  RecordContractBaselineImpactInput,
  LinkDecisionConditionContractEvidenceInput,
} from "../shared/types";
import { buildDeepLink, readDeepLink, type NavKey } from "./deepLink";
import "./styles.css";

const TeachingApplicabilityPanel = lazy(async () => {
  const module = await import("../features/enterprise/TeachingApplicabilityPanel");
  return { default: module.TeachingApplicabilityPanel };
});
const CasePartnerPanel = lazy(async () => {
  const module = await import("../features/partners/CasePartnerPanel");
  return { default: module.CasePartnerPanel };
});

const CATEGORIES: Array<{ value: FinancialCategory; label: string }> = [
  { value: "SALES", label: "Ventes" },
  { value: "DIRECT_COST", label: "Coûts directs" },
  { value: "OVERHEAD", label: "Frais généraux" },
  { value: "SUBCONTRACTING", label: "Sous-traitance" },
  { value: "CONTINGENCY", label: "Provision" },
  { value: "GROSS_MARGIN", label: "Marge brute" },
  { value: "FORECAST_CASHFLOW", label: "Trésorerie prévisionnelle" },
];

const categoryLabel = (category: FinancialCategory) =>
  CATEGORIES.find((item) => item.value === category)?.label ?? category;

const formatDate = (value: string) =>
  new Intl.DateTimeFormat("fr-FR", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(new Date(value));

const ACTION_DESTINATIONS: Record<
  PatronAction["action_type"],
  { sectionId: string; navKey: NavKey }
> = {
  REVIEW_PREPARATION: { sectionId: "preparation-section", navKey: "preparation" },
  CONTROL_SUBMISSION: { sectionId: "submission-section", navKey: "submission" },
  VALIDATE_PRICE: { sectionId: "pricing-section", navKey: "review" },
  DECIDE_GO_NO_GO: { sectionId: "decision-section", navKey: "decision" },
};

type ConfirmedView = {
  identityId: string;
  tenantSlug: string;
  actorKind: string;
  caseId: string;
  nav: NavKey;
};

function App() {
  const [baseUrl, setBaseUrl] = useState(() =>
    resolveApiBaseUrl(
      import.meta.env.VITE_API_BASE_URL,
      window.location.protocol,
      window.location.origin,
    ),
  );
  const [loginEmail, setLoginEmail] = useState("");
  const [loginPassword, setLoginPassword] = useState("");
  const [tenantId, setTenantId] = useState("");
  const [decisionDossierSnapshot, setDecisionDossierSnapshot] = useState<{scope:string;value:PatronDecisionDossier}|null>(null);
  const initialDeepLink = readDeepLink(window.location.hash);
  const [requestedCaseId, setSelectedCaseId] = useState(initialDeepLink.caseId);
  const [loading, setLoading] = useState(false);
  const [showConnection, setShowConnection] = useState(false);
  const connectionDialogRef = useRef<HTMLFormElement | null>(null);
  const connectionReturnFocus = useRef<HTMLElement | null>(null);
  const [contextConfirmed, setContextConfirmed] = useState(false);
  const [resumePending, setResumePending] = useState(false);
  const lastConfirmedView = useRef<ConfirmedView | null>(null);
  const [activeNav, setActiveNav] = useState<NavKey>(initialDeepLink.section);
  const {
    sessionGeneration,
    currentActor,
    isRestoring,
    sessionExpired,
    hasSession,
    isAuthenticated,
    api,
    login,
    refreshActor,
    logout,
  } = useAuthentication(baseUrl);
  const businessReady = isAuthenticated && contextConfirmed;
  const isPatron = businessReady && (
    currentActor?.actor_kind === "PATRON_ADMIN" ||
    currentActor?.actor_kind === "PATRON_DELEGATE"
  );
  const isCollaborator = businessReady && currentActor?.actor_kind === "COLLABORATEUR";
 const[analysisDossierPending]=useState(()=>new AnalysisDossierPendingStore());
  const[positionPendingStore]=useState(()=>new PricingPositionPendingStore());
  const[capacityPendingStore]=useState(()=>new CapacityPendingStore());
  const[handoverPendingStore]=useState(()=>new HandoverIntentStore());
  const[buyerDocxPendingStore]=useState(()=>new BuyerDocxIntentStore());
  const[nativePriceGenerationIntents]=useState<NativeGenerationIntents>(()=>new Map());
  const[buyerPriceReleaseIntents]=useState<BuyerPriceReleaseIntents>(()=>new Map());
  const[changePendingStore]=useState(()=>new ChangeIntentStore());
  const[cashPendingStore]=useState<CashPendingStore>(()=>new Map());
  const[closurePendingStore]=useState<ClosurePendingStore>(()=>new Map());
  const[commitmentPendingStore]=useState(()=>new CommitmentPendingStore());
  const[decisionReadVersion,setDecisionReadVersion]=useState(0);
  const commitmentDecisionChanged=useCallback(()=>setDecisionReadVersion(value=>value+1),[]);
  const[analysisPendingIntents]=useState(()=>new AnalysisAssessmentPendingStore());
  const analysisIntentOwnerKey=businessReady&&currentActor?JSON.stringify([baseUrl,currentActor.identity_id,currentActor.tenant_slug,currentActor.actor_id,currentActor.actor_kind,currentActor.membership_state,currentActor.operational_profile]):"";
  const caseReadOwnerKey=JSON.stringify([analysisIntentOwnerKey,sessionGeneration]);
  const [cases,setCases] = useOwnedState<AssignedCase[]>(caseReadOwnerKey,[]);
  const [actions,setActions] = useOwnedState<PatronAction[]>(caseReadOwnerKey,[]);
  const [preparationOpening,setPreparationOpening] = useOwnedState<{caseId:string;packageId:string}|null>(caseReadOwnerKey,null);
  const [message,setMessage] = useOwnedState<{tone:"success"|"error"|"warning";text:string}|null>(caseReadOwnerKey,null);
  const selectedCaseId = cases.some(item=>item.case_id===requestedCaseId) ? requestedCaseId : cases[0]?.case_id ?? "";
  const analysisIntentScope = JSON.stringify([analysisIntentOwnerKey, selectedCaseId]);
  const analysisPendingSnapshot = useSyncExternalStore(analysisPendingIntents.subscribe, analysisPendingIntents.getSnapshot);
  const dossierPendingSnapshot = useSyncExternalStore(analysisDossierPending.subscribe, analysisDossierPending.getSnapshot);
  const analysisActPending = [...analysisPendingSnapshot.keys()].some(key => JSON.parse(key)[0] === analysisIntentScope) || dossierPendingSnapshot.has(analysisIntentScope);
  const caseReadOwnerRef=useRef(caseReadOwnerKey),caseReadSequence=useRef(0);
  useLayoutEffect(()=>{caseReadOwnerRef.current=caseReadOwnerKey;caseReadSequence.current++;},[caseReadOwnerKey]);
  const commitmentPending=useSyncExternalStore(commitmentPendingStore.subscribe,commitmentPendingStore.getSnapshot).get(JSON.stringify([analysisIntentOwnerKey,selectedCaseId]));
  const commitmentLocked=commitmentPending!==undefined;
  const commitmentReadBlocked=commitmentPending?.phase==="UNKNOWN"||commitmentPending?.phase==="SENDING";
  const dceReadingScopeKey = businessReady && currentActor
    ? JSON.stringify([baseUrl, sessionGeneration, currentActor.identity_id, currentActor.tenant_slug, currentActor.actor_id, currentActor.actor_kind, currentActor.operational_profile, currentActor.membership_state])
    : "";
  const decisionDossierScope=JSON.stringify([dceReadingScopeKey,selectedCaseId]);
  const decisionDossier=decisionDossierSnapshot?.scope===decisionDossierScope?decisionDossierSnapshot.value:null;
  const setDecisionDossier=useCallback((value:PatronDecisionDossier|null)=>setDecisionDossierSnapshot(value?{scope:JSON.stringify([dceReadingScopeKey,value.case_id]),value}:null),[dceReadingScopeKey]);
  useEffect(()=>{
    if(!decisionReadVersion||!businessReady||!isPatron||!selectedCaseId||commitmentReadBlocked)return;
    let current=true;
    setDecisionDossier(null);
    api.getDecisionDossier(selectedCaseId).then(value=>{
      if(current&&value.case_id===selectedCaseId)setDecisionDossier(value);
    }).catch(()=>{if(current)setDecisionDossier(null);});
    return()=>{current=false;};
  },[api,decisionReadVersion,businessReady,isPatron,selectedCaseId,dceReadingScopeKey,commitmentReadBlocked,setDecisionDossier]);
  useLayoutEffect(() => {
    setMessage(null);
  }, [dceReadingScopeKey,setMessage]);
  const resolutionScopeKey = businessReady && currentActor && (
    currentActor.actor_kind === "PATRON_ADMIN" || currentActor.actor_kind === "COLLABORATEUR"
  ) ? JSON.stringify([baseUrl, sessionGeneration, currentActor.identity_id, currentActor.tenant_slug, currentActor.actor_id, currentActor.actor_kind, currentActor.operational_profile, currentActor.membership_state]) : "";
  const resolutionReading = useCaseResolution(api, selectedCaseId, resolutionScopeKey);
  const caseResolution = resolutionReading.projection;
  const capabilityReading = useCapabilityAssessments(api, selectedCaseId, isCollaborator ? resolutionScopeKey : "");
  const candidateScopeKey = isCollaborator ? resolutionScopeKey : "";
  const candidateReading = useCapabilityCandidates(api, selectedCaseId, candidateScopeKey);
  const capabilityProposal = useCapabilityProposal(api, selectedCaseId, candidateScopeKey, capabilityReading.refresh);
  const roleLabel = currentActor?.actor_kind === "PATRON_ADMIN"
    ? "Propriétaire et Patron administrateur"
    : currentActor?.actor_kind === "PATRON_DELEGATE"
      ? "Patron délégué"
      : currentActor?.operational_profile === "RESPONSABLE"
        ? "Responsable"
        : currentActor?.operational_profile === "EXPERT"
          ? "Expert"
          : "Collaborateur";
  const {
    backendReadiness,
    backendReadinessState,
    checkBackendReadiness,
  } = useBackendReadiness(api);
  const {
    enterpriseCompany,
    enterpriseCapabilities,
    enterpriseCapabilityForm,
    enterpriseCapabilityVersionForm,
    enterpriseCompanyForm,
    enterpriseDocumentForm,
    enterpriseFile,
    enterpriseUploading,
    enterpriseVerificationDocumentId,
    enterpriseVerificationOutcome,
    enterpriseVerificationReason,
    setEnterpriseCapabilityForm,
    setEnterpriseCapabilityVersionForm,
    setEnterpriseCompanyForm,
    setEnterpriseDocumentForm,
    setEnterpriseFile,
    setEnterpriseVerificationDocumentId,
    setEnterpriseVerificationOutcome,
    setEnterpriseVerificationReason,
    refreshEnterpriseCompany,
    createEnterpriseCompany,
    createEnterpriseCapability,
    addEnterpriseCapabilityVersion,
    uploadEnterpriseDocument,
    verifyEnterpriseDocument,
  } = useEnterpriseLibrary(api, setMessage, caseReadOwnerKey);
  const businessMethodProfile = useBusinessMethodProfile(
    api,
    setMessage,
    businessReady && currentActor?.actor_kind === "PATRON_ADMIN"
      ? enterpriseCompany?.company_id ?? ""
      : "",
    businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
    analysisIntentOwnerKey,
  );
  const {
    wizardCaseId,
    wizardPackageId,
    wizardPackage,
    wizardTasks,
    wizardTaskId,
    wizardResultText,
    wizardOutcome,
    wizardSnapshotId,
    wizardTransmissionId,
    wizardSnapshotReceipt,
    wizardTransmissionReceipt,
    wizardSnapshotBusy,
    wizardTransmissionBusy,
    wizardSnapshotRetryPending,
    wizardSnapshotSelection,
    wizardSnapshotAnnexes,
    wizardTransmissionRetryPending,
    canCreateWizardSnapshot,
    canTransmitWizardSnapshot,
    wizardPreviewDocumentId,
    wizardPreviewContent,
    wizardDocumentBusy,
    wizardTaskWorkflow,
    wizardDocumentKind,
    wizardResponsePlan,
    canSaveWizardResponsePlan,
    isWizardResponsePlanCurrent,
    canCreateWizardResponseDraft,
    canCreateWorkingResponseDraft,
    isWorkingResponsePlanCurrent,
    canRetryWizardResponseDraft,
    setWizardCaseId,
    setWizardPackageId,
    setWizardTaskId,
    setWizardResultText,
    setWizardOutcome,
    setWizardSnapshotId,
    setWizardTransmissionId,
    setWizardDocumentKind,
    setWizardResponsePlanItem,
    loadCollaboratorWizard,
    evaluateWizardReadiness,
    generateWizardDocument,
    createWizardResponsePlan,
    retryWizardResponsePlan,
    readWizardResponsePlan,
    createWizardResponseDraft,
    retryWizardResponseDraft,
    claimWizardTask,
    recordWizardTaskResult,
    completeWizardTask,
    createWizardSnapshot,
    transmitWizardSnapshot,
    previewWizardDocument,
    downloadWizardDocument,
    loadWizardTaskWorkflow,
    createWizardInformationRequest,
    recordWizardInformationResponse,
    declareWizardTaskBlocker,
    resolveWizardTaskBlocker,
  } = useCollaboratorWizard(api, setMessage, analysisIntentOwnerKey);
  const financialDraft = useFinancialDraft(api, setMessage, selectedCaseId, currentActor?.actor_kind === "PATRON_ADMIN" ? resolutionScopeKey : "");
  const scenarioReading = usePricingScenarios(api, selectedCaseId, currentActor?.actor_kind === "PATRON_ADMIN" ? resolutionScopeKey : "", financialDraft.publishedReport);
  const cockpit = usePatronCockpit(api, setMessage, async (caseId) => {
    setSelectedCaseId(caseId);
  },caseReadOwnerKey);
  const boamp = useBoampOpportunities(api, setMessage, async (result) => {
    if(!await refreshCases(result.case_id))throw Error("CASE_READ_REQUIRED");
    if(caseReadOwnerRef.current===caseReadOwnerKey)setActiveNav("review");
  }, analysisIntentOwnerKey);
  const selectedDceVersion = cases.find(item => item.case_id === selectedCaseId)?.applicable_dce_version_id ?? null;
  const selectedDceAvailability = cases.find(item => item.case_id === selectedCaseId)?.dce_availability ?? null;
  const selectedCase = cases.find((item) => item.case_id === selectedCaseId) ?? cases[0];
  const dceOpening = useDceOpening(api, setMessage, selectedCase, async () => {
    await refreshCases();
    await dceKnowledge.loadReading(selectedCaseId);
  }, dceReadingScopeKey);
  const dceKnowledge = useDceKnowledge(api, setMessage, selectedCaseId, JSON.stringify([dceReadingScopeKey, selectedDceVersion, selectedDceAvailability]));
  const analysisAllowed = businessReady && currentActor?.actor_kind === "PATRON_ADMIN";
  const analysisVersion = selectedCase?.case_id === selectedCaseId && !dceOpening.pending && !dceOpening.busy && dceKnowledge.reading?.case_id === selectedCaseId && dceKnowledge.reading.dce_freshness === "CURRENT" && dceKnowledge.reading.dce.lifecycle === "ADMITTED" && dceKnowledge.reading.dce.integrity === "VERIFIED" ? dceKnowledge.reading.dce.dce_version_id : null;
  const caseAnalysis = useCaseAnalysisSummary(api, selectedCaseId, analysisAllowed ? dceReadingScopeKey : "", analysisVersion);
  const capabilityDceReading = dceKnowledge.reading?.case_id === selectedCaseId
    && dceKnowledge.reading.dce_freshness === "CURRENT"
    && dceKnowledge.reading.dce.lifecycle === "ADMITTED"
    && dceKnowledge.reading.dce.integrity === "VERIFIED"
    && Boolean(dceKnowledge.reading.dce.dce_version_id)
    ? dceKnowledge.reading
    : null;
  const capabilityRequirementSources = capabilityDceReading?.requirements.map((requirement) => ({
    id: requirement.requirement_id,
    requirementId: requirement.requirement_id,
    label: [requirement.requirement_type, requirement.document_family, requirement.directive_signal].filter(Boolean).join(" · "),
    state: requirement.uncertainty_status,
  })) ?? [];
  const decisionRiskRequirements = useDecisionRiskRequirements(
    api,
    setMessage,
    isPatron ? selectedCaseId : "",
  );
  const decisionRisks = useDecisionRisks(
    api,
    setMessage,
    isPatron ? selectedCaseId : "",
    decisionDossier?.sources ?? [],
  );
  const dceContractRiskSignals = useDceContractRiskSignals(
    api,
    setMessage,
    isPatron ? selectedCaseId : "",
  );
  const decisionCrossChecks = useDecisionCrossChecks(
    api,
    setMessage,
    isPatron ? selectedCaseId : "",
  );
  const regulatoryProfiles = useRegulatoryProfiles(
    api,
    setMessage,
    isPatron ? selectedCaseId : "",
  );
  const contractBaselineImpacts = useContractBaselineImpacts(
    api,
    setMessage,
    businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
  );
  const contractProofReviews = useContractProofReviews(
    api,
    setMessage,
    businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
  );
  const paymentCycles = usePaymentCycles(api, setMessage, isPatron ? selectedCaseId : "");
  const paymentCycleReviews = usePaymentCycleReviews(api, paymentCycles.cycles.map((cycle) => cycle.cycle_id));
  const paymentUnknownAudit = usePaymentUnknownAudit(api, isPatron ? selectedCaseId : "");
  const paymentUnknownAuditOwnerAct = usePaymentUnknownAuditOwnerAct(api, isPatron ? selectedCaseId : "");
  const paymentCollectionRejectionReview = usePaymentCollectionRejectionReview(api, isPatron ? selectedCaseId : "");
  const postReceptionObligations = usePostReceptionObligations(api, isPatron ? selectedCaseId : "");
  const contractExecutionEvidence = useContractExecutionEvidence(api, isPatron ? selectedCaseId : "");
  const contractInstrumentVersions = useContractInstrumentVersions(api, isPatron ? selectedCaseId : "");
  const caseExecutionResults = useCaseExecutionResults(
    api,
    businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
  );
  const caseRex = useCaseRex(
    api,
    businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
  );
  const caseInterviews = useCaseInterview(
    api,
    activeNav === "library" && businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
  );
  const caseTeachingApplicability = useCaseTeachingApplicability(
    api,
    activeNav === "library" && businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? selectedCaseId : "",
  );
  const casePartnerEvents = useCasePartnerEvents(
    api,
    activeNav === "partners" && businessReady ? selectedCaseId : "",
  );
  const {
    assignments,
    selectedAssignmentId,
    journal,
    interactions,
    refreshAssignments,
    selectAssignment,
  } = cockpit;
  const pricingImport = usePricingImport(
    api,
    setMessage,
    financialDraft.reportId,
    selectedCaseId,
    financialDraft.loadDraft,
    businessReady ? caseReadOwnerKey : "",
  );
  const {
    reportId,
    draft,
    loadingDraft,
    lineForm,
    setReportId,
    setLineForm,
    createDraft,
    loadDraft,
    submitLine,
  } = financialDraft;
  const primaryAction = actions[0];
  const watchItems = actions.filter((action) => action.action_id !== primaryAction?.action_id).slice(0, 3);
  const financialReport = draft ?? financialDraft.publishedReport;
  const summaryCards = financialReport
    ? [
        { label: "Ventes", value: financialReport.lines.some((line) => line.category === "SALES") ? formatMoney(financialReport.summary.sales_total_minor, financialReport.currency_code) : "UNKNOWN", accent: "blue" },
        { label: "Coûts directs", value: financialReport.lines.some((line) => line.category === "DIRECT_COST") ? formatMoney(financialReport.summary.direct_cost_total_minor, financialReport.currency_code) : "UNKNOWN", accent: "amber" },
        { label: "Marge brute", value: "UNKNOWN", accent: "green" },
        { label: "Trésorerie", value: financialReport.lines.some((line) => line.category === "FORECAST_CASHFLOW") ? formatMoney(financialReport.summary.forecast_cashflow_minor, financialReport.currency_code) : "UNKNOWN", accent: "violet" },
      ]
    : [];

  useEffect(() => {
    function handleHashChange() {
      const link = readDeepLink(window.location.hash);
      setActiveNav(link.section);
      if (link.caseId) setSelectedCaseId(link.caseId);
    }
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  useEffect(() => {
    window.history.replaceState(null, "", buildDeepLink({ caseId: selectedCaseId, section: activeNav }));
  }, [selectedCaseId, activeNav]);

  useEffect(() => {
    if (!businessReady || !currentActor) return;
    const confirmedCaseId = cases.some((item) => item.case_id === selectedCaseId)
      ? selectedCaseId
      : cases[0]?.case_id ?? "";
    lastConfirmedView.current = {
      identityId: currentActor.identity_id,
      tenantSlug: currentActor.tenant_slug,
      actorKind: currentActor.actor_kind,
      caseId: confirmedCaseId,
      nav: activeNav,
    };
  }, [activeNav, businessReady, cases, currentActor, selectedCaseId]);

  useEffect(() => {
    if (!sessionExpired) return;
    setCases([]);
    setActions([]);
    setDecisionDossier(null);
    setSelectedCaseId("");
    setMessage(null);
    setResumePending(lastConfirmedView.current !== null);
    setContextConfirmed(false);
  }, [sessionExpired,setActions,setCases,setDecisionDossier,setMessage]);

  useEffect(() => {
    if (!businessReady) return;
    void refreshCases();
    if (isPatron) {
      void refreshAssignments();
      void refreshActions();
      void refreshEnterpriseCompany();
      void boamp.refreshObservations();
    }
  // These effects are keyed to authenticated session, role and selected case. The hook APIs are
  // imperative callbacks recreated by feature hooks and must not trigger a fetch on every render.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [businessReady, isPatron, caseReadOwnerKey]);

  useEffect(() => {
    if (!showConnection) return;
    const dialog = connectionDialogRef.current;
    if (!dialog) return;
    const focusable = () =>
      Array.from(
        dialog.querySelectorAll<HTMLElement>(
          'button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [href], [tabindex]:not([tabindex="-1"])',
        ),
      );
    const first = focusable()[0];
    first?.focus();
    function trapFocus(event: KeyboardEvent) {
      if (event.key === "Escape") {
        event.preventDefault();
        closeConnection();
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusable();
      if (items.length === 0) return;
      const firstItem = items[0];
      const lastItem = items[items.length - 1];
      if (event.shiftKey && document.activeElement === firstItem) {
        event.preventDefault();
        lastItem.focus();
      } else if (!event.shiftKey && document.activeElement === lastItem) {
        event.preventDefault();
        firstItem.focus();
      }
    }
    document.addEventListener("keydown", trapFocus);
    return () => document.removeEventListener("keydown", trapFocus);
  }, [showConnection]);

  useEffect(() => {
    if (!selectedCaseId || !businessReady) return;
    if (isPatron&&!commitmentReadBlocked) {
      void refreshDecisionDossier(selectedCaseId);
    }
    if ((isPatron || isCollaborator) && selectedCase?.case_id === selectedCaseId && !dceOpening.pending && !dceOpening.busy) void dceKnowledge.loadReading(selectedCaseId);
    if (isPatron) void dceOpening.openSpace();
  // See the session/case keying rationale above; feature-hook commands are intentionally omitted.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedCaseId, businessReady, isCollaborator, isPatron, dceReadingScopeKey,selectedDceVersion,selectedDceAvailability,commitmentReadBlocked]);

  useEffect(() => {
    setContextConfirmed(false);
  }, [currentActor?.actor_id]);

  useEffect(() => {
    if (!preparationOpening) return;
    if (preparationOpening.caseId !== selectedCaseId) { setPreparationOpening(null); return; }
    if (preparationOpening.caseId !== wizardCaseId || preparationOpening.packageId !== wizardPackageId) return;
    setPreparationOpening(null);
    void loadCollaboratorWizard(false);
    // The imperative reader runs after its server-resolved fields and ownership lease update.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  },[preparationOpening,wizardCaseId,wizardPackageId,selectedCaseId,caseReadOwnerKey,setPreparationOpening]);

  async function refreshCases(preferredCaseId?:string) {
    if(caseReadOwnerRef.current!==caseReadOwnerKey)return false;
    const sequence=++caseReadSequence.current;
    setLoading(true);
    setMessage(null);
    try {
      const result = await api.listAssignedCases();
      if(caseReadOwnerRef.current!==caseReadOwnerKey||sequence!==caseReadSequence.current)return false;
      if(preferredCaseId&&!result.some(item=>item.case_id===preferredCaseId))throw Error("Affaire reçue mais non retrouvée dans la lecture courante.");
      setCases(result);
      const requestedCase = result.find((item) => item.case_id === (preferredCaseId??requestedCaseId));
      if (requestedCase) setSelectedCaseId(requestedCase.case_id);
      else if (!selectedCaseId && result[0]) setSelectedCaseId(result[0].case_id);
      else if (selectedCaseId && !requestedCase) setSelectedCaseId(result[0]?.case_id ?? "");
      setMessage({ tone: "success", text: `${result.length} affaire${result.length > 1 ? "s" : ""} chargée${result.length > 1 ? "s" : ""}.` });
      setResumePending(false);
      return true;
    } catch (error) {
      if(caseReadOwnerRef.current===caseReadOwnerKey&&sequence===caseReadSequence.current)setMessage({ tone: "error", text: error instanceof Error ? error.message : "Impossible de charger les affaires." });
      return false;
    } finally {
      if(caseReadOwnerRef.current===caseReadOwnerKey&&sequence===caseReadSequence.current)setLoading(false);
    }
  }

  async function createCase(input: CreateCaseInput) {
    if (!isPatron) {
      setMessage({ tone: "warning", text: "Seul un espace patron peut créer une affaire." });
      return;
    }
    try {
      const result = await api.createCase(input);
      setSelectedCaseId(result.case_id);
      setActiveNav("review");
      await refreshCases();
      setMessage({
        tone: "success",
        text: `Affaire créée. Révision ${result.version} · ${result.case_id}`,
      });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de créer l’affaire.",
      });
      throw error;
    }
  }

  async function refreshActions() {
    try {
      const result = await api.listPatronActions();
      setActions(result.items);
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de charger les actions.",
      });
    }
  }

  async function createDecision() {
    if (!selectedCaseId || currentActor?.actor_kind !== "PATRON_ADMIN") {
      setMessage({ tone: "warning", text: "Sélectionnez une affaire avec un compte patron administrateur." });
      return;
    }
    try {
      await api.createDecision(selectedCaseId, {});
      await refreshDecisionDossier(selectedCaseId);
      setMessage({ tone: "success", text: "Brouillon de décision créé." });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de créer la décision.",
      });
    }
  }

  async function freezeDecisionContext(input: FreezeDecisionContextRequest) {
    if (!selectedCaseId || !decisionDossier || currentActor?.actor_kind !== "PATRON_ADMIN") return;
    const profileReferences = input.references.filter(
      (reference) => reference.aggregate_type === "BUSINESS_METHOD_PROFILE",
    );
    const hasA1Impact = input.references.some(
      (reference) => reference.aggregate_type === "CONTRACT_BASELINE_IMPACT",
    );
    if (hasA1Impact && businessMethodProfile.status === "LOADING") {
      setMessage({ tone: "warning", text: "Lecture du profil adopté en cours ; attendez avant de geler ce contexte." });
      return;
    }
    const adoptedProfile = businessMethodProfile.adoption;
    if (hasA1Impact && !adoptedProfile) {
      setMessage({ tone: "error", text: "Adoptez une version de profil métier avant de geler ce contexte A1." });
      return;
    }
    if (profileReferences.length > 1 || (profileReferences.length > 0 && !adoptedProfile)) {
      setMessage({ tone: "error", text: "La référence de profil ne correspond pas à une adoption courante vérifiée." });
      return;
    }
    const references = [...input.references];
    if (adoptedProfile) {
      const currentReference = profileReferences[0];
      if (currentReference && (
        currentReference.aggregate_id !== adoptedProfile.profile_version_id ||
        currentReference.aggregate_revision !== adoptedProfile.profile_version ||
        currentReference.content_hash?.toLowerCase() !== adoptedProfile.profile_content_sha256.toLowerCase()
      )) {
        setMessage({ tone: "error", text: "Le profil JSON doit correspondre au profil actuellement adopté. Actualisez ou adoptez la version souhaitée." });
        return;
      }
      if (!currentReference) {
        references.push({
          aggregate_type: "BUSINESS_METHOD_PROFILE",
          aggregate_id: adoptedProfile.profile_version_id,
          aggregate_revision: adoptedProfile.profile_version,
          content_hash: adoptedProfile.profile_content_sha256,
          reference_role: "ADOPTED_METHOD",
        });
      }
    }
    try {
      await api.freezeDecisionContext(selectedCaseId, decisionDossier.decision_id, {
        ...input,
        references,
      });
      await refreshDecisionDossier(selectedCaseId);
      setMessage({ tone: "success", text: "Contexte de décision gelé." });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de geler le contexte.",
      });
    }
  }

  async function resolveDecisionCondition(
    conditionId: string,
    input: ResolveDecisionConditionRequest,
  ) {
    if (!selectedCaseId || !decisionDossier || currentActor?.actor_kind !== "PATRON_ADMIN") return;
    try {
      await api.resolveDecisionCondition(
        selectedCaseId,
        decisionDossier.decision_id,
        conditionId,
        input,
      );
      await refreshDecisionDossier(selectedCaseId);
      setMessage({ tone: "success", text: "Condition de décision mise à jour." });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de résoudre la condition.",
      });
    }
  }

  async function transitionDecisionRisk(
    risk: StructuredRiskProjection,
    input: Omit<TransitionStructuredRiskTreatmentInput, "expected_revision">,
  ) {
    if (currentActor?.actor_kind !== "PATRON_ADMIN") return;
    await decisionRisks.transitionRisk(risk, input);
  }

  async function registerDceContractRiskSignal(
    signal: DceContractRiskSignal,
    input: RegisterStructuredRiskInput,
  ) {
    if (currentActor?.actor_kind !== "PATRON_ADMIN") return;
    await dceContractRiskSignals.registerSignal(signal, input);
  }

  async function finalizeDecision(input: FinalizeGoNoGoDecisionRequest) {
    if (!selectedCaseId || !decisionDossier || currentActor?.actor_kind !== "PATRON_ADMIN") return;
    try {
      await api.finalizeDecision(selectedCaseId, decisionDossier.decision_id, input);
      await refreshDecisionDossier(selectedCaseId);
      setMessage({ tone: "success", text: `Décision ${input.outcome} finalisée.` });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de finaliser la décision.",
      });
    }
  }

  async function recordContractBaselineImpact(input: RecordContractBaselineImpactInput): Promise<boolean> {
    if (!selectedCaseId || currentActor?.actor_kind !== "PATRON_ADMIN") return false;
    try {
      await api.recordContractBaselineImpact(selectedCaseId, input);
      await contractBaselineImpacts.refresh();
      setMessage({ tone: "success", text: "Impact déclaré et transmis à la revue humaine." });
      return true;
    } catch (error) {
      setMessage({ tone: "error", text: error instanceof Error ? error.message : "Impossible d’enregistrer l’impact déclaré." });
      return false;
    }
  }

  async function linkDecisionConditionEvidence(
    conditionId: string,
    input: LinkDecisionConditionContractEvidenceInput,
  ): Promise<boolean> {
    if (!selectedCaseId || !decisionDossier || currentActor?.actor_kind !== "PATRON_ADMIN") return false;
    try {
      await api.linkDecisionConditionContractEvidence(
        selectedCaseId,
        decisionDossier.decision_id,
        conditionId,
        input,
      );
      await refreshDecisionDossier(selectedCaseId);
      setMessage({ tone: "success", text: "La preuve exacte est reliée à la condition Patron. La décision reste inchangée." });
      return true;
    } catch (error) {
      setMessage({ tone: "error", text: error instanceof Error ? error.message : "Impossible de relier la preuve à la condition." });
      return false;
    }
  }

  async function refreshDecisionDossier(caseId: string) {
    try {
      setDecisionDossier(await api.getDecisionDossier(caseId));
    } catch (error) {
      setDecisionDossier(null);
      // 404 = pas encore de dossier de décision pour cette affaire : état normal.
      if ((error as { status?: number }).status === 404) return;
      setMessage({
        tone: "error",
        text:
          error instanceof Error
            ? error.message
            : "Impossible de charger le dossier de décision.",
      });
    }
  }

  function navigateTo(sectionId: string, navKey: NavKey) {
    setActiveNav(navKey);
    document.getElementById(sectionId)?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function openConnection(event?: ReactMouseEvent<HTMLElement>) {
    connectionReturnFocus.current = event?.currentTarget ?? (
      document.activeElement instanceof HTMLElement ? document.activeElement : null
    );
    setShowConnection(true);
  }

  function closeConnection() {
    setShowConnection(false);
    window.setTimeout(() => connectionReturnFocus.current?.focus(), 0);
  }

  function openHomePrimaryAction() {
    if (primaryAction) {
      if (primaryAction.case_id) setSelectedCaseId(primaryAction.case_id);
      const destination = ACTION_DESTINATIONS[primaryAction.action_type];
      navigateTo(destination.sectionId, destination.navKey);
      return;
    }
    if (selectedCase) {
      setSelectedCaseId(selectedCase.case_id);
      navigateTo("review-section", "review");
      return;
    }
    if (isPatron) navigateTo("create-case-section", "create-case");
  }

  function confirmContext() {
    const snapshot = lastConfirmedView.current;
    const canResume = Boolean(
      resumePending &&
      snapshot &&
      currentActor &&
      snapshot.identityId === currentActor.identity_id &&
      snapshot.tenantSlug === currentActor.tenant_slug &&
      snapshot.actorKind === currentActor.actor_kind,
    );
    if (canResume && snapshot) {
      if (snapshot.caseId) setSelectedCaseId(snapshot.caseId);
      setActiveNav(snapshot.nav);
    } else if (resumePending) {
      lastConfirmedView.current = null;
      setResumePending(false);
    }
    setContextConfirmed(true);
  }

  async function saveConnection(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    try {
      const normalizedBaseUrl = assertRuntimeApiUrl(
        baseUrl,
        window.location.protocol,
        window.location.origin,
      );
      if (normalizedBaseUrl !== baseUrl) {
        setBaseUrl(normalizedBaseUrl);
        setMessage({ tone: "warning", text: "URL API enregistrée. Validez de nouveau la connexion avec cette origine." });
        return;
      }
      await checkBackendReadiness();
      await login({ email: loginEmail, password: loginPassword, tenant_id: tenantId });
      setLoginPassword("");
      closeConnection();
      setMessage({ tone: "success", text: "Connexion sécurisée active." });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Connexion impossible.",
      });
    }
  }

  async function signOut() {
    lastConfirmedView.current = null;
    setResumePending(false);
    try {
      await logout();
      setMessage({ tone: "success", text: "Session fermée." });
    } catch (error) {
      setMessage({
        tone: "error",
        text: error instanceof Error ? error.message : "Impossible de fermer la session.",
      });
    }
  }

  if (!hasSession) {
    return (
      <main className="content">
        <header className="topbar">
          <div><div className="eyebrow">ACCÈS SMART AO</div><h1>{isRestoring ? "Restauration de la session" : "Connectez-vous"}</h1><p className="lede">Les données métier restent masquées jusqu’à l’établissement d’une session sécurisée.</p></div>
        </header>
        {resumePending && <div className="notice warning" role="status"><span>!</span>Votre session a expiré. Après reconnexion et validation du contexte, le dernier état confirmé sera repris.</div>}
        {!isRestoring && (
          <form className="connection-modal connection-page" onSubmit={saveConnection}>
            <div className="modal-top"><div><span className="section-kicker">CONNEXION SÉCURISÉE</span><h2>Votre espace de travail</h2></div></div>
            <label><span>URL API</span><input required value={baseUrl} onChange={(event) => setBaseUrl(event.target.value)} /></label>
            <div className={`readiness-indicator readiness-${backendReadinessState}`} role="status"><strong>{backendReadinessState === "checking" ? "Vérification en cours…" : backendReadinessState === "ready" ? "Backend prêt" : backendReadinessState === "not_ready" ? "Backend non prêt" : backendReadinessState === "error" ? "Backend inaccessible" : "Backend non vérifié"}</strong>{backendReadiness && <small>PostgreSQL : {backendReadiness.checks.database} · ClamAV : {backendReadiness.checks.clamav}</small>}</div>
            <label><span>Email</span><input required type="email" autoComplete="username" value={loginEmail} onChange={(event) => setLoginEmail(event.target.value)} /></label>
            <label><span>Tenant ID</span><input required value={tenantId} onChange={(event) => setTenantId(event.target.value)} /></label>
            <label><span>Mot de passe</span><input required type="password" autoComplete="current-password" value={loginPassword} onChange={(event) => setLoginPassword(event.target.value)} /></label>
            <button className="primary-button" type="submit">Se connecter <span>→</span></button>
          </form>
        )}
        {!isRestoring && <InvitationAcceptancePanel key={baseUrl} api={api} />}
      </main>
    );
  }

  if (hasSession && !isAuthenticated) {
    return (
      <main className="content">
        <header className="topbar">
          <div><div className="eyebrow">ACCÈS SÉCURISÉ</div><h1>Validez votre second facteur</h1><p className="lede">Aucune donnée métier n'est accessible avant cette validation.</p></div>
          <button className="secondary-button" onClick={() => void signOut()}>Se déconnecter</button>
        </header>
        {message && <div className={`notice ${message.tone}`} role={message.tone === "error" ? "alert" : "status"}><span aria-hidden="true">!</span>{message.text}</div>}
        <MfaPanel api={api} setMessage={setMessage} onAuthenticationChanged={refreshActor} />
      </main>
    );
  }

  if (isAuthenticated && !contextConfirmed) {
    return (
      <main className="content">
        <header className="topbar">
          <div><div className="eyebrow">VOTRE ESPACE SMART AO</div><h1>Confirmez votre contexte</h1><p className="lede">Vérifiez l’entreprise et le rôle résolus par le serveur avant d’accéder aux Affaires.</p></div>
          <button className="secondary-button" onClick={() => void signOut()}>Se déconnecter</button>
        </header>
        <section className="section-block">
          <div className="section-heading"><div><span className="section-kicker">ENTREPRISE ACTIVE</span><h2>{currentActor?.tenant_slug}</h2></div><span className="count-pill">MFA validée</span></div>
          <div className="detail-panel">
            <h3>Votre rôle effectif</h3>
            <p>{roleLabel}</p>
            <p>Vos droits dépendent de ce rôle et de votre périmètre autorisé.</p>
            {resumePending && <p className="form-status" role="status">Reprise du dernier état confirmé en cours. Les données seront rechargées avant de confirmer la reprise.</p>}
            <button className="primary-button" type="button" onClick={confirmContext}>Confirmer et continuer</button>
          </div>
        </section>
      </main>
    );
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">S</span><span>SMART_AO <em>V8</em></span></div>
        <div className="workspace-label">{isCollaborator ? "ESPACE COLLABORATEUR" : "ESPACE PATRON"}</div>
        <nav className="nav-list" aria-label="Navigation principale">
          {isPatron && <button className={`nav-item ${activeNav === "overview" ? "active" : ""}`} onClick={() => navigateTo("overview-section", "overview")}><span className="nav-icon">▦</span>Vue d’ensemble</button>}
          {isPatron && <button className={`nav-item ${activeNav === "create-case" ? "active" : ""}`} onClick={() => navigateTo("create-case-section", "create-case")}><span className="nav-icon">＋</span>Nouvelle affaire</button>}
          <button className={`nav-item ${activeNav === "preparation" ? "active" : ""}`} onClick={() => navigateTo("preparation-section", "preparation")}><span className="nav-icon">◇</span>Préparation</button>
          <button className={`nav-item ${activeNav === "review" ? "active" : ""}`} onClick={() => navigateTo("review-section", "review")}><span className="nav-icon">◌</span>Revue</button>
          {isPatron && <button className={`nav-item ${activeNav === "opportunities" ? "active" : ""}`} onClick={() => navigateTo("boamp-section", "opportunities")}><span className="nav-icon">◎</span>Opportunités BOAMP</button>}
          <button className={`nav-item ${activeNav === "dce" ? "active" : ""}`} onClick={() => navigateTo("dce-knowledge-section", "dce")}><span className="nav-icon">⌕</span>Lecture DCE / RAG</button>
          {isPatron && <button className={`nav-item ${activeNav === "dce-opening" ? "active" : ""}`} onClick={() => navigateTo("dce-opening-section", "dce-opening")}><span className="nav-icon">⤓</span>Espace DCE</button>}
          <button className={`nav-item ${activeNav === "wizard" ? "active" : ""}`} onClick={() => navigateTo("collaborator-wizard-section", "wizard")}><span className="nav-icon">⌁</span>Wizard collaborateur</button>
          {(isPatron || isCollaborator) && <button className={`nav-item ${activeNav === "partners" ? "active" : ""}`} onClick={() => navigateTo("partners-section", "partners")}><span className="nav-icon">⇄</span>Partenaires C09</button>}
          {isPatron && <button className={`nav-item ${activeNav === "library" ? "active" : ""}`} onClick={() => navigateTo("library-section", "library")}><span className="nav-icon">▤</span>Entreprise</button>}
          {isPatron && <button className={`nav-item ${activeNav === "decision" ? "active" : ""}`} onClick={() => navigateTo("decision-section", "decision")}><span className="nav-icon">◇</span>Décision</button>}
          {isPatron && <button className={`nav-item ${activeNav === "submission" ? "active" : ""}`} onClick={() => navigateTo("submission-section", "submission")}><span className="nav-icon">↗</span>Dépôt</button>}
          {currentActor?.actor_kind === "PATRON_ADMIN" && <button className={`nav-item ${activeNav === "results" ? "active" : ""}`} onClick={() => navigateTo("results-section", "results")}><span className="nav-icon">✓</span>Résultat et passation</button>}
        </nav>
        <div className="sidebar-bottom">
          <button className="nav-item" onClick={openConnection}><span className="nav-icon" aria-hidden="true">⚙</span>{isAuthenticated ? "Session" : "Connexion"}</button>
          {isAuthenticated && <button className="nav-item" onClick={() => void signOut()}><span className="nav-icon">↪</span>Se déconnecter</button>}
          <div className="operator-card"><div className="avatar">{currentActor?.actor_kind === "COLLABORATEUR" ? "CO" : "PA"}</div><div><strong>{currentActor ? roleLabel : "Utilisateur non connecté"}</strong><span>{currentActor ? `Membership ${currentActor.membership_state}` : "Authentification requise"}</span></div></div>
        </div>
      </aside>

      <main className="content">
        <header className="topbar">
          <div><div className="eyebrow">{currentActor?.tenant_slug} · {roleLabel}</div><h1>Accueil</h1><p className="lede">Voici ce qui demande votre attention maintenant, dans votre périmètre autorisé.</p></div>
          <div className="top-actions"><div className="secure-pill"><span className="status-dot" />Données confidentielles</div><button className="refresh-button" onClick={() => void refreshCases()} disabled={loading}><span>↻</span> Actualiser</button></div>
        </header>

        {message && <div className={`notice ${message.tone}`} role={message.tone === "error" ? "alert" : "status"}><span aria-hidden="true">{message.tone === "success" ? "✓" : "!"}</span>{message.text}</div>}
        {resumePending && <div className="notice warning" role="status"><span>!</span>Reprise du dernier état confirmé en cours ; aucune donnée nouvelle n’est considérée comme confirmée avant le rechargement.</div>}

        <section className="section-block home-section" id="overview-section" aria-labelledby="home-title">
          <div className="section-heading">
            <div><span className="section-kicker">PREMIER ACCUEIL COMPOSÉ</span><h2 id="home-title">Bonjour. Voici votre point de reprise.</h2></div>
            <span className="count-pill">{loading ? "Actualisation…" : `${cases.length} affaire${cases.length > 1 ? "s" : ""}`}</span>
          </div>
          <div className="home-grid">
            <article className="home-card home-primary">
              <span className="section-kicker">À FAIRE MAINTENANT</span>
              <h3>{primaryAction?.title ?? (selectedCase ? `Reprendre ${selectedCase.work_label}` : isPatron ? "Créer votre première Affaire" : "Aucune Affaire assignée")}</h3>
              <p>{primaryAction?.why_now ?? (selectedCase ? `Dernier état confirmé : ${selectedCase.commercial_stage} · ${selectedCase.case_lifecycle}.` : isPatron ? "Commencez par définir le périmètre connu. Les compléments viendront au moment utile." : "Aucune action métier n’est disponible dans votre périmètre actuel.")}</p>
              {(primaryAction || selectedCase || isPatron) && <button className="primary-button" type="button" onClick={openHomePrimaryAction}>{primaryAction?.recommended_action ?? (selectedCase ? "Ouvrir l’Affaire" : "Créer une Affaire")} <span>→</span></button>}
            </article>
            <article className="home-card">
              <span className="section-kicker">À SURVEILLER</span>
              {watchItems.length > 0 ? <div className="home-list">{watchItems.map((action) => <div key={action.action_id}><strong>{action.title}</strong><span>{action.why_now}</span></div>)}</div> : selectedCase && selectedCase.dce_availability !== "AVAILABLE" ? <div className="home-list"><div><strong>Lecture DCE non disponible</strong><span>État confirmé : {selectedCase.dce_availability}.</span></div></div> : <p>Aucun point à surveiller n’est disponible dans les projections actuelles.</p>}
            </article>
            <article className="home-card">
              <span className="section-kicker">ÉVÉNEMENTS RÉCENTS</span>
              {journal.length > 0 ? <div className="home-list">{journal.slice(0, 3).map((entry) => <div key={entry.record_id}><strong>{entry.event_type}</strong><span>{entry.resulting_state} · {formatDate(entry.recorded_at)}</span></div>)}</div> : <p>Aucun événement d’affectation autorisé n’est disponible.</p>}
              <small>Lire cet historique ne ferme aucune action métier.</small>
            </article>
          </div>
        </section>

        {isPatron && <TeamAccessPanel key={JSON.stringify(["team-access",caseReadOwnerKey,selectedCase?.case_id,selectedCase?.aggregate_revision])} api={api} caseId={selectedCase?.case_id} caseRevision={selectedCase?.aggregate_revision} />}
        {isPatron && <CreateCasePanel onCreate={createCase} disabled={!businessReady} />}

        {isPatron && <div id="library-section">
          <EnterpriseLibraryPanel
          enterpriseCompany={enterpriseCompany}
          enterpriseCapabilities={enterpriseCapabilities}
          enterpriseCapabilityForm={enterpriseCapabilityForm}
          enterpriseCapabilityVersionForm={enterpriseCapabilityVersionForm}
          enterpriseCompanyForm={enterpriseCompanyForm}
          enterpriseDocumentForm={enterpriseDocumentForm}
          enterpriseFile={enterpriseFile}
          enterpriseUploading={enterpriseUploading}
          enterpriseVerificationDocumentId={enterpriseVerificationDocumentId}
          enterpriseVerificationOutcome={enterpriseVerificationOutcome}
          enterpriseVerificationReason={enterpriseVerificationReason}
          setEnterpriseCapabilityForm={setEnterpriseCapabilityForm}
          setEnterpriseCapabilityVersionForm={setEnterpriseCapabilityVersionForm}
          setEnterpriseCompanyForm={setEnterpriseCompanyForm}
          setEnterpriseDocumentForm={setEnterpriseDocumentForm}
          setEnterpriseFile={setEnterpriseFile}
          setEnterpriseVerificationDocumentId={setEnterpriseVerificationDocumentId}
          setEnterpriseVerificationOutcome={setEnterpriseVerificationOutcome}
          setEnterpriseVerificationReason={setEnterpriseVerificationReason}
          formatDate={formatDate}
          onCreateCompany={() => void createEnterpriseCompany()}
          onCreateCapability={() => void createEnterpriseCapability()}
          onAddCapabilityVersion={() => void addEnterpriseCapabilityVersion()}
          onUploadDocument={() => void uploadEnterpriseDocument()}
            onVerifyDocument={() => void verifyEnterpriseDocument()}
          />
          {currentActor?.actor_kind === "PATRON_ADMIN" && <CaseInterviewsPanel
            caseId={selectedCaseId}
            caseLabel={selectedCase?.work_label ?? ""}
            status={caseInterviews.status}
            interviews={caseInterviews.interviews}
            canManage={businessReady}
            onRefresh={caseInterviews.refresh}
            onRecordInterview={async (input) => { await api.recordCaseInterview(input); }}
          />}
          {activeNav === "library" && currentActor?.actor_kind === "PATRON_ADMIN" && <Suspense fallback={<p role="status">Chargement de l’applicabilité C13…</p>}>
            <TeachingApplicabilityPanel
              targetCaseId={selectedCaseId}
              targetCaseLabel={selectedCase?.work_label ?? ""}
              readStatus={caseTeachingApplicability.status}
              sources={caseTeachingApplicability.sources}
              applicabilities={caseTeachingApplicability.applicabilities}
              onRefresh={caseTeachingApplicability.refresh}
              onRecord={async (input) => { await api.recordCaseTeachingApplicability(input); }}
            />
          </Suspense>}
        </div>}

        {businessReady && currentActor?.actor_kind === "PATRON_ADMIN" && (
          <section className="section-block" id="pricing-section">
          <PricingPanel
            scenarioCreation={scenarioReading.creation}
            scenarioTransition={scenarioReading.transition}
            scenarios={scenarioReading.scenarios}
            scenariosLoading={scenarioReading.loading}
            scenariosError={scenarioReading.error}
            onRefreshScenarios={() => void scenarioReading.refresh()}
            formatMoney={formatMoney}
            selectedCaseId={selectedCaseId}
            reportId={reportId}
            pricingImportBatchId={pricingImport.pricingImportBatchId}
            pricingImportBatchRevision={pricingImport.pricingImportBatchRevision}
            pricingImportReportRevision={pricingImport.pricingImportReportRevision}
            pricingImportState={pricingImport.pricingImportState}
            pricingImportUnknownAction={pricingImport.pricingImportUnknownAction}
            pricingImportPreview={pricingImport.pricingImportPreview}
            pricingImportReloadState={pricingImport.pricingImportReloadState}
            pricingImportUploading={pricingImport.pricingImportUploading}
            pricingImportLoading={pricingImport.pricingImportLoading}
            pricingImportSubmitting={pricingImport.pricingImportSubmitting}
            setPricingImportBatchId={pricingImport.setPricingImportBatchId}
            setPricingImportBatchRevision={pricingImport.setPricingImportBatchRevision}
            setPricingImportReportRevision={pricingImport.setPricingImportReportRevision}
            onPreview={(file) => void pricingImport.previewPricingImport(file)}
            onRetryPreview={() => void pricingImport.retryPricingImportPreview()}
            onRetryCommit={() => void pricingImport.retryPricingImportCommit()}
            onReload={() => void pricingImport.reloadPricingImport()}
            onCommit={() => void pricingImport.commitPricingImport()}
            />
          <PricingPositionsPanel api={api} enabled={businessReady&&isPatron} caseId={selectedCaseId} batchId={pricingImport.pricingImportBatchId} ownerKey={analysisIntentOwnerKey} scopeKey={dceReadingScopeKey} pendingStore={positionPendingStore}/>
          <CapacityPanel sourceReadBlocked={dceOpening.pending || dceOpening.busy} api={api} enabled={businessReady&&isPatron} caseId={selectedCaseId} ownerKey={analysisIntentOwnerKey} scopeKey={JSON.stringify([dceReadingScopeKey,selectedDceVersion,selectedDceAvailability])} pendingStore={capacityPendingStore}/>
          <PartnerOfferPricesPanel
            api={api}
            caseId={selectedCaseId}
            enabled={businessReady && activeNav === "review"}
          />
          </section>
        )}

        {activeNav === "partners" && businessReady && <Suspense fallback={<p role="status">Chargement de C09…</p>}>
          <CasePartnerPanel
            caseId={selectedCaseId}
            caseLabel={selectedCase?.work_label ?? ""}
            status={casePartnerEvents.status}
            list={casePartnerEvents.list}
            onRequest={async (input) => { await api.recordCasePartnerRequest(input); }}
            onReceive={async (input) => { await api.recordCasePartnerReceipt(input); }}
            onDeclareEngagement={async (input) => { await api.declareCasePartnerEngagement(input); }}
            onRefresh={casePartnerEvents.refresh}
          />
        </Suspense>}

        <section className="hero-grid" id="preparation-section">
          <div className="hero-card"><div className="hero-copy"><span className="hero-kicker">CETTE SEMAINE</span><h2>Décider avec la<br /><strong>bonne information.</strong></h2><p>{currentActor?.actor_kind === "PATRON_ADMIN"
            ? "Retrouvez vos affaires actives et reprenez chaque chiffrage là où vous l’avez laissé."
            : "Retrouvez les affaires de votre périmètre et reprenez votre travail sur leurs sources courantes."}</p>
            {businessReady && currentActor?.actor_kind === "PATRON_ADMIN" ? (
              <button className="primary-button" onClick={() => document.getElementById("draft-section")?.scrollIntoView({ behavior: "smooth" })}>Ouvrir un chiffrage <span>→</span></button>
            ) : isCollaborator ? (
              <button className="primary-button" onClick={() => navigateTo("collaborator-wizard-section", "wizard")}>Reprendre ma préparation <span>→</span></button>
            ) : isPatron ? (
              <button className="primary-button" onClick={() => navigateTo("review-section", "review")}>Ouvrir mes affaires <span>→</span></button>
            ) : null}</div><div className="hero-orbit"><div className="orbit orbit-one" /><div className="orbit orbit-two" /><div className="orbit-core">AO<br /><small>V8</small></div></div></div>
          <div className="metric-stack"><div className="small-metric"><span className="metric-label">AFFAIRES ACTIVES</span><strong>{cases.length.toString().padStart(2, "0")}</strong><span className="metric-meta">dans votre périmètre</span></div><div className="small-metric"><span className="metric-label">ÉTAT DE LA CONNEXION</span><strong className={isAuthenticated ? "text-green" : "text-amber"}>{isAuthenticated ? "Prête" : isRestoring ? "Restauration…" : "À configurer"}</strong><span className="metric-meta">{baseUrl}</span></div></div>
        </section>

        <section className="section-block" id="review-section"><div className="section-heading"><div><span className="section-kicker">PORTEFEUILLE</span><h2>Mes affaires</h2></div><span className="count-pill">{cases.length} visible{cases.length > 1 ? "s" : ""}</span></div><div className="case-grid">{cases.length === 0 ? <div className="empty-card"><strong>Aucune affaire chargée</strong><p>Connectez-vous avec votre compte pour charger les affaires auxquelles vous avez accès.</p><button className="secondary-button" onClick={openConnection}>Configurer la connexion</button></div> : cases.map((item) => <button key={item.case_id} className={`case-card ${item.case_id === selectedCaseId ? "selected" : ""}`} onClick={() => setSelectedCaseId(item.case_id)}><div className="case-top"><span className="case-status">{item.dce_availability}</span><span className="case-arrow" aria-hidden="true">↗</span></div><h3>{item.work_label}</h3><p>{item.case_id}</p><div className="case-footer"><span>{item.commercial_stage}</span><span>{item.case_lifecycle}</span></div></button>)}</div>
          {resolutionScopeKey && <CaseResolutionPanel caseId={selectedCaseId} projection={caseResolution} loading={resolutionReading.loading} error={resolutionReading.error} onRefresh={() => void resolutionReading.refresh()} />}
          {isCollaborator && <CapabilityAssessmentsPanel caseId={selectedCaseId} projection={capabilityReading.projection} loading={capabilityReading.loading} error={capabilityReading.error} onRefresh={() => void capabilityReading.refresh()} />}
          {isCollaborator && <CapabilityCandidatesPanel caseId={selectedCaseId} scopeKey={candidateScopeKey} candidates={candidateReading.candidates} loading={candidateReading.loading} error={candidateReading.error} onRefresh={() => void candidateReading.refresh()} requirements={capabilityRequirementSources} dceSourceReady={Boolean(capabilityDceReading) && !dceKnowledge.loading} dceVersionId={capabilityDceReading?.dce.dce_version_id ?? null} proposal={capabilityProposal} />}
          {isPatron && caseResolution?.economic_coverage && <div className="economic-coverage" aria-label="Couverture économique de l’affaire"><div className="subheading"><strong>COUVERTURE ÉCONOMIQUE</strong><span>lecture sourcée · aucun feu vert implicite</span></div><div className="economic-coverage-grid"><div><span>Hypothèses</span><strong className={`coverage-state coverage-${caseResolution.economic_coverage.assumptions.state.toLowerCase()}`}>{caseResolution.economic_coverage.assumptions.state}</strong><small>{caseResolution.economic_coverage.assumptions.note}</small></div><div><span>Validité des devis</span><strong className={`coverage-state coverage-${caseResolution.economic_coverage.quote_validity.state.toLowerCase()}`}>{caseResolution.economic_coverage.quote_validity.state}</strong><small>{caseResolution.economic_coverage.quote_validity.note}</small></div><div><span>Capacité</span><strong className={`coverage-state coverage-${caseResolution.economic_coverage.capacity.state.toLowerCase()}`}>{caseResolution.economic_coverage.capacity.state}</strong><small>{caseResolution.economic_coverage.capacity.note}</small></div><div><span>Financement</span><strong className={`coverage-state coverage-${caseResolution.economic_coverage.financing.state.toLowerCase()}`}>{caseResolution.economic_coverage.financing.state}</strong><small>{caseResolution.economic_coverage.financing.note}</small></div></div></div>}</section>

        {isPatron && (
          <BoampOpportunityPanel
          key={analysisIntentOwnerKey}
          pending={boamp.pending}
          onResume={()=>void boamp.resume()}
          onOpenCase={id=>{void refreshCases(id).then(ok=>{if(ok&&caseReadOwnerRef.current===caseReadOwnerKey)setActiveNav("review");});}}
          observations={boamp.observations}
          selectedObservationId={boamp.selectedObservationId}
          qualificationForm={boamp.qualificationForm}
          loading={boamp.loading}
          qualifying={boamp.qualifying}
          qualifiedObservationIds={boamp.qualifiedObservationIds}
          creatingCase={boamp.creatingCase}
          sourceStatus={boamp.sourceStatus}
          onRefresh={() => void boamp.refreshObservations()}
          onSelect={boamp.selectObservation}
          onDecisionChange={boamp.setDecision}
          onReasonChange={boamp.setReason}
            onQualify={() => void boamp.qualifySelected()}
            onCreateCase={() => void boamp.createCaseFromSelected()}
            onManualEntry={() => navigateTo("create-case-section", "create-case")}
          />
        )}

        <DceKnowledgePanel
          selectedCaseId={selectedCaseId}
          sourceReadBlocked={dceOpening.pending || dceOpening.busy}
          reading={dceKnowledge.reading}
          results={dceKnowledge.results}
          query={dceKnowledge.query}
          loading={dceKnowledge.loading}
          searching={dceKnowledge.searching}
          onQueryChange={dceKnowledge.setQuery}
          onLoad={() => { if (!dceOpening.pending && !dceOpening.busy) void dceKnowledge.loadReading(); }}
          onSearch={() => { if (!dceOpening.pending && !dceOpening.busy) void dceKnowledge.searchKnowledge(); }}
          onResetSearch={dceKnowledge.resetSearch}
        />

        <CaseAnalysisSummaryPanel key={JSON.stringify([dceReadingScopeKey,selectedCaseId,analysisVersion])} api={api} dossierPendingIntents={analysisDossierPending} pendingIntents={analysisPendingIntents} intentScope={JSON.stringify([analysisIntentOwnerKey,selectedCaseId])} sourceReadBlocked={dceOpening.pending || dceOpening.busy} allowed={analysisAllowed} caseId={selectedCaseId} dceVersionId={analysisVersion} summary={caseAnalysis.summary} loading={caseAnalysis.loading} error={caseAnalysis.error} onRefresh={() => void caseAnalysis.refresh()} />

        {currentActor?.actor_kind === "PATRON_ADMIN" && selectedCase && !selectedCase.consultation_id &&
          <ConsultationOpeningPanel key={JSON.stringify([caseReadOwnerKey, selectedCase.case_id, selectedCase.aggregate_revision])}
            api={api} caseId={selectedCase.case_id} caseRevision={selectedCase.aggregate_revision}
            onLinked={() => refreshCases(selectedCase.case_id)} />}

        {isPatron && <DceOpeningPanel
          selectedCase={selectedCase}
          canReplace={currentActor?.actor_kind === "PATRON_ADMIN"}
          pending={dceOpening.pending}
          uploadRejected={dceOpening.uploadRejected}
          onDismissRejectedUpload={dceOpening.dismissRejectedUpload}
          pendingVersionId={dceOpening.pendingVersionId}
          pendingPredecessorId={dceOpening.pendingPredecessorId}
          pendingPredecessorRevision={dceOpening.pendingPredecessorRevision}
          pendingCorpusHash={dceOpening.pendingCorpusHash}
          replacementReason={dceOpening.replacementReason}
          replacementConfirmed={dceOpening.replacementConfirmed}
          onReplacementReasonChange={dceOpening.setReplacementReason}
          onReplacementConfirmedChange={dceOpening.setReplacementConfirmed}
          consultation={dceOpening.consultation}
          dceVersionMetadata={dceOpening.dceVersionMetadata}
          inventory={dceOpening.inventory}
          loading={dceOpening.loading}
          busy={dceOpening.busy}
          sourceChannel={dceOpening.sourceChannel}
          file={dceOpening.file}
          files={dceOpening.files}
          onFilesChange={dceOpening.setFiles}
          step={dceOpening.step}
          onSourceChannelChange={dceOpening.setSourceChannel}
          onFileChange={dceOpening.setFile}
          onOpen={() => void dceOpening.openSpace()}
          onAdmit={() => void dceOpening.admitSelectedFile()}
        />}

        {isAuthenticated && <MfaPanel api={api} setMessage={setMessage} onAuthenticationChanged={refreshActor} />}
        {isPatron && <PreparationReviewPanel workingStore={buyerDocxPendingStore} key={JSON.stringify(["preparation-review", analysisIntentOwnerKey, selectedCaseId])} api={api} setMessage={setMessage} ownerKey={analysisIntentOwnerKey} caseId={selectedCaseId} />}

        {isCollaborator && selectedCase && <PreparationOpeningPanel
          key={JSON.stringify([caseReadOwnerKey,selectedCase.case_id,selectedCase.applicable_dce_version_id,selectedCase.aggregate_revision])}
          api={api} caseId={selectedCase.case_id} onOpened={target=>{
            if(caseReadOwnerRef.current!==caseReadOwnerKey||target.caseId!==selectedCaseId)return;
            setWizardCaseId(target.caseId);setWizardPackageId(target.packageId);setPreparationOpening(target);
            navigateTo("collaborator-wizard-section","wizard");
          }} />}

        <CollaboratorWizardPanel
          requirementSourceApi={api}
          taskCreationTools={isCollaborator?{api,sourceCurrent:Boolean(wizardPackage && selectedCase?.case_id===wizardPackage.case_id && selectedCase.applicable_dce_version_id===wizardPackage.dce_version_id && dceKnowledge.reading?.case_id===wizardPackage.case_id && dceKnowledge.reading.dce_freshness==="CURRENT" && dceKnowledge.reading.dce.dce_version_id===wizardPackage.dce_version_id),onCreated:id=>{setWizardTaskId(id);void loadCollaboratorWizard(false);}}:undefined}
          buyerDocxTools={{api,store:buyerDocxPendingStore,onRecorded:()=>loadCollaboratorWizard(false)}}
          wizardCaseId={wizardCaseId}
          wizardPackageId={wizardPackageId}
          wizardPackage={wizardPackage}
          wizardTasks={wizardTasks}
          wizardTaskId={wizardTaskId}
          wizardResultText={wizardResultText}
          wizardOutcome={wizardOutcome}
          wizardSnapshotId={wizardSnapshotId}
          wizardTransmissionId={wizardTransmissionId}
          wizardSnapshotReceipt={wizardSnapshotReceipt}
          wizardTransmissionReceipt={wizardTransmissionReceipt}
          wizardSnapshotBusy={wizardSnapshotBusy}
          wizardTransmissionBusy={wizardTransmissionBusy}
          wizardSnapshotRetryPending={wizardSnapshotRetryPending}
          wizardSnapshotSelection={wizardSnapshotSelection}
          wizardSnapshotAnnexes={wizardSnapshotAnnexes}
          wizardTransmissionRetryPending={wizardTransmissionRetryPending}
          canCreateWizardSnapshot={canCreateWizardSnapshot}
          canTransmitWizardSnapshot={canTransmitWizardSnapshot}
          wizardPreviewDocumentId={wizardPreviewDocumentId}
          wizardPreviewContent={wizardPreviewContent}
          wizardDocumentBusy={wizardDocumentBusy}
          taskWorkflow={wizardTaskWorkflow}
          wizardDocumentKind={wizardDocumentKind}
          wizardResponsePlan={wizardResponsePlan}
          canSaveWizardResponsePlan={canSaveWizardResponsePlan}
          isWizardResponsePlanCurrent={isWizardResponsePlanCurrent}
          canCreateWizardResponseDraft={canCreateWizardResponseDraft}
          canCreateWorkingResponseDraft={isCollaborator && canCreateWorkingResponseDraft}
          isWorkingResponsePlanCurrent={isCollaborator && isWorkingResponsePlanCurrent}
          canRetryWizardResponseDraft={canRetryWizardResponseDraft}
          onChangeResponsePlanItem={setWizardResponsePlanItem}
          onCreateResponsePlan={() => void createWizardResponsePlan()}
          onRetryResponsePlan={() => void retryWizardResponsePlan()}
          onReadResponsePlan={() => void readWizardResponsePlan()}
          setWizardDocumentKind={setWizardDocumentKind}
          setWizardCaseId={setWizardCaseId}
          setWizardPackageId={setWizardPackageId}
          setWizardTaskId={setWizardTaskId}
          setWizardResultText={setWizardResultText}
          setWizardOutcome={setWizardOutcome}
          setWizardSnapshotId={setWizardSnapshotId}
          setWizardTransmissionId={setWizardTransmissionId}
          onLoad={() => void loadCollaboratorWizard()}
          onClaimTask={() => void claimWizardTask()}
          onRecordResult={() => recordWizardTaskResult()}
          onCompleteTask={() => void completeWizardTask()}
          onEvaluateReadiness={() => void evaluateWizardReadiness()}
          onGenerateDocument={() => void generateWizardDocument()}
          contributionOwnerKey={analysisIntentOwnerKey}
          onCreateResponseDraft={(contributions,working) => void createWizardResponseDraft(contributions,working)}
          onRetryResponseDraft={() => void retryWizardResponseDraft()}
          onCreateSnapshot={(selection,annexes,justification) => void createWizardSnapshot(selection,annexes,justification)}
          onTransmitSnapshot={() => void transmitWizardSnapshot()}
          onPreviewDocument={(documentId) => void previewWizardDocument(documentId)}
          onDownloadDocument={(documentId) => void downloadWizardDocument(documentId)}
          onLoadTaskWorkflow={() => void loadWizardTaskWorkflow()}
          onCreateInformationRequest={(input) => void createWizardInformationRequest(input)}
          onRecordInformationResponse={(requestId, input) => void recordWizardInformationResponse(requestId, input)}
          onDeclareTaskBlocker={(input) => void declareWizardTaskBlocker(input)}
          onResolveTaskBlocker={(blockerId, input) => void resolveWizardTaskBlocker(blockerId, input)}
        />

        {isPatron && (
          <PatronCockpitPanel
          assignments={assignments}
          selectedAssignmentId={selectedAssignmentId}
          journal={journal}
          interactions={interactions}
            onSelectAssignment={(assignment) => void selectAssignment(assignment)}
          />
        )}

        <CommitmentCardPanel sourceReadBlocked={dceOpening.pending || dceOpening.busy || analysisActPending} api={api} enabled={businessReady&&isPatron} caseId={selectedCaseId} actorId={currentActor?.actor_id??""} ownerKey={analysisIntentOwnerKey} scopeKey={JSON.stringify([dceReadingScopeKey,analysisVersion])} dceVersionId={analysisVersion} pendingStore={commitmentPendingStore} onDecisionChanged={commitmentDecisionChanged} onOpenAnalysis={()=>navigateTo("case-analysis-summary-section","dce")}/>

        {isPatron && (
          <PatronDecisionPanel
            decisionDossier={!commitmentLocked&&decisionDossier?.case_id===selectedCaseId?decisionDossier:null}
            postReceptionObligations={postReceptionObligations.items}
            contractExecutionEvidence={contractExecutionEvidence.items}
            contractExecutionEvidenceTimeline={contractExecutionEvidence.timeline}
            contractExecutionEvidenceStatus={contractExecutionEvidence.status}
            formatDate={formatDate}
            canManage={!commitmentLocked&&currentActor?.actor_kind === "PATRON_ADMIN"}
            onCreateDecision={() => void createDecision()}
            onFreezeContext={(input) => void freezeDecisionContext(input)}
            onResolveCondition={(conditionId, input) =>
              void resolveDecisionCondition(conditionId, input)
            }
            onFinalize={(input) => void finalizeDecision(input)}
            contractBaselineImpacts={contractBaselineImpacts.items}
            onLinkContractEvidence={linkDecisionConditionEvidence}
          />
        )}

        {currentActor?.actor_kind === "PATRON_ADMIN" && (
          <BusinessMethodProfilePanel
            companyId={enterpriseCompany?.company_id ?? ""}
            caseId={selectedCaseId}
            canManage
            manager={businessMethodProfile}
          />
        )}

        {isPatron && (
          <DecisionCrossChecksPanel
            caseId={selectedCaseId}
            crossings={decisionCrossChecks.crossings}
            contradictions={decisionCrossChecks.contradictions}
            loading={decisionCrossChecks.loading}
            onRefresh={() => void decisionCrossChecks.refresh()}
          />
        )}

        {isPatron && (
          <DceContractRiskSignalsPanel
            caseId={selectedCaseId}
            signals={dceContractRiskSignals.signals}
            loading={dceContractRiskSignals.loading}
            registeringObservationId={dceContractRiskSignals.registeringObservationId}
            canManage={currentActor?.actor_kind === "PATRON_ADMIN"}
            onRefresh={() => void dceContractRiskSignals.refresh()}
            onRegister={(signal, input) => void registerDceContractRiskSignal(signal, input)}
          />
        )}

        {isPatron && (
          <DecisionRisksPanel
            caseId={selectedCaseId}
            risks={decisionRisks.risks}
            loading={decisionRisks.loading}
            transitioningRiskId={decisionRisks.transitioningRiskId}
            canManage={currentActor?.actor_kind === "PATRON_ADMIN"}
            onRefresh={() => void decisionRisks.refresh()}
            onTransition={(risk, input) => void transitionDecisionRisk(risk, input)}
          />
        )}

        {isPatron && (
          <RegulatoryProfilesPanel
            caseId={selectedCaseId}
            profiles={regulatoryProfiles.profiles}
            loading={regulatoryProfiles.loading}
            onRefresh={() => void regulatoryProfiles.refresh()}
          />
        )}

        {currentActor?.actor_kind === "PATRON_ADMIN" && (
          <ContractBaselineImpactsPanel
            caseId={selectedCaseId}
            items={contractBaselineImpacts.items}
            reviews={contractProofReviews.reviews}
            requirements={dceKnowledge.reading?.requirements ?? []}
            loading={contractBaselineImpacts.loading}
            canManage={currentActor?.actor_kind === "PATRON_ADMIN"}
            onRefresh={() => void contractBaselineImpacts.refresh()}
            onRecord={recordContractBaselineImpact}
          />
        )}

        {businessReady && selectedCaseId && currentActor?.actor_kind=== "PATRON_ADMIN" && <CashSchedulePanel sourceReadBlocked={dceOpening.pending || dceOpening.busy} api={api} caseId={selectedCaseId} ownerKey={analysisIntentOwnerKey} scopeKey={JSON.stringify([dceReadingScopeKey,selectedDceVersion,selectedDceAvailability])} pendingStore={cashPendingStore}/>}
        {businessReady && selectedCaseId && currentActor?.actor_kind=== "PATRON_ADMIN" && <CaseClosurePanel sourceReadBlocked={dceOpening.pending || dceOpening.busy} api={api} caseId={selectedCaseId} ownerKey={analysisIntentOwnerKey} scopeKey={JSON.stringify([dceReadingScopeKey,selectedDceVersion,selectedDceAvailability])} pendingStore={closurePendingStore}/>}
        {isPatron && !paymentCycles.loading && <PaymentCyclePanel cycles={paymentCycles.cycles} reviews={paymentCycleReviews.reviews} unknownAudit={paymentUnknownAudit.audit} ownerAct={paymentUnknownAuditOwnerAct.act} rejectionReview={paymentCollectionRejectionReview.review} onRejectionReview={async (input) => { await api.recordPaymentCollectionRejectionReview(selectedCaseId, input); paymentCollectionRejectionReview.refresh(); }} onOwnerAct={async (input) => { await api.recordPaymentUnknownAuditOwnerAct(selectedCaseId, input); paymentUnknownAuditOwnerAct.refresh(); }} onCreate={async (input) => { await api.recordPaymentCycle(selectedCaseId, input); await paymentCycles.refresh(); paymentUnknownAudit.refresh(); }} onReview={async (cycleId, input) => { await api.recordPaymentCycleReview(cycleId, input); paymentCycleReviews.refresh(); paymentUnknownAudit.refresh(); }} onQualify={async (cycleId, input) => { await api.qualifyPaymentCycle(selectedCaseId, cycleId, input); await paymentCycles.refresh(); }} />}
        {isPatron && <ContractInstrumentVersionsPanel caseId={selectedCaseId} versions={contractInstrumentVersions.items} supersessions={contractInstrumentVersions.supersessions} status={contractInstrumentVersions.status} canManage={currentActor?.actor_kind === "PATRON_ADMIN"} onCreate={async (caseId, input) => { await api.recordContractInstrumentVersion(caseId, input); if (caseId === selectedCaseId) contractInstrumentVersions.refresh(); }} onDeclareSupersession={async (caseId, input) => { await api.declareContractInstrumentSupersession(caseId, input); if (caseId === selectedCaseId) { contractInstrumentVersions.refresh(); contractExecutionEvidence.refresh(); } }} />}
        {isPatron && <ContractExecutionEvidenceRequalificationPanel caseId={selectedCaseId} acts={contractExecutionEvidence.items} versions={contractInstrumentVersions.items} supersessions={contractInstrumentVersions.supersessions} requalifications={contractExecutionEvidence.requalifications} status={contractExecutionEvidence.status} canManage={currentActor?.actor_kind === "PATRON_ADMIN"} onRecord={async (caseId, input) => { await api.recordContractExecutionEvidenceRequalification(caseId, input); if (caseId === selectedCaseId) contractExecutionEvidence.refresh(); }} />}

        {isPatron && (
          <DecisionRiskRequirementsPanel
            caseId={selectedCaseId}
            links={decisionRiskRequirements.links}
            nextCursor={decisionRiskRequirements.nextCursor}
            selectedLinkId={decisionRiskRequirements.selectedLinkId}
            pricingItems={decisionRiskRequirements.pricingItems}
            search={decisionRiskRequirements.search}
            loading={decisionRiskRequirements.loading}
            searching={decisionRiskRequirements.searching}
            formatDate={formatDate}
            onRefresh={() => void decisionRiskRequirements.refresh()}
            onLoadMore={() => void decisionRiskRequirements.loadMore()}
            onSelectLink={decisionRiskRequirements.setSelectedLinkId}
            onSearchChange={decisionRiskRequirements.setSearch}
            onReconcilePricing={() => void decisionRiskRequirements.reconcilePricing()}
          />
        )}

        {isPatron && (
          <SubmissionWorkspace
            caseId={selectedCaseId}
            key={JSON.stringify([dceReadingScopeKey, selectedCaseId])}
            api={api}
            setMessage={setMessage}
          />
        )}

        {businessReady && currentActor?.actor_kind === "PATRON_ADMIN" && (
          <FinancialDraftPanel
            reportPicker={<FinancialReportPicker
              key={JSON.stringify([analysisIntentOwnerKey,selectedCaseId])}
              api={api}
              caseId={selectedCaseId}
              locked={scenarioReading.creation.locked || loadingDraft || ["PUBLISHING","UNKNOWN"].includes(financialDraft.publicationState)}
              refreshKey={JSON.stringify([reportId,draft?.aggregate_revision,financialDraft.publishedReport?.aggregate_revision])}
              onOpen={option=>{if(!scenarioReading.creation.locked)void financialDraft.openReport(option);}}
            />}
            scenarioSourceLocked={scenarioReading.creation.locked}
          cases={cases}
          selectedCaseId={selectedCaseId}
          setSelectedCaseId={setSelectedCaseId}
          reportId={reportId}
          setReportId={setReportId}
          draft={draft}
          publishedReport={financialDraft.publishedReport}
          publicationState={financialDraft.publicationState}
          publicationRevision={financialDraft.publicationRevision}
          publicationExpectedRevision={financialDraft.publicationExpectedRevision}
          publicationError={financialDraft.publicationError}
          publishedReadError={financialDraft.publishedReadError}
          publicationLocked={financialDraft.publicationLocked}
          publishReport={() => void financialDraft.publishReport()}
          loadPublishedReport={() => void financialDraft.loadPublishedReport()}
          loadingDraft={loadingDraft}
          lineForm={lineForm}
          setLineForm={setLineForm}
          summaryCards={summaryCards}
          createDraft={() => void createDraft()}
          loadDraft={() => void loadDraft()}
          submitLine={submitLine}
          formatMoney={formatMoney}
          formatDate={formatDate}
            categoryLabel={categoryLabel}
          />
        )}

        {businessReady && currentActor?.actor_kind === "PATRON_ADMIN" && selectedCaseId && (
          <BuyerPriceDraftsPanel api={api} nativeGenerationIntents={nativePriceGenerationIntents} releaseIntents={buyerPriceReleaseIntents} caseId={selectedCaseId} report={financialDraft.publishedReport?.case_id === selectedCaseId ? financialDraft.publishedReport : null} ownerKey={analysisIntentOwnerKey}/>
        )}

        {businessReady && (currentActor?.actor_kind === "PATRON_ADMIN" || currentActor?.actor_kind === "COLLABORATEUR") && selectedCaseId && (
          <CaseHandoverPanel
            sourceReadBlocked={dceOpening.pending || dceOpening.busy}
            scopeKey={JSON.stringify([dceReadingScopeKey,selectedDceVersion,selectedDceAvailability])}
            api={api}
            caseId={selectedCaseId}
            canManage={currentActor.actor_kind === "PATRON_ADMIN"}
            canReceive={currentActor.actor_kind === "COLLABORATEUR" && currentActor.operational_profile === "RESPONSABLE"}
            ownerKey={analysisIntentOwnerKey}
            pendingStore={handoverPendingStore}
          />
        )}
        {businessReady && selectedCaseId && (currentActor?.actor_kind==='PATRON_ADMIN'||currentActor?.actor_kind==='COLLABORATEUR'&&currentActor.operational_profile==='RESPONSABLE')&&<CaseContractChangePanel sourceReadBlocked={dceOpening.pending || dceOpening.busy} scopeKey={JSON.stringify([dceReadingScopeKey,selectedDceVersion,selectedDceAvailability])} api={api} caseId={selectedCaseId} versions={contractInstrumentVersions.items} canManage={currentActor.actor_kind==='PATRON_ADMIN'} ownerKey={analysisIntentOwnerKey} pendingStore={changePendingStore}/>}


        {currentActor?.actor_kind === "PATRON_ADMIN" && <div id="results-section">
          <CaseOutcomePanel
            caseId={selectedCaseId}
            canManage={currentActor.actor_kind === "PATRON_ADMIN"}
            status={caseExecutionResults.status}
            data={caseExecutionResults.data}
            rex={caseRex.rex ?? []}
            onRefresh={async () => { await caseExecutionResults.refresh(); await caseRex.refresh(); }}
            onRecordOutcome={async (input) => { await api.recordCaseOutcome(input); }}
            onRecordOrder={async (input) => { await api.recordCaseOrder(input); }}
            onRecordP6={async (orderId, input) => { await api.recordCaseP6Control(orderId, input); }}
            onRecordP7={async (p6Id, input) => { await api.recordCaseP7Result(p6Id, input); }}
            onRecordRex={async (p7ResultId, input) => { await api.recordCaseRex(p7ResultId, input); }}
          />
        </div>}

        <footer className="footer"><span>SMART_AO V8</span><span>Architecture sécurisée · Tenant-scoped · Auditée</span><span>API {baseUrl}</span></footer>
      </main>

      {showConnection && <div className="modal-backdrop" role="presentation" onMouseDown={(event) => { if (event.currentTarget === event.target) closeConnection(); }}><form ref={connectionDialogRef} className="connection-modal" role="dialog" aria-modal="true" aria-labelledby="connection-modal-title" aria-describedby="connection-modal-description" onSubmit={saveConnection}><div className="modal-top"><div><span className="section-kicker">CONFIGURATION</span><h2 id="connection-modal-title">Connexion au backend</h2></div><button type="button" className="close-button" aria-label="Fermer la configuration de connexion" onClick={closeConnection}>×</button></div><p id="connection-modal-description">La session utilise un cookie de renouvellement HttpOnly et un jeton d’accès conservé uniquement en mémoire.</p><label><span>URL API</span><input required value={baseUrl} onChange={(event) => setBaseUrl(event.target.value)} /></label><div className={`readiness-indicator readiness-${backendReadinessState}`} role="status"><strong>{backendReadinessState === "checking" ? "Vérification en cours…" : backendReadinessState === "ready" ? "Backend prêt" : backendReadinessState === "not_ready" ? "Backend non prêt" : backendReadinessState === "error" ? "Backend inaccessible" : "Backend non vérifié"}</strong>{backendReadiness && <small>PostgreSQL : {backendReadiness.checks.database} · ClamAV : {backendReadiness.checks.clamav}</small>}</div><label><span>Email</span><input required type="email" autoComplete="username" value={loginEmail} onChange={(event) => setLoginEmail(event.target.value)} /></label><label><span>Tenant ID</span><input required value={tenantId} onChange={(event) => setTenantId(event.target.value)} /></label><label><span>Mot de passe</span><input required type="password" autoComplete="current-password" value={loginPassword} onChange={(event) => setLoginPassword(event.target.value)} /></label><button className="primary-button" type="submit">Se connecter <span aria-hidden="true">→</span></button></form></div>}
    </div>
  );
}

export default App;
