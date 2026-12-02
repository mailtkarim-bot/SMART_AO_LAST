import type {FormEvent} from "react";
import type {ApiClient} from "../../infrastructure/api";
import type {PublishedFinancialReport} from "../../shared/types";
import {formatMinorMoney} from "../../shared/financialFormatting";
import {useOwnedState} from "../../shared/useOwnedState";
import type {BuyerPriceMissing, BuyerPricePreview, BuyerPricePreviewInput} from "./buyerPriceTypes";

type Row = {selected: boolean; lot: string; label: string; ht: boolean; unitPrice: string};
const emptyRow: Row = {selected: false, lot: "", label: "", ht: false, unitPrice: ""};
const missingLabels: Record<BuyerPriceMissing, string> = {
  AMOUNT_HT_UNKNOWN: "Nature HT du montant non déclarée : UNKNOWN",
  UNIT_PRICE_UNKNOWN: "Prix unitaire HT non déclaré : UNKNOWN",
  QUANTITY_UNKNOWN: "Quantité à qualifier : UNKNOWN",
  UNIT_UNKNOWN: "Unité à qualifier : UNKNOWN",
  TOTAL_RECONCILIATION_REQUIRED: "Quantité, prix unitaire et montant à rapprocher",
};

function minorAmount(value: string): number | null {
  if (!value.trim()) return null;
  if (!/^\d{1,14}(?:[.,]\d{1,2})?$/.test(value.trim())) throw Error("Prix unitaire invalide : utilisez au plus deux décimales.");
  const [whole, fraction = ""] = value.trim().replace(",", ".").split(".");
  const minor = BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0"));
  if (minor > BigInt(Number.MAX_SAFE_INTEGER)) throw Error("Prix unitaire hors limite.");
  return Number(minor);
}

export function isPrivateBuyerPricePreview(value: BuyerPricePreview): boolean {
  if (!value || value.schema_version !== 1 || value.state !== "PRIVATE_PREVIEW" || value.coverage !== "UNKNOWN" || value.gate_effect !== "NONE"
    || typeof value.case_id !== "string" || typeof value.report_id !== "string" || !Number.isSafeInteger(value.report_revision) || value.report_revision < 0
    || !/^[A-Z]{3}$/.test(value.currency_code) || !/^[0-9a-f]{64}$/.test(value.content_sha256) || !Array.isArray(value.lines) || value.lines.length < 1 || value.lines.length > 200) return false;
  return new Set(value.lines.map(line => line?.source_line_id)).size === value.lines.length && value.lines.every(line => line
    && typeof line.source_line_id === "string" && !!line.source_line_id && typeof line.buyer_label === "string" && line.buyer_label.length <= 160
    && typeof line.lot_reference === "string" && line.lot_reference.length <= 40 && typeof line.quantity_decimal === "string" && line.quantity_decimal.length <= 32
    && typeof line.unit === "string" && line.unit.length <= 32 && Number.isSafeInteger(line.amount_minor) && line.amount_minor >= 0
    && ["HT", "UNKNOWN"].includes(line.amount_basis) && (line.unit_price_ht_minor === null || Number.isSafeInteger(line.unit_price_ht_minor) && line.unit_price_ht_minor >= 0)
    && Array.isArray(line.missing) && line.missing.every(code => typeof code === "string" && Object.hasOwn(missingLabels, code)));
}

