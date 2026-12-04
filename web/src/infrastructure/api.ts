import type {NativeTemplateCatalog,NativeTemplateInspection,NativePriceCatalog,NativePriceView,NativePriceInput,NativePriceReceipt} from "../features/draft/nativePriceTypes";
import type {WorkingBuyerReading,WorkingBuyerWriteInput} from "../shared/types";
import type {BuyerPriceCommercialReviewContext} from "../features/draft/buyerPriceTypes";
import type {BuyerPriceReleaseInput, BuyerPriceReleaseReceipt, BuyerPriceReleaseActs} from "../features/draft/buyerPriceTypes";
import type {BuyerPricePreview, BuyerPricePreviewInput, BuyerPriceDraftCatalog, BuyerPriceDraftVersion, SaveBuyerPriceDraftInput, BuyerPriceDraftReceipt} from "../features/draft/buyerPriceTypes";
import type { PreparationEntry, PreparationReadinessInput } from "../features/wizard/preparationOpeningTypes";
import type {FinancialReportOptions} from "../features/draft/financialReportTypes";
import type {CashView} from "../features/pricing/cashScheduleTypes";
import type { SubmissionFinalControl, SubmissionSignatureIntentMetadata } from "../shared/types";
import type { ResponseCoverage } from "../shared/types";
import type {ClosureDossier, ClosureOperation, ClosureReceipt} from "../features/decision/closureTypes";
import type {OperationalChangeView} from "../shared/types";
import type {AnalysisDossierHistoryPage,AnalysisDossierInput,AnalysisDossierReceipt,AnalysisAssessmentInput,AnalysisAssessmentReceipt} from "../shared/types";
import type {CardDecision} from "../features/decision/commitmentTypes";
import type {
  AssignedCase,
  TeamMemberOption,
  InvitationReceipt,
  TeamScopeAmendInput,
  TeamAssignmentInput,
  ConsultationOpeningInput,
  CaseConsultationOption,
  CaseConsultationLinkInput,

  HandoverContractOptions,
  AcknowledgeHandoverInput,
  CaseAnalysisSummary,
  CapabilityAssessments,
  CapabilityCandidate,
  ProposeCapabilityInput,
  CaseResolution,
  CreateCaseInput,
  CreateCaseResponse,
  HandoverInput,
  HandoverReceipt,
  AuthSession,
  CurrentActor,
  BackendReadiness,
  CommandReceipt,
  DraftReport,
  PublishedFinancialReport,
  FinancialReportPublicationReceipt,
  FinancialCategory,
  PatronAssignment,
  PatronAssignmentInteractions,
  PatronAssignmentJournalItem,
  PatronAction,
  PatronDecisionDossier,
  PricingScenario,
  CreatePricingScenarioInput,
  PricingScenarioCreationReceipt,
  PricingScenarioStateChangeInput,
  PricingScenarioTransitionReceipt,
  SubmissionEvidenceReceipt,
  SubmissionEvidenceProjection,
  SubmissionPackageReceipt,
  SubmissionMode,
  SubmissionPackageAuthorizationReceipt,
  SubmissionPackageManifestProjection,
  SubmissionSignatureProjection,
  SubmissionSignatureReceipt,
  CollaboratorTaskList,
  CollaboratorTaskWorkflow,
  CreateInformationRequestInput,
  RecordInformationResponseInput,
  DeclareTaskBlockerInput,
  ResolveTaskBlockerInput,
  TotpEnrollment,
  TotpStepUpResponse,
  PreparationReviewList,
  PreparationTransmissionList,
  CreatePreparationSnapshotInput,
  BuyerDocxInputs,
  CreateBuyerDocxResponseDraftInput,
  SelectedResponseDraft,
  TransmitPreparationSnapshotInput,
  PreparationResponsePlanList,
  PreparationResponseDraftList,
  RequestPreparationReviewInput,
  DecidePreparationReviewInput,
  AddPreparationCorrectionInput,
  CreateTechnicalResponseDraftInput,
  CreatePreparationResponsePlanInput,
  PreparationPackage,
  CommitPricingImportRequest,
  PricingImportCommitReceipt,
  PricingImportPreview,
  PricingImportBatchRead,
  EnterpriseCompany,
  BusinessMethodProfileAdoption,
  BusinessMethodProfileReceipt,
  BusinessMethodProfileVersions,
  AdoptBusinessMethodProfileInput,
  PublishBusinessMethodProfileInput,
  EnterpriseCompanyInput,
  EnterpriseDocumentUploadInput,
  EnterpriseDocumentVerificationInput,
  EnterpriseReceipt,
  EnterpriseUploadReceipt,
  EnterpriseCapability,
  EnterpriseCapabilityInput,
  EnterpriseCapabilityVersionInput,
  BoampObservation,
  BoampSourceStatus,
  BoampCaseCreationInput,
  BoampCaseCreationResponse,
  BoampQualificationInput,
  BoampQualificationReceipt,
  CaseDceReading,
  CaseExecutionCommandReceipt,
  CaseExecutionResults,
  CaseHandoverOfferOptions,
  CaseHandoverSnapshots,
  CaseHandoverSnapshotItem,
  CaseContractChangeEventList,
  CaseRexList,
  CaseInterviewList,
  CaseTeachingSources,
  CaseTeachingApplicabilityList,
  RecordCaseTeachingApplicabilityInput,
  CasePartnerEventList,
  RecordCasePartnerRequestInput,
  RecordCasePartnerReceiptInput,
  DeclareCasePartnerEngagementInput,
  PartnerOfferPriceList,
  DeclarePartnerOfferPriceInput,
  PartnerOfferScopeReviewList,
  RecordPartnerOfferScopeReviewInput,
  PartnerOfferLineComparisonList,
  RecordPartnerOfferLineComparisonInput,
  RecordCaseInterviewInput,
  RecordCaseOutcomeInput,
  RecordCaseHandoverInput,
  RecordCaseHandoverReceipt,
  RecordCaseContractChangeEventInput,
  RecordCaseContractChangeApplicabilityInput,
  RecordCaseContractChangeActionInput,
  RecordCaseContractChangeActionImpactRelationInput,
  RecordCaseContractChangeActionExecutionInput,
  PrepareCaseContractChangeEvidenceUploadInput,
  PrepareCaseContractChangeEvidenceUploadResponse,
  CaseContractChangeEvidenceUploadResponse,
  RecordCaseContractChangeExternalConfirmationInput,
  RecordCaseContractChangeEngagementLinkInput,
  RecordCaseContractChangeImpactDeclarationInput,
  RecordCaseRexInput,
  RecordCaseOrderInput,
  RecordCaseP6ControlInput,
  RecordCaseP7ResultInput,
  KnowledgeSearchResponse,
  CreateDecisionRequest,
  CreateDecisionResponse,
  FreezeDecisionContextRequest,
  FreezeDecisionContextResponse,
  ResolveDecisionConditionRequest,
  ResolveDecisionConditionResponse,
  RecordContractBaselineImpactInput,
  LinkDecisionConditionContractEvidenceInput,
  FinalizeGoNoGoDecisionRequest,
  FinalizeGoNoGoDecisionResponse,
  DecisionRiskRequirementPage,
  DecisionPricingReconciliationResponse,
  StructuredRiskProjection,
  StructuredRiskTreatmentResponse,
  TransitionStructuredRiskTreatmentInput,
  DceContractRiskSignalPage,
  RegulatoryProfilePage,
  ContractBaselineImpactPage,
  ContractProofReviewPage,
  ContractQueryExportAudit,
  PaymentCycle,
  PaymentCycleReview,
  PaymentUnknownAudit,
  PaymentUnknownAuditOwnerAct,
  PaymentCollectionRejectionReview,
  PostReceptionObligation,
  ContractExecutionEvidence,
  ContractExecutionEvidenceRequalification,
  ContractExecutionEvidenceTimelineEvent,
  ContractInstrumentVersion,
  ContractInstrumentSupersession,
  DeclareContractInstrumentSupersessionInput,
  RecordContractExecutionEvidenceInput,
  RecordContractExecutionEvidenceRequalificationInput,
  RecordContractInstrumentVersionInput,
  RegisterStructuredRiskInput,
  StructuredRiskRegistrationResponse,
  DecisionCctpPricingCrossingResponse,
  DecisionDocumentContradictionsResponse,
  ConsultationProjection,
  DceStagingPreparationReceipt,
  DceUploadReceipt,
  RegisterDceVersionReceipt,
  DceVersionMetadata,
  DceDocumentInventory,
  PrepareDceStagingInput,
  RegisterDceVersionInput,
  LinkCaseDceVersionInput,
  LinkCaseDceVersionReceipt,
} from "../shared/types";

const makeId = () => crypto.randomUUID();
export type FinancialCommandIdentity = { command_id: string; idempotency_key: string; correlation_id: string };

