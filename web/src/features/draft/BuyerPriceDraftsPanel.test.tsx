import {act, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import type {PublishedFinancialReport} from "../../shared/types";
import {BuyerPriceDraftsPanel} from "./BuyerPriceDraftsPanel";
import type {BuyerPriceReleaseIntents, BuyerPriceDraftVersion, BuyerPricePreviewInput, SaveBuyerPriceDraftInput} from "./buyerPriceTypes";

const report: PublishedFinancialReport = {
  report_id: "report-1", case_id: "case-1", status: "PUBLISHED", aggregate_revision: 2, currency_code: "EUR", calculated_at: "2026-11-16T09:00:00Z", ruleset_version: 1,
  lines: [{line_id: "sale-1", category: "SALES", label: "Vente privée", quantity_decimal: "1", unit: "forfait", amount_minor: 1000, currency_code: "EUR"}],
  summary: {sales_total_minor: 1000, direct_cost_total_minor: 0, overhead_total_minor: 0, subcontracting_total_minor: 0, contingency_total_minor: 0, gross_margin_minor: 1000, gross_margin_rate_bps: 10000, forecast_cashflow_minor: 0},
  margin_calculation: {state: "UNKNOWN", basis: "DECLARED_BASE_CATEGORIES", missing_categories: ["DIRECT_COST"], basis_line_ids: [], total_cost_minor: null, gross_margin_minor: null, gross_margin_rate_bps: null, unknown_reason: "MISSING_BASE_CATEGORY", rate_unknown_reason: null},
};
function preview(input: BuyerPricePreviewInput) {
  return {schema_version: 1 as const, case_id: "case-1", report_id: "report-1", report_revision: 2, currency_code: "EUR", state: "PRIVATE_PREVIEW" as const, coverage: "UNKNOWN" as const, gate_effect: "NONE" as const, content_sha256: "a".repeat(64), lines: input.items.map(item => ({source_line_id: item.source_line_id, lot_reference: item.lot_reference, buyer_label: item.buyer_label, quantity_decimal: "1", unit: "forfait", amount_minor: 1000, amount_basis: "UNKNOWN" as const, unit_price_ht_minor: null, missing: ["AMOUNT_HT_UNKNOWN", "UNIT_PRICE_UNKNOWN"] as ("AMOUNT_HT_UNKNOWN" | "UNIT_PRICE_UNKNOWN")[]}))};
}
function harness() {
  let stored: BuyerPriceDraftVersion | null = null;
  const receipt = (input: SaveBuyerPriceDraftInput) => ({command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "BUYER_PRICE_DRAFT_SAVED" as const, aggregate_refs: [{aggregate_type: "BuyerPriceDraft", aggregate_id: input.document_id, aggregate_revision: input.expected_document_version + 1}], event_ids: ["event-1"], replayed: false});
  const persist = (input: SaveBuyerPriceDraftInput) => {
    stored = {state: "PRIVATE_DRAFT", reference: {document_id: input.document_id, version: input.expected_document_version + 1, report_id: "report-1", report_revision: 2, content_sha256: input.expected_preview_sha256, created_at: "2026-11-16T09:00:00Z"}, source_state: "EXACT_PUBLISHED", preview: preview(input)};
    return receipt(input);
  };
  const api = {
    downloadBuyerPriceDraft: vi.fn(),
    listNativePriceTemplates:vi.fn(),inspectNativePriceTemplate:vi.fn(),listNativePrices:vi.fn(),getNativePrice:vi.fn(),downloadNativePrice:vi.fn(),generateNativePrice:vi.fn(),releaseNativePrice:vi.fn(),
    readBuyerPriceCommercialReview: vi.fn(),
    recordBuyerPriceRelease: vi.fn(),
    listBuyerPriceReleases: vi.fn(),
    listBuyerPriceDrafts: vi.fn(async (caseId: string) => ({case_id: caseId, coverage: "PARTIAL" as const, items: stored && caseId === "case-1" ? [stored.reference] : []})),
    getBuyerPriceDraftVersion: vi.fn(async () => {if (!stored) throw {status: 404}; return structuredClone(stored);}),
    saveBuyerPriceDraft: vi.fn(async (_case: string, _report: string, input: SaveBuyerPriceDraftInput) => persist(input)),
    previewBuyerPrice: vi.fn(async (_case: string, _report: string, input: BuyerPricePreviewInput) => preview(input)),
  };
  return {api, nativeIntents:new Map(), intents: new Map() as BuyerPriceReleaseIntents, persist, receipt, stored: () => stored!};
}
async function prepare() {
  fireEvent.click(screen.getByRole("checkbox", {name: "Inclure la vente 1"}));
  fireEvent.change(screen.getByLabelText("Lot déclaré — vente 1"), {target: {value: "1"}});
  fireEvent.change(screen.getByLabelText("Libellé acheteur — vente 1"), {target: {value: "Prestation privée retrouvée"}});
  fireEvent.click(screen.getByRole("button", {name: "Calculer l’aperçu privé"}));
  await screen.findByRole("region", {name: "Aperçu privé calculé"});
}
const save = () => fireEvent.click(screen.getByRole("button", {name: "Enregistrer le brouillon privé"}));

describe("private durable price workspace", () => {
  it("saves once, reads the exact bytes and reopens after remount without a published report", async () => {
    const h = harness();
    const view = render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare();
    const button = screen.getByRole("button", {name: "Enregistrer le brouillon privé"});
    fireEvent.click(button); fireEvent.click(button);
    await screen.findByRole("region", {name: "Version privée de prix ouverte"});
    expect(h.api.saveBuyerPriceDraft).toHaveBeenCalledOnce();
    expect(screen.getByText(/Complétez les données de prix/)).toBeVisible();
    expect(screen.getByRole("button", {name: "Aperçu déjà enregistré"})).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: ""}});
    expect(screen.getByRole("button", {name: "Aperçu déjà enregistré"})).toBeDisabled();
    view.unmount();
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={null}/>);
    await screen.findByRole("option", {name: /Brouillon/});
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: `${h.stored().reference.document_id}/1`}});
    fireEvent.click(screen.getByRole("button", {name: "Ouvrir la version choisie"}));
    const opened = await screen.findByRole("region", {name: "Version privée de prix ouverte"});
    expect(opened).toHaveTextContent("Prestation privée retrouvée");
    expect(opened).toHaveTextContent("UNKNOWN");
    expect(h.api.saveBuyerPriceDraft).toHaveBeenCalledOnce();
  });

  it.each([false, true])("records the reviewed price with stable identity after lost response=%s", async lost => {
    const h = harness();
    h.persist({expected_revision: 2, items: [{source_line_id: "sale-1", lot_reference: "1", buyer_label: "Prestation", amount_is_ht: true, unit_price_ht_minor: 1000}], document_id: "price-review", expected_document_version: 0, expected_preview_sha256: "a".repeat(64), command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1"});
    const stored = h.stored();
    const line = stored.preview!.lines[0];
    Object.assign(line, {amount_basis: "HT", unit_price_ht_minor: 1000, missing: []});
    let calls = 0;
    h.api.recordBuyerPriceRelease.mockImplementation(async (_case, _document, _version, input) => {
      calls++;
      if (lost && calls === 1) throw new TypeError("lost response");
      return ({command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "BUYER_PRICE_RELEASE_RECORDED", aggregate_refs: [{aggregate_type: "BuyerPriceRelease", aggregate_id: input.command_id, aggregate_revision: 1}], event_ids: ["release-event"], replayed: calls > 1});
    });
    h.api.listBuyerPriceReleases.mockResolvedValue({case_id: "case-1", document_id: "price-review", version: 1, items: []});
    const content = '{"currency_code":"EUR","schema_version":1}';
    const bytes = new TextEncoder().encode(content);
    const commercialSha = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), value => value.toString(16).padStart(2, "0")).join("");
    h.api.readBuyerPriceCommercialReview.mockResolvedValue({case_id: "case-1", document_id: "price-review", version: 1, case_revision: 1, private_sha256: "a".repeat(64), commercial_sha256: commercialSha, content});
    const view = render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={null}/>);
    await screen.findByRole("option", {name: /price-review/});
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: "price-review/1"}});
    fireEvent.click(screen.getByRole("button", {name: "Ouvrir la version choisie"}));
    fireEvent.click(await screen.findByRole("button", {name: "Relire le prix destiné à l’acheteur"}));
    expect(await screen.findByRole("region", {name: "Prix commercial proposé"})).toHaveTextContent(content);
    expect(h.api.readBuyerPriceCommercialReview).toHaveBeenCalledWith("case-1", "price-review", 1);
    const release = screen.getByRole("button", {name: "Enregistrer l’acte du Patron"});
    expect(release).toBeDisabled();
    expect(h.api.recordBuyerPriceRelease).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText("Motif de la décision"), {target: {value: "Relecture synthétique du prix"}});
    fireEvent.click(screen.getByRole("checkbox", {name: /Je confirme la libération/}));
    fireEvent.click(release);
    if (lost) {
      await screen.findByRole("button", {name: "Réessayer le même acte du Patron"});
      view.unmount();
      render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={null}/>);
      await screen.findByRole("option", {name: /price-review/});
      fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: "price-review/1"}});
      fireEvent.click(screen.getByRole("button", {name: "Ouvrir la version choisie"}));
      const retry = await screen.findByRole("button", {name: "Réessayer le même acte du Patron"});
      expect(screen.queryByLabelText("Motif de la décision")).not.toBeInTheDocument();
      fireEvent.click(retry);
    }
    await screen.findByText(/Acte du Patron enregistré/);
    expect(h.api.recordBuyerPriceRelease).toHaveBeenCalledTimes(lost ? 2 : 1);
    if (lost) expect(h.api.recordBuyerPriceRelease.mock.calls[0]).toEqual(h.api.recordBuyerPriceRelease.mock.calls[1]);
    const request = h.api.recordBuyerPriceRelease.mock.calls[0][3];
    expect(request.expected_case_revision).toBe(1);
    expect(request.expected_private_sha256).toBe("a".repeat(64));
    expect(request.expected_commercial_sha256).toMatch(/^[0-9a-f]{64}$/);
    expect(request.human_confirmed).toBe(true);

  });

  it("keeps the new release visible after an older empty history response", async () => {
    const h = harness();
    h.persist({expected_revision: 2, items: [{source_line_id: "sale-1", lot_reference: "1", buyer_label: "Prestation", amount_is_ht: true, unit_price_ht_minor: 1000}], document_id: "price-review", expected_document_version: 0, expected_preview_sha256: "a".repeat(64), command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1"});
    Object.assign(h.stored().preview!.lines[0], {amount_basis: "HT", unit_price_ht_minor: 1000, missing: []});
    const content = '{"currency_code":"EUR","schema_version":1}';
    const bytes = new TextEncoder().encode(content);
    const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), value => value.toString(16).padStart(2, "0")).join("");
    h.api.readBuyerPriceCommercialReview.mockResolvedValue({case_id: "case-1", document_id: "price-review", version: 1, case_revision: 1, private_sha256: "a".repeat(64), commercial_sha256: digest, content});
    const empty = {case_id: "case-1", document_id: "price-review", version: 1, items: []};
    let resolveOld!: (value: typeof empty) => void;
    h.api.listBuyerPriceReleases.mockImplementationOnce(() => new Promise(r => {resolveOld = r;})).mockResolvedValue({...empty, items: [{release_id: "release-1", private_sha256: "a".repeat(64), commercial_sha256: digest, justification: "Relecture du prix", created_at: "2026-11-21T12:00:00Z", dce_version_id: null, case_scope_fingerprint: "b".repeat(64)}]});
    h.api.recordBuyerPriceRelease.mockImplementation(async (_case, _doc, _version, input) => ({command_id: input.command_id, idempotency_key: input.idempotency_key, result_code: "BUYER_PRICE_RELEASE_RECORDED", aggregate_refs: [{aggregate_type: "BuyerPriceRelease", aggregate_id: input.command_id, aggregate_revision: 1}], event_ids: ["event-1"], replayed: false}));
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={null}/>);
    await screen.findByRole("option", {name: /price-review/});
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: "price-review/1"}});
    fireEvent.click(screen.getByRole("button", {name: "Ouvrir la version choisie"}));
    fireEvent.click(await screen.findByRole("button", {name: "Relire le prix destiné à l’acheteur"}));
    await screen.findByRole("region", {name: "Prix commercial proposé"});
    fireEvent.click(screen.getByRole("button", {name: "Relire les actes enregistrés"}));
    fireEvent.change(screen.getByLabelText("Motif de la décision"), {target: {value: "Relecture du prix"}});
    fireEvent.click(screen.getByRole("checkbox", {name: /Je confirme la libération/}));
    fireEvent.click(screen.getByRole("button", {name: "Enregistrer l’acte du Patron"}));
    await waitFor(() => expect(screen.getByRole("region", {name: "Actes Patron enregistrés"})).toHaveTextContent("Relecture du prix"));
    await act(async () => resolveOld(empty));
    expect(screen.getByRole("region", {name: "Actes Patron enregistrés"})).toHaveTextContent("Relecture du prix");
  });

  it("requires opening a catalog selection before another save can choose its destination", async () => {
    const h = harness();
    h.persist({expected_revision: 2, items: [{source_line_id: "sale-1", lot_reference: "1", buyer_label: "Prestation privée retrouvée", amount_is_ht: false, unit_price_ht_minor: null}], document_id: "existing-price", expected_document_version: 0, expected_preview_sha256: "a".repeat(64), command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1"});
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await screen.findByRole("option", {name: /existing-price/});
    await prepare();
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: "existing-price/1"}});
    const button = screen.getByRole("button", {name: "Enregistrer le brouillon privé"});
    expect(button).toBeDisabled();
    fireEvent.click(button);
    expect(h.api.saveBuyerPriceDraft).not.toHaveBeenCalled();
  });

  it("retains the opened document when another version cannot be read", async () => {
    const h = harness();
    h.persist({expected_revision: 2, items: [{source_line_id: "sale-1", lot_reference: "1", buyer_label: "Document privé ouvert", amount_is_ht: false, unit_price_ht_minor: null}], document_id: "opened-price", expected_document_version: 0, expected_preview_sha256: "a".repeat(64), command_id: "command-1", idempotency_key: "retry-1", correlation_id: "correlation-1"});
    h.api.listBuyerPriceDrafts.mockResolvedValue({case_id: "case-1", coverage: "PARTIAL", items: [h.stored().reference, {...h.stored().reference, document_id: "unread-price"}]});
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await screen.findByRole("option", {name: /opened-price/});
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: "opened-price/1"}});
    fireEvent.click(screen.getByRole("button", {name: "Ouvrir la version choisie"}));
    await screen.findByRole("region", {name: "Version privée de prix ouverte"});
    h.api.getBuyerPriceDraftVersion.mockRejectedValueOnce({status: 503});
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: "unread-price/1"}});
    fireEvent.click(screen.getByRole("button", {name: "Ouvrir la version choisie"}));
    await screen.findByRole("alert");
    expect(screen.getByRole("region", {name: "Version privée de prix ouverte"})).toHaveTextContent("Document privé ouvert");
    fireEvent.change(screen.getByLabelText("Version privée à relire"), {target: {value: ""}});
    expect(screen.getByRole("region", {name: "Version privée de prix ouverte"})).toHaveTextContent("Document privé ouvert");
    expect(h.api.saveBuyerPriceDraft).not.toHaveBeenCalled();
  });

  it("freezes command identities and payload after a lost save response", async () => {
    const h = harness();
    h.api.saveBuyerPriceDraft.mockImplementationOnce(async (_case, _report, input) => {h.persist(input); throw new TypeError("lost response");});
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare(); save();
    const retry = await screen.findByRole("button", {name: "Réessayer le même enregistrement"});
    expect(screen.getByLabelText("Libellé acheteur — vente 1")).toBeDisabled();
    fireEvent.click(retry);
    await screen.findByRole("region", {name: "Version privée de prix ouverte"});
    expect(h.api.saveBuyerPriceDraft.mock.calls[0]).toEqual(h.api.saveBuyerPriceDraft.mock.calls[1]);
  });

  it("uses only a GET to recover after the save receipt was received", async () => {
    const h = harness();
    h.api.getBuyerPriceDraftVersion.mockRejectedValueOnce({status: 503});
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare(); save();
    fireEvent.click(await screen.findByRole("button", {name: "Relire la version enregistrée"}));
    await screen.findByRole("region", {name: "Version privée de prix ouverte"});
    expect(h.api.saveBuyerPriceDraft).toHaveBeenCalledOnce();
    expect(h.api.getBuyerPriceDraftVersion).toHaveBeenCalledTimes(2);
  });

  it("can recover an uncertain write by reading the expected version without resending", async () => {
    const h = harness();
    h.api.saveBuyerPriceDraft.mockImplementationOnce(async (_case, _report, input) => {h.persist(input); throw new TypeError("lost response");});
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare(); save();
    fireEvent.click(await screen.findByRole("button", {name: "Retrouver la version attendue"}));
    await screen.findByRole("region", {name: "Version privée de prix ouverte"});
    expect(h.api.saveBuyerPriceDraft).toHaveBeenCalledOnce();
  });

  it("keeps a version conflict closed until an explicit reread", async () => {
    const h = harness();
    h.api.saveBuyerPriceDraft.mockRejectedValueOnce({status: 409, detail: "VERSION_CONFLICT"});
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare(); save();
    expect(await screen.findByRole("alert")).toHaveTextContent("Version changée");
    expect(screen.getByRole("button", {name: "Enregistrer le brouillon privé"})).toBeDisabled();
    expect(screen.queryByRole("button", {name: "Réessayer le même enregistrement"})).toBeNull();
    expect(h.api.saveBuyerPriceDraft).toHaveBeenCalledOnce();
  });

  it("ignores a late private save readback after switching identity and case", async () => {
    const h = harness(); let resolve!: (view: BuyerPriceDraftVersion) => void;
    h.api.getBuyerPriceDraftVersion.mockImplementationOnce(() => new Promise(r => {resolve = r;}));
    const view = render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare(); save();
    await waitFor(() => expect(h.api.getBuyerPriceDraftVersion).toHaveBeenCalledOnce());
    view.rerender(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-2" ownerKey="owner-2" report={null}/>);
    await act(async () => resolve(h.stored()));
    expect(screen.queryByRole("region", {name: "Version privée de prix ouverte"})).toBeNull();
    expect(screen.queryByText(/Prestation privée retrouvée/)).toBeNull();
  });

  it.each(["foreign", "malformed"])("rejects %s saved content before rendering", async kind => {
    const h = harness();
    h.api.getBuyerPriceDraftVersion.mockImplementationOnce(async () => {
      const view = structuredClone(h.stored());
      if (kind === "foreign") view.preview!.case_id = "foreign";
      else view.preview!.lines[0].missing = null as never;
      return view;
    });
    render(<BuyerPriceDraftsPanel api={h.api} nativeGenerationIntents={h.nativeIntents} releaseIntents={h.intents} caseId="case-1" ownerKey="owner-1" report={report}/>);
    await prepare(); save();
    expect(await screen.findByRole("alert")).toHaveTextContent("relecture à reprendre");
    expect(screen.queryByRole("region", {name: "Version privée de prix ouverte"})).toBeNull();
    expect(h.api.saveBuyerPriceDraft).toHaveBeenCalledOnce();
  });
});