function matches(preview: BuyerPricePreview, report: PublishedFinancialReport, input: BuyerPricePreviewInput): boolean {
  if (!isPrivateBuyerPricePreview(preview) || preview?.schema_version !== 1 || preview.case_id !== report.case_id || preview.report_id !== report.report_id
    || preview.report_revision !== report.aggregate_revision || preview.currency_code !== report.currency_code
    || preview.state !== "PRIVATE_PREVIEW" || preview.coverage !== "UNKNOWN" || preview.gate_effect !== "NONE"
    || !/^[0-9a-f]{64}$/.test(preview.content_sha256) || !Array.isArray(preview.lines)
    || preview.lines.length !== input.items.length || new Set(preview.lines.map(line => line.source_line_id)).size !== input.items.length) return false;
  return preview.lines.every(line => {
    const selection = input.items.find(item => item.source_line_id === line.source_line_id);
    const source = report.lines.find(item => item.line_id === line.source_line_id && item.category === "SALES");
    return selection && source && line.buyer_label === selection.buyer_label && line.lot_reference === selection.lot_reference
      && line.quantity_decimal === source.quantity_decimal && line.unit === source.unit
      && Number.isSafeInteger(line.amount_minor) && line.amount_minor >= 0 && line.amount_minor === source.amount_minor
      && line.amount_basis === (selection.amount_is_ht ? "HT" : "UNKNOWN") && line.unit_price_ht_minor === selection.unit_price_ht_minor
      && Array.isArray(line.missing) && line.missing.every(code => Object.hasOwn(missingLabels, code));
  });
}

export function BuyerPricePreviewContent({preview}: {preview: BuyerPricePreview}) {
  return <>
      <p>À relire humainement. Couverture : UNKNOWN.</p>
      {preview.lines.map(line => <article className="response-plan-row" key={line.source_line_id}>
        <strong>Lot {line.lot_reference} · {line.buyer_label}</strong>
        <p>{line.quantity_decimal} {line.unit} · montant {formatMinorMoney(line.amount_minor, preview.currency_code)} · nature {line.amount_basis}</p>
        <p>Prix unitaire HT : {line.unit_price_ht_minor === null ? "UNKNOWN" : formatMinorMoney(line.unit_price_ht_minor, preview.currency_code)}</p>
        {line.missing.map(code => <p key={code}>{missingLabels[code]}</p>)}
      </article>)}
      <details><summary>Référence et empreinte exactes de l’aperçu</summary><pre className="review-draft-content">{JSON.stringify({report_id: preview.report_id, revision: preview.report_revision, sha256: preview.content_sha256}, null, 2)}</pre></details>
  </>;
}