function readCookie(name: string): string | undefined {
  if (typeof document === "undefined") return undefined;
  const prefix = `${encodeURIComponent(name)}=`;
  const cookie = document.cookie
    .split("; ")
    .find((entry) => entry.startsWith(prefix));
  return cookie ? decodeURIComponent(cookie.slice(prefix.length)) : undefined;
}

function isAuthSession(value: unknown): value is AuthSession {
  if (typeof value !== "object" || value === null) return false;
  const candidate = value as Record<string, unknown>;
  return (
    typeof candidate.access_token === "string" &&
    candidate.token_type === "Bearer" &&
    typeof candidate.expires_in === "number"
  );
}

function apiError(status: number, body: unknown): Error & { status?: number; detail?: string; validationRejected?: boolean } {
  const detail = responseDetail(body);
  const error = new Error(
    detail ?? `La requête a échoué (${status}).`,
  ) as Error & { status?: number; detail?: string; validationRejected?: boolean };
  const errors = typeof body==='object'&&body!==null ? (body as {detail?:unknown}).detail : null;
  if(status===422&&Array.isArray(errors)&&errors.length>0&&errors.every(e=>typeof e==='object'&&e!==null&&Array.isArray(e.loc)&&typeof e.type==='string')) error.validationRejected=true;
  error.status = status;
  error.detail = detail;
  return error;
}

async function parseResponseBody(response: Response): Promise<unknown> {
  const body = await response.text();
  if (!body) return undefined;
  try {
    return JSON.parse(body);
  } catch {
    return undefined;
  }
}

function responseDetail(body: unknown): string | undefined {
  if (typeof body !== "object" || body === null || !("detail" in body)) {
    return undefined;
  }
  const detail = (body as { detail?: unknown }).detail;
  return typeof detail === "string" ? detail : undefined;
}

const REQUEST_TIMEOUT_MS = 30_000;

type SessionExpiredListener = () => void;

