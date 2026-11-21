export type BuyerPriceItem = {
  source_line_id: string;
  lot_reference: string;
  buyer_label: string;
  amount_is_ht: boolean;
  unit_price_ht_minor: number | null;
};
export type BuyerPricePreviewInput = {expected_revision: number; items: BuyerPriceItem[]};
export type BuyerPriceMissing = "AMOUNT_HT_UNKNOWN" | "UNIT_PRICE_UNKNOWN" | "QUANTITY_UNKNOWN" | "UNIT_UNKNOWN" | "TOTAL_RECONCILIATION_REQUIRED";
export type BuyerPricePreview = {
  schema_version: 1;
  case_id: string;
  report_id: string;
  report_revision: number;
  currency_code: string;
  state: "PRIVATE_PREVIEW";
  coverage: "UNKNOWN";
  gate_effect: "NONE";
  content_sha256: string;
  lines: Array<{
    source_line_id: string;
    lot_reference: string;
    buyer_label: string;
    quantity_decimal: string;
    unit: string;
    amount_minor: number;
    amount_basis: "HT" | "UNKNOWN";
    unit_price_ht_minor: number | null;
    missing: BuyerPriceMissing[];
  }>;
};

export type BuyerPriceDraftReference = {
  document_id: string; version: number; report_id: string; report_revision: number;
  content_sha256: string; created_at: string;
};
export type BuyerPriceDraftCatalog = {case_id: string; coverage: "PARTIAL"; items: BuyerPriceDraftReference[]};
export type BuyerPriceDraftVersion = {
  state: "PRIVATE_DRAFT"; reference: BuyerPriceDraftReference;
  source_state: "EXACT_PUBLISHED" | "UNKNOWN"; preview: BuyerPricePreview | null;
};
export type SaveBuyerPriceDraftInput = BuyerPricePreviewInput & {
  command_id: string; idempotency_key: string; correlation_id: string;
  document_id: string; expected_document_version: number; expected_preview_sha256: string;
};
export type BuyerPriceDraftReceipt = {
  command_id: string; idempotency_key: string; result_code: "BUYER_PRICE_DRAFT_SAVED";
  aggregate_refs: Array<{aggregate_type: string; aggregate_id: string; aggregate_revision: number}>;
  event_ids: string[]; replayed: boolean;
};
