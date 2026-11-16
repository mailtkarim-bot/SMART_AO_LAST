import {act, fireEvent, render, screen, within} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import type {PublishedFinancialReport} from "../../shared/types";
import {BuyerPricePreviewPanel} from "./BuyerPricePreviewPanel";
import type {BuyerPricePreview, BuyerPricePreviewInput} from "./buyerPriceTypes";

const source: PublishedFinancialReport = {
  report_id: "report-1", case_id: "case-1", status: "PUBLISHED", aggregate_revision: 2,
  currency_code: "EUR", calculated_at: "2026-11-16T10:00:00Z", ruleset_version: 1,
  lines: [
    {line_id: "sale-1", category: "SALES", label: "PRIVATE_SOURCE_LABEL", quantity_decimal: "2", unit: "jour", amount_minor: 2000, currency_code: "EUR"},
    {line_id: "cost-1", category: "DIRECT_COST", label: "PRIVATE_COST", quantity_decimal: "1", unit: "forfait", amount_minor: 900, currency_code: "EUR"},
  ],
  summary: {sales_total_minor: 2000, direct_cost_total_minor: 900, overhead_total_minor: 0, subcontracting_total_minor: 0, contingency_total_minor: 0, gross_margin_minor: 1100, gross_margin_rate_bps: 5500, forecast_cashflow_minor: 0},
  margin_calculation: {state: "UNKNOWN", basis: "DECLARED_BASE_CATEGORIES", missing_categories: ["OVERHEAD"], basis_line_ids: [], total_cost_minor: null, gross_margin_minor: null, gross_margin_rate_bps: null, unknown_reason: "MISSING_BASE_CATEGORY", rate_unknown_reason: null},
};
function projection(input: BuyerPricePreviewInput): BuyerPricePreview {
  return {schema_version: 1, case_id: source.case_id, report_id: source.report_id, report_revision: 2, currency_code: "EUR", state: "PRIVATE_PREVIEW", coverage: "UNKNOWN", gate_effect: "NONE", content_sha256: "a".repeat(64), lines: input.items.map(item => ({
    source_line_id: item.source_line_id, lot_reference: item.lot_reference, buyer_label: item.buyer_label,
    quantity_decimal: "2", unit: "jour", amount_minor: 2000, amount_basis: item.amount_is_ht ? "HT" : "UNKNOWN",
    unit_price_ht_minor: item.unit_price_ht_minor, missing: item.amount_is_ht ? [] : ["AMOUNT_HT_UNKNOWN", "UNIT_PRICE_UNKNOWN"],
  }))};
}
function choose() {
  fireEvent.click(screen.getByRole("checkbox", {name: "Inclure la vente 1"}));
  fireEvent.change(screen.getByLabelText("Lot déclaré — vente 1"), {target: {value: "1"}});
  fireEvent.change(screen.getByLabelText("Libellé acheteur — vente 1"), {target: {value: "Prestation synthétique"}});
}
const submit = () => fireEvent.click(screen.getByRole("button", {name: "Calculer l’aperçu privé"}));