export function BuyerPricePreviewPanel({api, report, ownerKey, onSave, onNative, saveLocked = false, savedPreviewSha}: {
  api: Pick<ApiClient, "previewBuyerPrice">; report: PublishedFinancialReport; ownerKey: string;
  onNative?: (input: BuyerPricePreviewInput, preview: BuyerPricePreview) => void;
  onSave?: (input: BuyerPricePreviewInput, preview: BuyerPricePreview) => Promise<void>;
  saveLocked?: boolean; savedPreviewSha?: string | null;
}) {
  const scope = JSON.stringify([ownerKey, report.case_id, report.report_id, report.aggregate_revision]);
  const [state, setState, owns] = useOwnedState(scope, {rows: {} as Record<string, Row>, preview: null as BuyerPricePreview | null, busy: false, error: "", input: null as BuyerPricePreviewInput | null});
  const sales = report.lines.filter(line => line.category === "SALES");
  const selected = sales.filter(line => state.rows[line.line_id]?.selected);
  function update(id: string, patch: Partial<Row>) {
    setState(current => ({...current, rows: {...current.rows, [id]: {...emptyRow, ...current.rows[id], ...patch}}, preview: null, input: null, error: ""}));
  }
  async function submit(event: FormEvent) {
    event.preventDefault();
    if (state.busy || saveLocked || !selected.length) return;
    let input: BuyerPricePreviewInput;
    try {
      input = {expected_revision: report.aggregate_revision, items: selected.map(source => {
        const row = state.rows[source.line_id];
        if (!row.lot.trim() || !row.label.trim()) throw Error("Renseignez le lot et le libellé acheteur pour chaque vente choisie.");
        return {source_line_id: source.line_id, lot_reference: row.lot.trim(), buyer_label: row.label.trim(), amount_is_ht: row.ht, unit_price_ht_minor: minorAmount(row.unitPrice)};
      })};
    } catch (error) {
      setState(current => ({...current, error: (error as Error).message, preview: null})); return;
    }
    setState(current => ({...current, busy: true, preview: null, input: null, error: ""}));
    try {
      const preview = await api.previewBuyerPrice(report.case_id, report.report_id, input);
      if (!owns()) return;
      if (!matches(preview, report, input)) throw Error("PREVIEW_SOURCE_CHANGED");
      setState(current => ({...current, busy: false, preview, input: structuredClone(input)}));
    } catch {
      setState(current => ({...current, busy: false, error: "Aperçu indisponible ou source changée. Relisez le rapport publié avant de reprendre."}));
    }
  }
  return <section className="section-block" aria-label="Préparer un aperçu privé de prix">
    <div className="section-heading"><h2>Préparer un aperçu privé de prix</h2><span className="rule-tag">UNKNOWN</span></div>
    <p>Choisissez les ventes à examiner. Rédigez les libellés destinés à l’acheteur et déclarez séparément la nature HT. Cet aperçu privé n’est ni une publication, ni une pièce du pli, ni une confirmation de conformité.</p>
    <p>Rapport publié · révision {report.aggregate_revision}. La quantité et l’unité restent celles déclarées dans la source ; le prix unitaire n’est jamais déduit du montant.</p>
    <form className="workflow-form" onSubmit={event => void submit(event)}>
      <fieldset disabled={state.busy || saveLocked}><legend>Ventes à examiner</legend>
        {sales.length === 0 && <p>Aucune ligne de vente disponible dans ce publié.</p>}
        {sales.map((line, index) => {const row = state.rows[line.line_id] ?? emptyRow; return <div className="response-plan-row" key={line.line_id}>
          <label><input type="checkbox" checked={row.selected} onChange={event => update(line.line_id, {selected: event.target.checked})}/>Inclure la vente {index + 1}</label>
          <p>Source privée : {line.label} · {line.quantity_decimal} {line.unit} · {formatMinorMoney(line.amount_minor, report.currency_code)}</p>
          {row.selected && <>
            <label>Lot déclaré — vente {index + 1}<input required maxLength={40} value={row.lot} onChange={event => update(line.line_id, {lot: event.target.value})}/></label>
            <label>Libellé acheteur — vente {index + 1}<input required maxLength={160} value={row.label} onChange={event => update(line.line_id, {label: event.target.value})}/></label>
            <label>Prix unitaire HT déclaré — vente {index + 1}<input inputMode="decimal" placeholder="Inconnu" value={row.unitPrice} onChange={event => update(line.line_id, {unitPrice: event.target.value})}/></label>
            <label><input type="checkbox" checked={row.ht} onChange={event => update(line.line_id, {ht: event.target.checked})}/>Je déclare le montant sélectionné hors taxes — vente {index + 1}</label>
          </>}
        </div>;})}
      </fieldset>
      <button className="secondary-button" type="submit" disabled={state.busy || saveLocked || !selected.length}>{state.busy ? "Relecture de la source…" : "Calculer l’aperçu privé"}</button>
    </form>
    {state.error && <p role="alert">{state.error}</p>}
    {state.preview && <div aria-label="Aperçu privé calculé" role="region">
      <BuyerPricePreviewContent preview={state.preview}/>
      {onNative && state.input && <button className="secondary-button" type="button" disabled={saveLocked} onClick={()=>onNative(structuredClone(state.input!),structuredClone(state.preview!))}>Préparer la DPGF native avec ces prix</button>}
      {onSave && state.input && <button className="primary-button" type="button" disabled={saveLocked || savedPreviewSha === state.preview.content_sha256} onClick={() => void onSave(state.input!, state.preview!)}>{savedPreviewSha === state.preview.content_sha256 ? "Aperçu déjà enregistré" : "Enregistrer le brouillon privé"}</button>}
      <p>Le calcul seul ne sauvegarde pas cet aperçu. Aucun téléchargement ni inclusion au pli n’est ouvert par ce calcul ou par l’enregistrement privé.</p>
    </div>}
  </section>;
}
