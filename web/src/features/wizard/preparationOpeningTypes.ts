export type PreparationEntry = {
  case_id: string;
  case_revision: number;
  case_title: string;
  assignment_id: string;
  assignment_revision: number;
  dce_version_id: string | null;
  corpus_sha256: string | null;
  dce_freshness: string;
  package_id: string | null;
  package_revision: number;
  package_exists: boolean;
  package_state: string | null;
  can_start: boolean;
  issues: Array<"CASE_NOT_ACTIVE" | "DCE_MISSING" | "DCE_REVIEW_REQUIRED" | "WRITE_SCOPE_MISSING">;
  read_at: string;
};
export type PreparationReadinessInput = {
  command_id?: string;
  idempotency_key?: string;
  correlation_id?: string;
  package_id: string;
  assignment_id: string;
  dce_version_id: string;
  expected_revision: number;
};