describe("aperçu de ventes privé", () => {
  it("requires a deliberate selection and preserves UNKNOWN without exporting private source labels", async () => {
    const previewBuyerPrice = vi.fn(async (_case: string, _report: string, input: BuyerPricePreviewInput) => projection(input));
    render(<BuyerPricePreviewPanel api={{previewBuyerPrice}} report={source} ownerKey="owner-1"/>);
    expect(previewBuyerPrice).not.toHaveBeenCalled();
    expect(screen.getByRole("checkbox", {name: "Inclure la vente 1"})).not.toBeChecked();
    expect(screen.queryByText(/PRIVATE_COST/)).toBeNull();
    expect(screen.getByRole("button", {name: "Calculer l’aperçu privé"})).toBeDisabled();
    choose();
    const calculate = screen.getByRole("button", {name: "Calculer l’aperçu privé"});
    fireEvent.click(calculate);
    expect(calculate).toBeDisabled();
    fireEvent.click(calculate);
    const result = await screen.findByRole("region", {name: "Aperçu privé calculé"});
    expect(previewBuyerPrice).toHaveBeenCalledOnce();
    expect(within(result).getByText(/Nature HT du montant non déclarée/)).toBeVisible();
    expect(result).not.toHaveTextContent("PRIVATE_SOURCE_LABEL");
    expect(result).not.toHaveTextContent("PRIVATE_COST");
    expect(previewBuyerPrice).toHaveBeenCalledWith("case-1", "report-1", {expected_revision: 2, items: [{source_line_id: "sale-1", lot_reference: "1", buyer_label: "Prestation synthétique", amount_is_ht: false, unit_price_ht_minor: null}]});
    fireEvent.change(screen.getByLabelText("Prix unitaire HT déclaré — vente 1"), {target: {value: "10,00"}});
    expect(screen.queryByRole("region", {name: "Aperçu privé calculé"})).toBeNull();
    fireEvent.click(screen.getByRole("checkbox", {name: /Je déclare le montant sélectionné hors taxes/}));
    submit();
    await screen.findByRole("region", {name: "Aperçu privé calculé"});
    expect(previewBuyerPrice.mock.calls[1][2].items[0].unit_price_ht_minor).toBe(1000);
    expect(screen.getByText(/Aucun accord enregistré/)).toBeVisible();
    expect(screen.queryByRole("button", {name: /Publier|Télécharger/})).toBeNull();
  });

  it.each(["1e3", "0,001", "90071992547409,92"])("refuses an ambiguous or unsafe unit price: %s", async value => {
    const previewBuyerPrice = vi.fn();
    render(<BuyerPricePreviewPanel api={{previewBuyerPrice}} report={source} ownerKey="owner-1"/>);
    choose();
    fireEvent.change(screen.getByLabelText("Prix unitaire HT déclaré — vente 1"), {target: {value}});
    submit();
    expect(await screen.findByRole("alert")).toBeVisible();
    expect(previewBuyerPrice).not.toHaveBeenCalled();
  });

  it("hides a late private response after changing owner and source", async () => {
    let resolve!: (result: BuyerPricePreview) => void;
    let input!: BuyerPricePreviewInput;
    const previewBuyerPrice = vi.fn((_case: string, _report: string, body: BuyerPricePreviewInput) => {input = body; return new Promise<BuyerPricePreview>(r => {resolve = r;});});
    const view = render(<BuyerPricePreviewPanel api={{previewBuyerPrice}} report={source} ownerKey="owner-1"/>);
    choose(); submit();
    view.rerender(<BuyerPricePreviewPanel api={{previewBuyerPrice}} report={{...source, case_id: "case-2", report_id: "report-2"}} ownerKey="owner-2"/>);
    await act(async () => resolve(projection(input)));
    expect(screen.queryByRole("region", {name: "Aperçu privé calculé"})).toBeNull();
    expect(screen.getByRole("checkbox", {name: "Inclure la vente 1"})).not.toBeChecked();
  });

  it("refuses a server preview from another source", async () => {
    const previewBuyerPrice = vi.fn(async (_case: string, _report: string, input: BuyerPricePreviewInput) => ({...projection(input), case_id: "foreign"}));
    render(<BuyerPricePreviewPanel api={{previewBuyerPrice}} report={source} ownerKey="owner-1"/>);
    choose(); submit();
    await screen.findByRole("alert");
    expect(screen.queryByRole("region", {name: "Aperçu privé calculé"})).toBeNull();
  });

  it("retries a failed read with the same exact source without an automatic retry", async () => {
    const previewBuyerPrice = vi.fn().mockRejectedValueOnce({status: 503}).mockImplementation(async (_case: string, _report: string, input: BuyerPricePreviewInput) => projection(input));
    render(<BuyerPricePreviewPanel api={{previewBuyerPrice}} report={source} ownerKey="owner-1"/>);
    choose(); submit();
    await screen.findByRole("alert");
    expect(previewBuyerPrice).toHaveBeenCalledOnce();
    submit();
    await screen.findByRole("region", {name: "Aperçu privé calculé"});
    expect(previewBuyerPrice.mock.calls[0]).toEqual(previewBuyerPrice.mock.calls[1]);
  });
});
