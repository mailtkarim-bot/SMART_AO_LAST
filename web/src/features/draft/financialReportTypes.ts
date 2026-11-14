export type FinancialReportOption = {
  report_id: string;
  status: "DRAFT" | "PUBLISHED";
  aggregate_revision: number;
  currency_code: string;
  created_at: string;
};
export type FinancialReportOptions = {case_id: string; coverage: "PARTIAL"; items: FinancialReportOption[]};