async function fetchWithTimeout(
  input: RequestInfo | URL,
  init: RequestInit,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<Response> {
  const controller = new AbortController();
  const timeoutId = globalThis.setTimeout(() => controller.abort(), timeoutMs);
  const abortFromCaller = () => controller.abort();
  init.signal?.addEventListener("abort", abortFromCaller, { once: true });
  try {
    return await fetch(input, { ...init, signal: controller.signal });
  } finally {
    globalThis.clearTimeout(timeoutId);
    init.signal?.removeEventListener("abort", abortFromCaller);
  }
}

function isReplayableBody(body: BodyInit | null | undefined): boolean {
  return (
    body === undefined ||
    body === null ||
    typeof body === "string" ||
    body instanceof FormData ||
    body instanceof Blob ||
    body instanceof ArrayBuffer ||
    body instanceof URLSearchParams
  );
}

export type ApiClient = ReturnType<typeof createApiClient>;

type CommandMetadata = {
  command_id?: string;
  idempotency_key?: string;
  correlation_id?: string;
  authorization_id?: string;
};

type TokenRefreshListener = (session: AuthSession) => void;

export function createApiClient(
  baseUrl: string,
  token: string,
  onTokenRefreshed?: TokenRefreshListener,
  onSessionExpired?: SessionExpiredListener,
) {
  const root = baseUrl.replace(/\/$/, "");
  let currentToken = token;
  let refreshPromise: Promise<AuthSession | null> | null = null;

  function csrfHeaders(): Record<string, string> | undefined {
    const csrfToken = readCookie("smart_ao_csrf");
    return csrfToken ? { "X-CSRF-Token": csrfToken } : undefined;
  }

  async function refreshSession(): Promise<AuthSession | null> {
    if (refreshPromise) return refreshPromise;
    refreshPromise = (async () => {
      const csrfToken = readCookie("smart_ao_csrf");
      if (!csrfToken) return null;
      const response = await fetchWithTimeout(`${root}/api/v1/auth/refresh`, {
        method: "POST",
        credentials: "include",
        headers: { Accept: "application/json", "X-CSRF-Token": csrfToken },
      });
      const parsed = await parseResponseBody(response);
      if (!response.ok || !isAuthSession(parsed)) return null;
      currentToken = parsed.access_token;
      onTokenRefreshed?.(parsed);
      return parsed;
    })().finally(() => {
      refreshPromise = null;
    });
    return refreshPromise;
  }

  async function request<T>(
    path: string,
    init: RequestInit = {},
    hasRetried = false,
  ): Promise<T> {
    const headers = new Headers(init.headers);
    if (hasRetried && headers.has("X-CSRF-Token")) {
      // Refresh rotates the cookie; the original request header is now stale.
      const csrfToken = readCookie("smart_ao_csrf");
      headers.delete("X-CSRF-Token");
      if (csrfToken) headers.set("X-CSRF-Token", csrfToken);
    }
    headers.set("Accept", "application/json");
    if (typeof init.body === "string") {
      headers.set("Content-Type", "application/json");
    }
    if (currentToken.trim()) {
      headers.set("Authorization", `Bearer ${currentToken.trim()}`);
    }

    const response = await fetchWithTimeout(`${root}${path}`, {
      ...init,
      credentials: "include",
      headers,
    });
    const parsed = await parseResponseBody(response);
    const canRetry =
      !hasRetried &&
      response.status === 401 &&
      path !== "/api/v1/auth/me" &&
      path !== "/api/v1/auth/login" &&
      path !== "/api/v1/auth/refresh" &&
      path !== "/api/v1/auth/logout" &&
      isReplayableBody(init.body);
    if (canRetry) {
      const refreshed = await refreshSession();
      if (refreshed) return request<T>(path, init, true);
      currentToken = "";
      onSessionExpired?.();
    }
    if (!response.ok) {
      throw apiError(response.status, parsed);
    }
    return parsed as T;
  }

  async function requestBlob(
    path: string,
    init: RequestInit = {},
    hasRetried = false,
  ): Promise<Blob> {
    const headers = new Headers(init.headers);
    headers.set("Accept", headers.get("Accept") ?? "application/octet-stream");
    if (currentToken.trim()) {
      headers.set("Authorization", `Bearer ${currentToken.trim()}`);
    }
    const response = await fetchWithTimeout(`${root}${path}`, {
      ...init,
      credentials: "include",
      headers,
    });
    if (response.status === 401 && !hasRetried) {
      const refreshed = await refreshSession();
      if (refreshed) return requestBlob(path, init, true);
      currentToken = "";
      onSessionExpired?.();
    }
    if (!response.ok) {
      const parsed = await parseResponseBody(response);
      throw apiError(response.status, parsed);
    }
    return response.blob();
  }

  async function login(input: {
    email: string;
    password: string;
    tenant_id: string;
  }): Promise<AuthSession> {
    const result = await request<AuthSession>("/api/v1/auth/login", {
      method: "POST",
      body: JSON.stringify(input),
    });
    currentToken = result.access_token;
    onTokenRefreshed?.(result);
    return result;
  }

  async function logout(): Promise<void> {
    const csrfToken = readCookie("smart_ao_csrf");
    await request<void>("/api/v1/auth/logout", {
      method: "POST",
      headers: csrfToken ? { "X-CSRF-Token": csrfToken } : undefined,
    });
    currentToken = "";
  }

  return {
    login,
    beginTotpEnrollment: () =>
      request<TotpEnrollment>("/api/v1/auth/mfa/totp/enroll", {
        method: "POST",
        headers: csrfHeaders(),
      }),
    confirmTotpEnrollment: (factorId: string, code: string) =>
      request<TotpStepUpResponse>("/api/v1/auth/mfa/totp/confirm", {
        method: "POST",
        headers: csrfHeaders(),
        body: JSON.stringify({ factor_id: factorId, code }),
      }),
    stepUpTotp: (code: string) =>
      request<TotpStepUpResponse>("/api/v1/auth/mfa/totp/step-up", {
        method: "POST",
        headers: csrfHeaders(),
        body: JSON.stringify({ code }),
      }),
    disableTotp: (code: string) =>
      request<void>("/api/v1/auth/mfa/totp/disable", {
        method: "POST",
        headers: csrfHeaders(),
        body: JSON.stringify({ code }),
      }),
    refresh: refreshSession,
    getCurrentActor: () => request<CurrentActor>("/api/v1/auth/me"),
    logout,
    getBackendReadiness: () => request<BackendReadiness>("/healthz/ready"),
    listAssignedCases: () => request<AssignedCase[]>("/api/v1/cases/assigned"),
    listCaseExecutionResults: (caseId: string) =>
      request<CaseExecutionResults>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/execution-results`),
    listCaseHandoverOfferOptions: (caseId: string) =>
      request<CaseHandoverOfferOptions>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/p7-handover-options`),
    listCaseHandoverContracts: (caseId: string) => request<HandoverContractOptions>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/p7-handover/contracts`),
    listCaseHandoverHistory: (caseId: string, before?:string) => request<CaseHandoverSnapshots>(`/api/v1/cases/${encodeURIComponent(caseId)}/p7-handover/history${before?`?before_snapshot_id=${encodeURIComponent(before)}`:""}`),
    acknowledgeCaseHandover: (caseId:string,snapshotId:string,input:AcknowledgeHandoverInput) => request<RecordCaseHandoverReceipt>(`/api/v1/cases/${encodeURIComponent(caseId)}/p7-handover/${encodeURIComponent(snapshotId)}/receipts`,{method:"POST",body:JSON.stringify(input)}),
    getCaseHandoverSnapshot: (caseId:string,snapshotId:string)=>request<CaseHandoverSnapshotItem>(`/api/v1/cases/${encodeURIComponent(caseId)}/p7-handover/${encodeURIComponent(snapshotId)}`),
    listCaseHandoverSnapshots: (caseId: string) =>
      request<CaseHandoverSnapshots>(`/api/v1/cases/${encodeURIComponent(caseId)}/p7-handover`),
    downloadCaseHandoverOffer: (caseId: string, snapshotId: string) =>
      requestBlob(`/api/v1/cases/${encodeURIComponent(caseId)}/p7-handover/${encodeURIComponent(snapshotId)}/offer-document`),
    recordCaseHandover: (caseId: string, input: RecordCaseHandoverInput) =>
      request<RecordCaseHandoverReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/p7-handover`, { method: "POST", body: JSON.stringify(input) }),
    listOperationalCaseContractChangeEvents:(caseId:string)=>request<{case_id:string;events:OperationalChangeView[];truncated:boolean}>(`/api/v1/cases/${encodeURIComponent(caseId)}/contract-change-events`),
    listCaseContractChangeEvents: (caseId: string) =>
      request<CaseContractChangeEventList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events`),
    recordCaseContractChangeEvent: (caseId: string, input: RecordCaseContractChangeEventInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseContractChangeApplicability: (caseId: string, eventId: string, input: RecordCaseContractChangeApplicabilityInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/applicability`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseContractChangeAction: (caseId: string, eventId: string, input: RecordCaseContractChangeActionInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/actions`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseContractChangeEngagementLink: (caseId: string, eventId: string, input: RecordCaseContractChangeEngagementLinkInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/engagement-links`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseContractChangeImpactDeclaration: (caseId: string, eventId: string, input: RecordCaseContractChangeImpactDeclarationInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/impact-declarations`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseContractChangeActionImpactRelation: (caseId: string, eventId: string, actionId: string, input: RecordCaseContractChangeActionImpactRelationInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/actions/${encodeURIComponent(actionId)}/impact-links`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseContractChangeActionExecution: (caseId: string, eventId: string, actionId: string, input: RecordCaseContractChangeActionExecutionInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/actions/${encodeURIComponent(actionId)}/execution-acts`, { method: "POST", body: JSON.stringify(input) }),
    prepareCaseContractChangeEvidenceUpload: (caseId: string, eventId: string, actionId: string, input: PrepareCaseContractChangeEvidenceUploadInput) =>
      request<PrepareCaseContractChangeEvidenceUploadResponse>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/actions/${encodeURIComponent(actionId)}/evidence-objects`, { method: "POST", body: JSON.stringify(input) }),
    uploadCaseContractChangeEvidence: (caseId: string, eventId: string, actionId: string, evidenceObjectId: string, idempotencyKey: string, file: Blob) =>
      request<CaseContractChangeEvidenceUploadResponse>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/actions/${encodeURIComponent(actionId)}/evidence-objects/${encodeURIComponent(evidenceObjectId)}/content`, { method: "PUT", headers: { "Idempotency-Key": idempotencyKey, "Content-Type": "application/octet-stream" }, body: file }),
    recordCaseContractChangeExternalConfirmation: (caseId: string, eventId: string, actionId: string, actId: string, input: RecordCaseContractChangeExternalConfirmationInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-change-events/${encodeURIComponent(eventId)}/actions/${encodeURIComponent(actionId)}/execution-acts/${encodeURIComponent(actId)}/external-confirmations`, { method: "POST", body: JSON.stringify(input) }),
    listCaseRex: (caseId: string) =>
      request<CaseRexList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/rex`),
    listCaseInterviews: (caseId: string) =>
      request<CaseInterviewList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/interviews`),
    recordCaseInterview: (input: RecordCaseInterviewInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(input.case_id)}/interviews`, { method: "POST", body: JSON.stringify(input) }),
    listCaseTeachingSources: (caseId: string) =>
      request<CaseTeachingSources>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/teaching-sources`),
    listCaseTeachingApplicabilities: (caseId: string) =>
      request<CaseTeachingApplicabilityList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/teaching-applicabilities`),
    recordCaseTeachingApplicability: (input: RecordCaseTeachingApplicabilityInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(input.target_case_id)}/teaching-applicabilities`, { method: "POST", body: JSON.stringify(input) }),
    listCasePartnerEvents: (caseId: string) =>
      request<CasePartnerEventList>(`/api/v1/cases/${encodeURIComponent(caseId)}/partners`),
    recordCasePartnerRequest: (input: RecordCasePartnerRequestInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/cases/${encodeURIComponent(input.case_id)}/partners/requests`, { method: "POST", body: JSON.stringify(input) }),
    recordCasePartnerReceipt: (input: RecordCasePartnerReceiptInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/cases/${encodeURIComponent(input.case_id)}/partners/receipts`, { method: "POST", body: JSON.stringify(input) }),
    declareCasePartnerEngagement: (input: DeclareCasePartnerEngagementInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/cases/${encodeURIComponent(input.case_id)}/partners/engagements`, { method: "POST", body: JSON.stringify(input) }),
    listPartnerOfferPrices: (caseId: string) =>
      request<PartnerOfferPriceList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/partner-offer-prices`),
    declarePartnerOfferPrice: (caseId: string, receiptEventId: string, input: DeclarePartnerOfferPriceInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/partner-offer-prices/${encodeURIComponent(receiptEventId)}/declarations`, { method: "POST", body: JSON.stringify(input) }),
    listPartnerOfferScopeReviews: (caseId: string) =>
      request<PartnerOfferScopeReviewList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/partner-offer-scope-reviews`),
    listPartnerOfferLineComparisons: (caseId: string) =>
      request<PartnerOfferLineComparisonList>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/partner-offer-line-comparisons`),
    recordPartnerOfferLineComparison: (caseId: string, input: RecordPartnerOfferLineComparisonInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/partner-offer-line-comparisons`, { method: "POST", body: JSON.stringify(input) }),
    recordPartnerOfferScopeReview: (caseId: string, input: RecordPartnerOfferScopeReviewInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/partner-offer-scope-reviews`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseRex: (p7ResultId: string, input: RecordCaseRexInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/case-p7/${encodeURIComponent(p7ResultId)}/rex`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseOutcome: (input: RecordCaseOutcomeInput) =>
      request<CaseExecutionCommandReceipt>("/api/v1/patron/case-outcomes", { method: "POST", body: JSON.stringify(input) }),
    recordCaseOrder: (input: RecordCaseOrderInput) =>
      request<CaseExecutionCommandReceipt>("/api/v1/patron/case-orders", { method: "POST", body: JSON.stringify(input) }),
    recordCaseP6Control: (orderId: string, input: RecordCaseP6ControlInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/case-orders/${encodeURIComponent(orderId)}/p6`, { method: "POST", body: JSON.stringify(input) }),
    recordCaseP7Result: (p6ControlId: string, input: RecordCaseP7ResultInput) =>
      request<CaseExecutionCommandReceipt>(`/api/v1/patron/case-p6/${encodeURIComponent(p6ControlId)}/p7`, { method: "POST", body: JSON.stringify(input) }),
    createCase: (input: CreateCaseInput) =>
      request<CreateCaseResponse>("/api/v1/cases", {
        method: "POST",
        body: JSON.stringify({
          ...input,
          command_id: input.command_id ?? makeId(),
          idempotency_key: input.idempotency_key ?? makeId(),
          correlation_id: input.correlation_id ?? makeId(),
      }),
      }),
    requestHandover: (input: HandoverInput) =>
      request<HandoverReceipt>("/api/v1/continuity/handovers", {
        method: "POST",
        body: JSON.stringify({
          ...input,
          handover_id: input.handover_id ?? makeId(),
          command_id: input.command_id ?? makeId(),
          idempotency_key: input.idempotency_key ?? makeId(),
          correlation_id: input.correlation_id ?? makeId(),
        }),
      }),
    acceptHandover: (handoverId: string, reason: string) =>
      request<HandoverReceipt>(
        `/api/v1/continuity/handovers/${encodeURIComponent(handoverId)}/acceptance`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            correlation_id: makeId(),
            reason,
          }),
        },
      ),
    listPatronAssignments: () =>
      request<{ items: PatronAssignment[] }>("/api/v1/patron/assignments"),
    getAssignmentJournal: (assignmentId: string) =>
      request<{ assignment: PatronAssignment; items: PatronAssignmentJournalItem[] }>(
        `/api/v1/patron/assignments/${encodeURIComponent(assignmentId)}/journal`,
      ),
    getAssignmentInteractions: (assignmentId: string) =>
      request<PatronAssignmentInteractions>(
        `/api/v1/patron/assignments/${encodeURIComponent(assignmentId)}/interactions`,
      ),
    listPatronActions: () =>
      request<{ items: PatronAction[]; open_count: number }>("/api/v1/patron/actions"),
    listBoampObservations: () =>
      request<{ observations: BoampObservation[]; source_status?: BoampSourceStatus }>(
        "/api/v1/patron/boamp-opportunities",
      ),
    qualifyBoampObservation: (
      observationId: string,
      input: BoampQualificationInput,
    ) =>
      request<BoampQualificationReceipt>(
        `/api/v1/patron/boamp-opportunities/${encodeURIComponent(observationId)}/qualification`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    createCaseFromBoampObservation: (
      observationId: string,
      input: BoampCaseCreationInput = {},
    ) =>
      request<BoampCaseCreationResponse>(
        `/api/v1/patron/boamp-opportunities/${encodeURIComponent(observationId)}/case`,
        {
          method: "POST",
          body: JSON.stringify({
            ...input,
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
          }),
        },
      ),
    getCaseAnalysisDossierHistory: (caseId:string,before?:number) => request<AnalysisDossierHistoryPage>(`/api/v1/cases/${encodeURIComponent(caseId)}/analysis-dossier-history${before===undefined?"":`?before_revision=${before}`}`),
    recordCaseAnalysisDossier: (caseId:string,input:AnalysisDossierInput) => request<AnalysisDossierReceipt>(`/api/v1/cases/${encodeURIComponent(caseId)}/analysis-dossier-reviews`,{method:"POST",body:JSON.stringify(input)}),
    recordCaseAnalysisAssessment: (caseId:string,input:AnalysisAssessmentInput) => request<AnalysisAssessmentReceipt>(`/api/v1/cases/${encodeURIComponent(caseId)}/analysis-assessments`,{method:"POST",body:JSON.stringify(input)}),
    getCaseAnalysisSummary: (caseId: string) =>
      request<CaseAnalysisSummary>(`/api/v1/cases/${encodeURIComponent(caseId)}/analysis-summary`),
    confirmDceRequirement: (requirementId: string, input: import("../features/decision/commitmentTypes").RequirementConfirmationInput) =>
      request<CommandReceipt>(`/api/v1/dce-requirements/${encodeURIComponent(requirementId)}/confirmations`, {method: "POST", body: JSON.stringify(input)}),
    getCaseDceRequirementSource: (caseId: string, requirementId: string) =>
      request<import("../shared/types").DceRequirementSource>(`/api/v1/cases/${encodeURIComponent(caseId)}/dce-reading/requirements/${encodeURIComponent(requirementId)}/source`),
    getCaseDceReading: (caseId: string) =>
      request<CaseDceReading>(
        `/api/v1/cases/${encodeURIComponent(caseId)}/dce-reading`,
      ),
    listTeamMembers: (caseId?:string) => request<{tenant_id:string;case_id:string|null;coverage:"PARTIAL";items:TeamMemberOption[]}>(`/api/v1/patron/members${caseId?`?case_id=${encodeURIComponent(caseId)}`:""}`),
    amendTeamAssignment: (assignmentId:string,input:TeamScopeAmendInput) => request<CommandReceipt>(`/api/v1/patron/assignments/${encodeURIComponent(assignmentId)}/scope-amendments`,{method:"POST",body:JSON.stringify(input)}),
    issueInvitation: (email:string,profile:"RESPONSABLE"|"EXPERT") => request<InvitationReceipt>("/api/v1/patron/invitations",{method:"POST",body:JSON.stringify({email,operational_profile:profile})}),
    reissueInvitation: (id:string) => request<InvitationReceipt>(`/api/v1/patron/invitations/${encodeURIComponent(id)}/reissue`,{method:"POST"}),
    verifyInvitation: (token:string) => request<void>("/api/v1/invitations/verify",{method:"POST",body:JSON.stringify({token})}),
    acceptInvitation: (token:string,password:string) => request<void>("/api/v1/invitations/accept",{method:"POST",body:JSON.stringify({token,password})}),
    createTeamAssignment: (caseId:string,input:TeamAssignmentInput) => request<CommandReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/assignments`,{method:"POST",body:JSON.stringify(input)}),
    createConsultation: (input: ConsultationOpeningInput) =>
      request<CommandReceipt>("/api/v1/consultations", { method: "POST", body: JSON.stringify(input) }),
    listCaseConsultationOptions: (caseId: string) =>
      request<{ coverage: "PARTIAL"; items: CaseConsultationOption[] }>(
        `/api/v1/cases/${encodeURIComponent(caseId)}/consultation-options`,
      ),
    linkCaseConsultation: (caseId: string, input: CaseConsultationLinkInput) =>
      request<CommandReceipt>(`/api/v1/cases/${encodeURIComponent(caseId)}/consultation`, { method: "POST", body: JSON.stringify(input) }),
    getConsultation: (consultationId: string) =>
      request<ConsultationProjection>(
        `/api/v1/consultations/${encodeURIComponent(consultationId)}`,
      ),
    prepareDceStaging: (input: PrepareDceStagingInput) =>
      request<DceStagingPreparationReceipt>("/api/v1/dce-staged-objects", {
        method: "POST",
        body: JSON.stringify({
          ...input,
          command_id: input.command_id ?? makeId(),
          idempotency_key: input.idempotency_key ?? makeId(),
          correlation_id: input.correlation_id ?? makeId(),
        }),
      }),
    uploadDceStagedObjectContent: (
      storageObjectId: string,
      idempotencyKey: string,
      file: File,
    ) =>
      request<DceUploadReceipt>(
        `/api/v1/dce-staged-objects/${encodeURIComponent(storageObjectId)}/content`,
        {
          method: "PUT",
          headers: { "Idempotency-Key": idempotencyKey },
          body: file,
        },
      ),
    registerDceVersion: (input: RegisterDceVersionInput) =>
      request<RegisterDceVersionReceipt>("/api/v1/dce-versions", {
        method: "POST",
        body: JSON.stringify({
          ...input,
          command_id: input.command_id ?? makeId(),
          idempotency_key: input.idempotency_key ?? makeId(),
          correlation_id: input.correlation_id ?? makeId(),
        }),
      }),
    getDceVersion: (dceVersionId: string) =>
      request<DceVersionMetadata>(
        `/api/v1/dce-versions/${encodeURIComponent(dceVersionId)}`,
      ),
    listDceVersionDocuments: (dceVersionId: string) =>
      request<DceDocumentInventory>(
        `/api/v1/dce-versions/${encodeURIComponent(dceVersionId)}/documents`,
      ),
    linkCaseDceVersion: (caseId: string, input: LinkCaseDceVersionInput) =>
      request<LinkCaseDceVersionReceipt>(
        `/api/v1/cases/${encodeURIComponent(caseId)}/dce-applicability`,
        {
          method: "POST",
          body: JSON.stringify({
            ...input,
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
          }),
        },
      ),
    getCapabilityAssessments: (caseId: string) =>
      request<CapabilityAssessments>(`/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/capability-assessments`),
    getCapabilityCandidates: (caseId: string) =>
      request<CapabilityCandidate[]>(`/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/capability-candidates`),
    proposeCapability: (caseId: string, input: ProposeCapabilityInput) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/capability-proposals`,
        { method: "POST", body: JSON.stringify(input) },
      ),
    getCaseResolution: (caseId: string) =>
      request<CaseResolution>(
        `/api/v1/cases/${encodeURIComponent(caseId)}/resolution`,
      ),
    searchCaseKnowledge: (caseId: string, query: string, topK = 5) => {
      const params = new URLSearchParams({ q: query, top_k: String(topK) });
      return request<KnowledgeSearchResponse>(
        `/api/v1/cases/${encodeURIComponent(caseId)}/knowledge/search?${params.toString()}`,
      );
    },
    getDecisionDossier: (caseId: string) =>
      request<PatronDecisionDossier>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/decision-dossier`,
      ),
    getDecisionRisk: (caseId: string, riskId: string) =>
      request<StructuredRiskProjection>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/risks/${encodeURIComponent(riskId)}`,
      ),
    listDceContractRiskSignals: (caseId: string, limit = 50) =>
      request<DceContractRiskSignalPage>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/dce-contract-risk-signals?limit=${limit}`,
      ),
    listRegulatoryProfiles: (caseId: string) =>
      request<RegulatoryProfilePage>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/regulatory-profiles`,
      ),
    listContractBaselineImpacts: (caseId: string) =>
      request<ContractBaselineImpactPage>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-baseline-impacts`,
      ),
    recordContractBaselineImpact: (caseId: string, input: RecordContractBaselineImpactInput) =>
      request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-baseline-impacts`, {
        method: "POST",
        body: JSON.stringify(input),
      }),
    listContractProofReviews: (caseId: string) =>
      request<ContractProofReviewPage>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-proof-reviews`,
      ),
    getContractQueryExportAudit: (caseId: string, exportId: string) =>
      request<ContractQueryExportAudit>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-query-exports/${encodeURIComponent(exportId)}/audit`),
    listPaymentCycles: (caseId: string) => request<PaymentCycle[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-post-reception-cycles`),
    getCashSchedule: (caseId:string) => request<CashView>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/cash-schedule`),
    recordCashSchedule: (caseId:string,input:Record<string,unknown>) => request<{command_id:string;idempotency_key:string;revision_id:string;result_code:string;replayed:boolean}>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/cash-schedule`,{method:"POST",body:JSON.stringify(input)}),
    getCaseClosure: (caseId: string) => request<ClosureDossier>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/closure`),
    recordClosureOperation: (caseId: string, operation: ClosureOperation, input: Record<string,unknown>) => request<ClosureReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/closure/${operation}`, {method:"POST", body:JSON.stringify(input)}),
    recordPaymentCycle: (caseId: string, input: Record<string, unknown>) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-post-reception-cycles`, { method: "POST", body: JSON.stringify(input) }),
    qualifyPaymentCycle: (caseId: string, cycleId: string, input: Record<string, unknown>) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-cycles/${encodeURIComponent(cycleId)}/cash-assumptions`, { method: "POST", body: JSON.stringify(input) }),
    recordPaymentCycleReview: (cycleId: string, input: Record<string, unknown>) => request(`/api/v1/patron/payment-cycles/${encodeURIComponent(cycleId)}/reviews`, { method: "POST", body: JSON.stringify(input) }),
    listPaymentCycleReviews: (cycleId: string) => request<PaymentCycleReview[]>(`/api/v1/patron/payment-cycles/${encodeURIComponent(cycleId)}/reviews`),
    getPaymentUnknownAudit: (caseId: string) => request<PaymentUnknownAudit>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-post-reception-unknown-audit`),
    getPaymentUnknownAuditOwnerAct: (caseId: string) => request<PaymentUnknownAuditOwnerAct | null>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-post-reception-unknown-audit-owner-act`),
    recordPaymentUnknownAuditOwnerAct: (caseId: string, input: Record<string, unknown>) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-post-reception-unknown-audit-owner-acts`, { method: "POST", body: JSON.stringify(input) }),
    getPaymentCollectionRejectionReview: (caseId: string) => request<PaymentCollectionRejectionReview | null>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-collection-rejection-review`),
    recordPaymentCollectionRejectionReview: (caseId: string, input: Record<string, unknown>) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/payment-collection-rejection-reviews`, { method: "POST", body: JSON.stringify(input) }),
    listPostReceptionObligations: (caseId: string) => request<PostReceptionObligation[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/post-reception-obligations`),
    recordPostReceptionObligation: (caseId: string, input: Record<string, unknown>) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/post-reception-obligations`, { method: "POST", body: JSON.stringify(input) }),
    transitionPostReceptionObligation: (caseId: string, obligationId: string, input: Record<string, unknown>) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/post-reception-obligations/${encodeURIComponent(obligationId)}/transitions`, { method: "POST", body: JSON.stringify(input) }),
    listContractExecutionEvidence: (caseId: string) => request<ContractExecutionEvidence[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-execution-evidence`),
    recordContractExecutionEvidence: (caseId: string, input: RecordContractExecutionEvidenceInput) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-execution-evidence`, { method: "POST", body: JSON.stringify(input) }),
    listContractExecutionEvidenceRequalifications: (caseId: string) => request<ContractExecutionEvidenceRequalification[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-execution-evidence-requalifications`),
    recordContractExecutionEvidenceRequalification: (caseId: string, input: RecordContractExecutionEvidenceRequalificationInput) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-execution-evidence-requalifications`, { method: "POST", body: JSON.stringify(input) }),
    listContractExecutionEvidenceTimeline: (caseId: string) => request<ContractExecutionEvidenceTimelineEvent[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-execution-evidence-timeline`),
    listContractInstrumentVersions: (caseId: string) => request<ContractInstrumentVersion[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-instrument-versions`),
    recordContractInstrumentVersion: (caseId: string, input: RecordContractInstrumentVersionInput) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-instrument-versions`, { method: "POST", body: JSON.stringify(input) }),
    listContractInstrumentSupersessions: (caseId: string) => request<ContractInstrumentSupersession[]>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-instrument-supersessions`),
    declareContractInstrumentSupersession: (caseId: string, input: DeclareContractInstrumentSupersessionInput) => request(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/contract-instrument-supersessions`, { method: "POST", body: JSON.stringify(input) }),
    registerStructuredRisk: (caseId: string, input: RegisterStructuredRiskInput) =>
      request<StructuredRiskRegistrationResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/risks`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            correlation_id: makeId(),
            ...input,
          }),
        },
      ),
    transitionDecisionRiskTreatment: (
      caseId: string,
      riskId: string,
      input: TransitionStructuredRiskTreatmentInput,
    ) =>
      request<StructuredRiskTreatmentResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/risks/${encodeURIComponent(riskId)}/treatment`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            risk_id: riskId,
            ...input,
          }),
        },
      ),
    crossCctpPricing: (caseId: string, limit = 25) =>
      request<DecisionCctpPricingCrossingResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/cctp-pricing-crossing?limit=${limit}`,
      ),
    listDocumentContradictions: (caseId: string, limit = 25) =>
      request<DecisionDocumentContradictionsResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/document-contradictions?limit=${limit}`,
      ),
    listDecisionRiskRequirementLinks: (
      caseId: string,
      limit = 20,
      cursor?: string,
    ) => {
      const params = new URLSearchParams({ limit: String(limit) });
      if (cursor) params.set("cursor", cursor);
      return request<DecisionRiskRequirementPage>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/risk-requirement-links?${params.toString()}`,
      );
    },
    reconcileDecisionPricing: (
      caseId: string,
      linkId: string,
      search: string,
      limit = 20,
    ) => {
      const params = new URLSearchParams({ search, limit: String(limit) });
      return request<DecisionPricingReconciliationResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/risk-requirement-links/${encodeURIComponent(linkId)}/pricing-reconciliation?${params.toString()}`,
      );
    },
    createDecision: (caseId: string, input: CreateDecisionRequest) =>
      request<CreateDecisionResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/decisions`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            scope_fingerprint: input.scope_fingerprint,
          }),
        },
      ),
    freezeDecisionContext: (
      caseId: string,
      decisionId: string,
      input: FreezeDecisionContextRequest,
    ) =>
      request<FreezeDecisionContextResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/decisions/${encodeURIComponent(decisionId)}/context`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            context_id: input.context_id,
            expected_revision: input.expected_revision,
            rationale: input.rationale,
            unknowns: input.unknowns ?? [],
            risks: input.risks ?? [],
            references: input.references,
          }),
        },
      ),
    resolveDecisionCondition: (
      caseId: string,
      decisionId: string,
      conditionId: string,
      input: ResolveDecisionConditionRequest,
    ) =>
      request<ResolveDecisionConditionResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/decisions/${encodeURIComponent(decisionId)}/conditions/${encodeURIComponent(conditionId)}/resolve`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            transition_id: input.transition_id ?? makeId(),
            expected_revision: input.expected_revision,
            target_status: input.target_status,
            evidence_reference: input.evidence_reference,
            failure_reason: input.failure_reason,
          }),
        },
      ),
    linkDecisionConditionContractEvidence: (
      caseId: string,
      decisionId: string,
      conditionId: string,
      input: LinkDecisionConditionContractEvidenceInput,
    ) =>
      request(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/decisions/${encodeURIComponent(decisionId)}/conditions/${encodeURIComponent(conditionId)}/contract-evidence`,
        { method: "POST", body: JSON.stringify(input) },
      ),
    finalizeDecision: (
      caseId: string,
      decisionId: string,
      input: FinalizeGoNoGoDecisionRequest,
    ) =>
      request<FinalizeGoNoGoDecisionResponse>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/decisions/${encodeURIComponent(decisionId)}/go-no-go`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            expected_revision: input.expected_revision,
            displayed_fingerprint: input.displayed_fingerprint,
            outcome: input.outcome,
            justification: input.justification,
            conditions: input.conditions ?? [],
          }),
        },
      ),
    listPricingScenarios: (caseId: string) =>
      request<PricingScenario[]>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-scenarios`,
      ),
    createPricingScenario: (caseId: string, input: CreatePricingScenarioInput) =>
      request<PricingScenarioCreationReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-scenarios`,
        { method: "POST", body: JSON.stringify({
          command_id: input.command_id, idempotency_key: input.idempotency_key, correlation_id: input.correlation_id,
          scenario_id: input.scenario_id, source_snapshot_id: input.source_snapshot_id,
          scenario_key: input.scenario_key, scenario_type: input.scenario_type,
          sales_adjustment_bps: input.sales_adjustment_bps, cost_adjustment_bps: input.cost_adjustment_bps,
          penalty_reserve_minor: input.penalty_reserve_minor, retention_reserve_minor: input.retention_reserve_minor,
          guarantee_reserve_minor: input.guarantee_reserve_minor, floor_margin_rate_bps: input.floor_margin_rate_bps,
          target_margin_rate_bps: input.target_margin_rate_bps, assumptions: input.assumptions,
        }) },
      ),
    selectPricingScenario: (caseId: string, scenarioId: string, input: PricingScenarioStateChangeInput) =>
      request<PricingScenarioTransitionReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-scenarios/${encodeURIComponent(scenarioId)}/selection`,
        { method: "POST", body: JSON.stringify({
          command_id: input.command_id, idempotency_key: input.idempotency_key,
          correlation_id: input.correlation_id, transition_id: input.transition_id,
          expected_version: input.expected_version, reason_code: input.reason_code,
        }) },
      ),
    archivePricingScenario: (caseId: string, scenarioId: string, input: PricingScenarioStateChangeInput) =>
      request<PricingScenarioTransitionReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-scenarios/${encodeURIComponent(scenarioId)}/archive`,
        { method: "POST", body: JSON.stringify({
          command_id: input.command_id, idempotency_key: input.idempotency_key,
          correlation_id: input.correlation_id, transition_id: input.transition_id,
          expected_version: input.expected_version, reason_code: input.reason_code,
        }) },
      ),
    listEnterpriseCapabilities: (companyId: string) =>
      request<{ capabilities: EnterpriseCapability[] }>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/capabilities`,
      ),
    createEnterpriseCapability: (companyId: string, input: EnterpriseCapabilityInput) =>
      request<EnterpriseReceipt>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/capabilities`,
        {
          method: "POST",
          body: JSON.stringify({ command_id: makeId(), idempotency_key: makeId(), ...input }),
        },
      ),
    addEnterpriseCapabilityVersion: (
      capabilityId: string,
      input: EnterpriseCapabilityVersionInput,
    ) =>
      request<EnterpriseReceipt>(
        `/api/v1/patron/enterprise/capabilities/${encodeURIComponent(capabilityId)}/versions`,
        {
          method: "POST",
          body: JSON.stringify({ command_id: makeId(), idempotency_key: makeId(), ...input }),
        },
      ),
    getEnterpriseCompany: () =>
      request<EnterpriseCompany>("/api/v1/patron/enterprise/company"),
    listBusinessMethodProfileVersions: (companyId: string) =>
      request<BusinessMethodProfileVersions>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/business-method-profile/versions`,
      ),
    publishBusinessMethodProfile: (
      companyId: string,
      input: PublishBusinessMethodProfileInput,
    ) =>
      request<BusinessMethodProfileReceipt>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/business-method-profile/versions`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
            expected_version: input.expected_version,
            profile: input.profile,
          }),
        },
      ),
    listBusinessMethodProfileAdoptions: (caseId: string) =>
      request<BusinessMethodProfileAdoption[]>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/business-method-profile/adoptions`,
      ),
    getBusinessMethodProfileAdoption: (caseId: string) =>
      request<BusinessMethodProfileAdoption | null>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/business-method-profile/adoption`,
      ),
    adoptBusinessMethodProfile: (
      caseId: string,
      input: AdoptBusinessMethodProfileInput,
    ) =>
      request<BusinessMethodProfileReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/business-method-profile/adoptions`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
            expected_adoption_revision: input.expected_adoption_revision,
            profile_version_id: input.profile_version_id,
            profile_version: input.profile_version,
            profile_content_sha256: input.profile_content_sha256,
          }),
        },
      ),
    createEnterpriseCompany: (input: EnterpriseCompanyInput) =>
      request<EnterpriseReceipt>("/api/v1/patron/enterprise/company", {
        method: "POST",
        body: JSON.stringify({
          command_id: makeId(),
          idempotency_key: makeId(),
          ...input,
        }),
      }),
    prepareEnterpriseDocumentUpload: (companyId: string, input: EnterpriseDocumentUploadInput) =>
      request<EnterpriseReceipt>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/documents/upload`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    uploadEnterpriseDocumentContent: (
      companyId: string,
      uploadId: string,
      file: File,
    ) =>
      request<EnterpriseUploadReceipt>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/documents/uploads/${encodeURIComponent(uploadId)}/content`,
        {
          method: "PUT",
          headers: { "Idempotency-Key": makeId() },
          body: file,
        },
      ),
    verifyEnterpriseDocument: (
      companyId: string,
      documentId: string,
      input: EnterpriseDocumentVerificationInput,
    ) =>
      request<EnterpriseReceipt>(
        `/api/v1/patron/enterprise/companies/${encodeURIComponent(companyId)}/documents/${encodeURIComponent(documentId)}/verification`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    createPricingImportPreview: (
      caseId: string,
      file: File,
      documentKind: "DPGF" | "BPU" | "EXCEL" = "EXCEL",
      metadata: CommandMetadata = {},
    ) => {
      const form = new FormData();
      form.append("upload", file);
      const query = new URLSearchParams({ document_kind: documentKind });
      return request<PricingImportPreview>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/preview?${query}`,
        {
          method: "POST",
          headers: {
            "X-Command-Id": metadata.command_id ?? makeId(),
            "Idempotency-Key": metadata.idempotency_key ?? makeId(),
            ...(metadata.correlation_id
              ? { "X-Correlation-Id": metadata.correlation_id }
              : {}),
          },
          body: form,
        },
      );
    },
    getCommitmentCard:(caseId:string)=>request<import("../features/decision/commitmentTypes").CommitmentCard>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/commitment-card`),
    getCommitmentDecision:(caseId:string,decisionId:string)=>request<{case_id:string;decision:CardDecision}>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/commitment-card/decisions/${encodeURIComponent(decisionId)}`),
    getCommitmentHistory:(caseId:string,beforeDecisionId:string)=>request<{case_id:string;history:CardDecision[];next_before_decision_id:string|null}>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/commitment-card/history?before_decision_id=${encodeURIComponent(beforeDecisionId)}`),
    linkConditionAssessment:(caseId:string,decisionId:string,conditionId:string,input:import("../features/decision/commitmentTypes").AssessmentLinkInput)=>request<import("../features/decision/commitmentTypes").CardReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/decisions/${encodeURIComponent(decisionId)}/conditions/${encodeURIComponent(conditionId)}/assessment-links`,{method:"POST",body:JSON.stringify(input)}),
    getDatedCapacity:(caseId:string)=>request<import("../features/capacity/types").CapacityProjection>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/capacity`),
    recordDatedCapacity:(caseId:string,input:import("../features/capacity/types").CapacityInput)=>request<import("../features/capacity/types").CapacityReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/capacity`,{method:"POST",body:JSON.stringify(input)}),
    getPricingPositions:(caseId:string,batchId:string,offset=0,search="")=>request<import("../shared/types").PricingPositions>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/${encodeURIComponent(batchId)}/positions?offset=${offset}&search=${encodeURIComponent(search)}`),
    getPricingPosition:(caseId:string,batchId:string,positionId:string)=>request<import("../shared/types").PricingPositions>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/${encodeURIComponent(batchId)}/positions/${encodeURIComponent(positionId)}`),
    recordPricingPosition:(caseId:string,batchId:string,positionId:string,input:import("../shared/types").PositionReviewInput)=>request<import("../shared/types").PositionReviewReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/${encodeURIComponent(batchId)}/positions/${encodeURIComponent(positionId)}/reviews`,{method:"POST",body:JSON.stringify(input)}),
    getPricingPositionHistory:(caseId:string,batchId:string,positionId:string,before?:number)=>request<import("../shared/types").PositionHistory>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/${encodeURIComponent(batchId)}/positions/${encodeURIComponent(positionId)}/history${before===undefined?"":`?before_revision=${before}`}`),
    getPricingImport: (caseId: string, batchId: string) =>
      request<PricingImportBatchRead>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/${encodeURIComponent(batchId)}`,
      ),
    commitPricingImport: (
      caseId: string,
      batchId: string,
      input: Omit<CommitPricingImportRequest, "command_id" | "idempotency_key"> & {
        command_id?: string;
        idempotency_key?: string;
      },
    ) =>
      request<PricingImportCommitReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/pricing-import/${encodeURIComponent(batchId)}/commit`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            ...input,
          }),
        },
      ),
    listSubmissionPackages: (caseId: string) =>
      request<{case_id: string; coverage: "PARTIAL"; items: {package_id: string; package_version: number; manifest_sha256: string; created_at: string}[]}>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/submission-packages`,
      ),
    listSubmissionPreparations: (caseId: string) =>
      request<{case_id: string; items: {package_id: string; revision: number; state: string; dce_version_id: string; dce_current: boolean}[]}>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/submission-preparations`,
      ),
    listSubmissionPriceReleases: (preparationPackageId: string) =>
      request<{preparation_package_id: string; items: {release_id: string; document_id: string; version: number; sha256: string;media_type?:string;archive_path?:string}[]}>(
        `/api/v1/patron/preparation/${encodeURIComponent(preparationPackageId)}/buyer-price-releases`,
      ),
    prepareSubmissionPackage: (
      preparationPackageId: string,
      expectedRevision: number,
      options: { submission_mode?: SubmissionMode; candidature_only_reason?: string; buyer_price_release_id?: string; preparation_snapshot_source?: {snapshot_id: string; snapshot_version: number; manifest_sha256: string} } = {},
    ) =>
      request<SubmissionPackageReceipt>(
        `/api/v1/patron/preparation/${encodeURIComponent(preparationPackageId)}/submission-packages`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            expected_preparation_revision: expectedRevision,
            ...options,
          }),
        },
      ),
    authorizeSubmissionPackage: (
      submissionPackageId: string,
      expectedPackageVersion: number,
      rationale: string,
      metadata: CommandMetadata = {},
      expectedManifestSha256?: string,
    ) =>
      request<SubmissionPackageAuthorizationReceipt>(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/authorize`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: metadata.command_id ?? makeId(),
            idempotency_key: metadata.idempotency_key ?? makeId(),
            authorization_id: metadata.authorization_id ?? makeId(),
            ...(metadata.correlation_id ? { correlation_id: metadata.correlation_id } : {}),
            expected_package_version: expectedPackageVersion,
            ...(expectedManifestSha256 ? { expected_manifest_sha256: expectedManifestSha256 } : {}),
            rationale,
          }),
        },
      ),
    getSubmissionPackageManifest: (submissionPackageId: string) =>
      request<SubmissionPackageManifestProjection>(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/manifest`,
      ),
    getSubmissionFinalControl: (submissionPackageId: string) =>
      request<SubmissionFinalControl>(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/final-control`,
      ),
    downloadSubmissionPackage: (submissionPackageId: string): Promise<Blob> =>
      requestBlob(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/export`,
        { headers: { Accept: "application/zip" } },
      ),
    listPreparationReviews: (packageId: string) =>
      request<PreparationReviewList>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/reviews`,
      ),
    listPreparationTransmissions: (packageId: string) =>
      request<PreparationTransmissionList>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/transmissions`,
      ),
    readWorkingBuyerResponses: (packageId:string) =>
      request<WorkingBuyerReading>(`/api/v1/preparation/${encodeURIComponent(packageId)}/working-buyer-responses`),
    writeWorkingBuyerResponse: (packageId:string,operation:'CREATE'|'REQUEST'|'NOTE',input:WorkingBuyerWriteInput) =>
      request<CommandReceipt>(`/api/v1/preparation/${encodeURIComponent(packageId)}/working-buyer-responses${operation==='CREATE'?'':operation==='REQUEST'?'/review-requests':'/review-notes'}`,
        {method:'POST',body:JSON.stringify(input)}),
    downloadWorkingBuyerResponse: (packageId:string,draftId:string,version:number) =>
      requestBlob(`/api/v1/preparation/${encodeURIComponent(packageId)}/working-buyer-responses/${encodeURIComponent(draftId)}/${version}/content`),
    inspectBuyerXlsxInputs: (packageId:string,source:SelectedResponseDraft) =>
      request<BuyerDocxInputs>(`/api/v1/preparation/${encodeURIComponent(packageId)}/buyer-xlsx-inputs`,
        {method:"POST",body:JSON.stringify({source_response:source})}),
    createBuyerXlsxResponseDraft: (packageId:string,input:CreateBuyerDocxResponseDraftInput) =>
      request<CommandReceipt>(`/api/v1/preparation/${encodeURIComponent(packageId)}/buyer-xlsx-response-drafts`,
        {method:"POST",body:JSON.stringify(input)}),
    inspectBuyerDocxInputs: (packageId:string,source:SelectedResponseDraft) =>
      request<BuyerDocxInputs>(`/api/v1/preparation/${encodeURIComponent(packageId)}/buyer-docx-inputs`,
        {method:"POST",body:JSON.stringify({source_response:source})}),
    createBuyerDocxResponseDraft: (packageId:string,input:CreateBuyerDocxResponseDraftInput) =>
      request<CommandReceipt>(`/api/v1/preparation/${encodeURIComponent(packageId)}/buyer-response-drafts`,
        {method:"POST",body:JSON.stringify(input)}),
    downloadResponseDraft: (packageId:string,draftId:string,version:number,collaborator=false) =>
      requestBlob(`/api/v1/${collaborator?"collaborator/":""}preparation/${encodeURIComponent(packageId)}/response-drafts/${encodeURIComponent(draftId)}/versions/${version}/content`),
    readResponseCoverage: (packageId: string, selection: SelectedResponseDraft, collaborator = false) =>
      request<ResponseCoverage>(`/api/v1/${collaborator ? "collaborator/" : ""}preparation/${encodeURIComponent(packageId)}/response-coverage`,
        {method: "POST", body: JSON.stringify(selection)}),
    listPreparationResponseDrafts: (packageId: string) =>
      request<PreparationResponseDraftList>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/response-drafts`,
      ),
    getPreparationResponsePlans: (packageId: string) =>
      request<PreparationResponsePlanList>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/response-plans`,
      ),
    createPreparationResponsePlan: (packageId: string, input: CreatePreparationResponsePlanInput) =>
      request<CommandReceipt>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/response-plans`,
        { method: "POST", body: JSON.stringify(input) },
      ),
    requestPreparationReview: (packageId: string, input: RequestPreparationReviewInput) =>
      request<CommandReceipt>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/reviews`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            review_id: makeId(),
            ...input,
          }),
        },
      ),
    decidePreparationReview: (packageId: string, input: DecidePreparationReviewInput) =>
      request<CommandReceipt>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/reviews/${encodeURIComponent(input.review_id)}/decision`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    addPreparationCorrection: (packageId: string, input: AddPreparationCorrectionInput) =>
      request<CommandReceipt>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/reviews/${encodeURIComponent(input.review_id)}/corrections`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    createTechnicalResponseDraft: (
      packageId: string,
      input: CreateTechnicalResponseDraftInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/response-drafts`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            draft_id: makeId(),
            ...input,
          }),
        },
      ),
    createWorkingTechnicalResponseDraft: (packageId: string, input: CreateTechnicalResponseDraftInput) =>
      request<CommandReceipt>(
        `/api/v1/preparation/${encodeURIComponent(packageId)}/working-response-drafts`,
        { method: "POST", body: JSON.stringify(input) },
      ),
    getCollaboratorTaskWorkflow: (taskId: string) =>
      request<CollaboratorTaskWorkflow>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/workflow`,
      ),
    createInformationRequest: (
      taskId: string,
      input: CreateInformationRequestInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/information-requests`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    recordInformationResponse: (
      requestId: string,
      input: RecordInformationResponseInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/information-requests/${encodeURIComponent(requestId)}/responses`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    declareTaskBlocker: (taskId: string, input: DeclareTaskBlockerInput) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/blockers`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    resolveTaskBlocker: (
      taskId: string,
      blockerId: string,
      input: ResolveTaskBlockerInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/blockers/${encodeURIComponent(blockerId)}/resolve`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            ...input,
          }),
        },
      ),
    getCollaboratorPreparation: (packageId: string) =>
      request<PreparationPackage>(
        `/api/v1/collaborator/preparation/${encodeURIComponent(packageId)}`,
      ),
    createCollaboratorTask: (caseId:string,assignmentId:string,input:import("../features/wizard/taskCreationTypes").CreateCollaboratorTaskInput) =>
      request<CommandReceipt>(`/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/assignments/${encodeURIComponent(assignmentId)}/tasks`,{method:"POST",body:JSON.stringify(input)}),
    listCollaboratorTasks: (caseId: string) =>
      request<CollaboratorTaskList>(
        `/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/tasks`,
      ),
    getPreparationEntry: (caseId:string) => request<PreparationEntry>(`/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/preparation-entry`),
    evaluatePreparationReadiness: (
      caseId: string,
      input: PreparationReadinessInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/cases/${encodeURIComponent(caseId)}/preparation/readiness`,
        {
          method: "POST",
          body: JSON.stringify({ ...input, command_id: input.command_id ?? makeId(), idempotency_key: input.idempotency_key ?? makeId() }),
        },
      ),
    getGeneratedDocumentContent: (
      packageId: string,
      documentId: string,
      download = false,
    ): Promise<Blob> =>
      requestBlob(
        `/api/v1/collaborator/preparation/${encodeURIComponent(packageId)}/documents/${encodeURIComponent(documentId)}/content${download ? "?download=true" : ""}`,
        { headers: { Accept: "text/markdown" } },
      ),
    generateTechnicalDocument: (
      packageId: string,
      input: {
        expected_revision: number;
        readiness_revision: number;
        document_kind?: "TECHNICAL_RESPONSE" | "DC1" | "DC2" | "DC4";
      },
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/preparation/${encodeURIComponent(packageId)}/documents`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            document_kind: input.document_kind ?? "TECHNICAL_RESPONSE",
            ...input,
          }),
        },
      ),
    claimCollaboratorTask: (taskId: string, expectedRevision: number) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/claim`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            expected_revision: expectedRevision,
          }),
        },
      ),
    recordCollaboratorTaskResult: (
      taskId: string,
      input: {
        expected_revision: number;
        result_text: string;
        source_locator?: string;
        outcome: "RECORDED" | "NOT_APPLICABLE" | "UNABLE_TO_COMPLETE";
      },
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/results`,
        {
          method: "POST",
          body: JSON.stringify({ command_id: makeId(), idempotency_key: makeId(), ...input }),
        },
      ),
    completeCollaboratorTask: (taskId: string, expectedRevision: number) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/tasks/${encodeURIComponent(taskId)}/complete`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            expected_revision: expectedRevision,
          }),
        },
      ),
    createPreparationSnapshot: (
      packageId: string,
      input: CreatePreparationSnapshotInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/preparation/${encodeURIComponent(packageId)}/snapshots`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
            package_id: packageId,
            ...input,
          }),
        },
      ),
    transmitPreparationSnapshot: (
      packageId: string,
      input: TransmitPreparationSnapshotInput,
    ) =>
      request<CommandReceipt>(
        `/api/v1/collaborator/preparation/${encodeURIComponent(packageId)}/transmissions`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
            package_id: packageId,
            ...input,
          }),
        },
      ),
    requestSubmissionSignature: (
      submissionPackageId: string, expectedPackageVersion: number,
      metadata?: SubmissionSignatureIntentMetadata,
    ) =>
      request<SubmissionSignatureReceipt>(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/signatures`,
        {
          method: "POST",
          body: JSON.stringify({
            ...(metadata ?? {
              command_id: makeId(), idempotency_key: makeId(), signature_id: makeId(),
            }),
            expected_package_version: expectedPackageVersion,
          }),
        },
      ),
    getSubmissionSignature: (signatureId: string) =>
      request<SubmissionSignatureProjection>(
        `/api/v1/patron/submission-signatures/${encodeURIComponent(signatureId)}`,
      ),
    recordSubmissionEvidence: (
      submissionPackageId: string,
      input: {
        evidence_type: "MANUAL_RECEIPT" | "MANUAL_PORTAL_REFERENCE" | "HUMAN_DEPOSIT_ATTEMPT";
        external_reference_hash: string;
        evidence_sha256: string;
        notes_redacted?: string;
      },
    ) =>
      request<SubmissionEvidenceReceipt>(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/evidence`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: makeId(),
            idempotency_key: makeId(),
            evidence_id: makeId(),
            ...input,
          }),
        },
      ),
    getSubmissionEvidence: (submissionPackageId: string) =>
      request<SubmissionEvidenceProjection[]>(
        `/api/v1/patron/submission-packages/${encodeURIComponent(submissionPackageId)}/evidence`,
      ),
    createDraft: (caseId: string, identity?: FinancialCommandIdentity) =>
      request<CommandReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/drafts`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: identity?.command_id ?? makeId(),
            idempotency_key: identity?.idempotency_key ?? makeId(),
            correlation_id: identity?.correlation_id ?? makeId(),
            currency_code: "EUR",
            ruleset_version: 1,
          }),
        },
      ),
    getDraft: (caseId: string, reportId: string) =>
      request<DraftReport>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/${encodeURIComponent(reportId)}/draft`,
      ),
    listFinancialReports: (caseId: string) =>
      request<FinancialReportOptions>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports`,
      ),
    getPublishedFinancialReport: (caseId: string, reportId: string) =>
      request<PublishedFinancialReport>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/${encodeURIComponent(reportId)}`,
      ),
    listNativePriceTemplates:(caseId:string)=>request<NativeTemplateCatalog>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-templates`),
    inspectNativePriceTemplate:(caseId:string,id:string)=>request<NativeTemplateInspection>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-templates/${encodeURIComponent(id)}`),
    listNativePrices:(caseId:string)=>request<NativePriceCatalog>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-drafts`),
    getNativePrice:(caseId:string,id:string)=>request<NativePriceView>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-drafts/${encodeURIComponent(id)}`),
    downloadNativePrice:(caseId:string,id:string)=>requestBlob(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-drafts/${encodeURIComponent(id)}/file`),
    generateNativePrice:(caseId:string,input:NativePriceInput)=>request<NativePriceReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-drafts`,{method:'POST',body:JSON.stringify(input)}),
    releaseNativePrice:(caseId:string,id:string,input:BuyerPriceReleaseInput)=>request<NativePriceReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/native-price-drafts/${encodeURIComponent(id)}/releases`,{method:'POST',body:JSON.stringify(input)}),
    recordBuyerPriceRelease: (caseId: string, documentId: string, version: number, input: BuyerPriceReleaseInput) =>
      request<BuyerPriceReleaseReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/buyer-price-drafts/${encodeURIComponent(documentId)}/versions/${version}/releases`, {method: "POST", body: JSON.stringify(input)}),
    listBuyerPriceReleases: (caseId: string, documentId: string, version: number) =>
      request<BuyerPriceReleaseActs>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/buyer-price-drafts/${encodeURIComponent(documentId)}/versions/${version}/releases`),
    readBuyerPriceCommercialReview: (caseId: string, documentId: string, version: number) =>
      request<BuyerPriceCommercialReviewContext>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/buyer-price-drafts/${encodeURIComponent(documentId)}/versions/${version}/commercial-review-context`),
    downloadBuyerPriceDraft: (caseId: string, documentId: string, version: number) => requestBlob(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/buyer-price-drafts/${encodeURIComponent(documentId)}/versions/${version}/file`),
    listBuyerPriceDrafts: (caseId: string) => request<BuyerPriceDraftCatalog>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/buyer-price-drafts`),
    getBuyerPriceDraftVersion: (caseId: string, documentId: string, version: number) => request<BuyerPriceDraftVersion>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/buyer-price-drafts/${encodeURIComponent(documentId)}/versions/${version}`),
    saveBuyerPriceDraft: (caseId: string, reportId: string, input: SaveBuyerPriceDraftInput) => request<BuyerPriceDraftReceipt>(`/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/${encodeURIComponent(reportId)}/buyer-price-drafts`, {method: "POST", body: JSON.stringify(input)}),
    previewBuyerPrice: (caseId: string, reportId: string, input: BuyerPricePreviewInput) =>
      request<BuyerPricePreview>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/${encodeURIComponent(reportId)}/buyer-price-preview`,
        {method: "POST", body: JSON.stringify(input)},
      ),
    publishFinancialReport: (
      caseId: string,
      reportId: string,
      input: FinancialCommandIdentity & { expected_revision: number },
    ) =>
      request<FinancialReportPublicationReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/${encodeURIComponent(reportId)}/publications`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id,
            idempotency_key: input.idempotency_key,
            correlation_id: input.correlation_id,
            expected_revision: input.expected_revision,
          }),
        },
      ),
    addLine: (
      caseId: string,
      reportId: string,
      input: {
        category: FinancialCategory;
        label: string;
        quantity_decimal: string;
        unit: string;
        amount_minor: number;
        expected_revision: number;
      } & Partial<FinancialCommandIdentity>,
    ) =>
      request<CommandReceipt>(
        `/api/v1/patron/cases/${encodeURIComponent(caseId)}/financial-reports/${encodeURIComponent(reportId)}/lines`,
        {
          method: "POST",
          body: JSON.stringify({
            command_id: input.command_id ?? makeId(),
            idempotency_key: input.idempotency_key ?? makeId(),
            correlation_id: input.correlation_id ?? makeId(),
            expected_revision: input.expected_revision,
            category: input.category,
            label: input.label,
            quantity_decimal: input.quantity_decimal,
            unit: input.unit,
            amount_minor: input.amount_minor,
          }),
        },
      ),
  };
}
