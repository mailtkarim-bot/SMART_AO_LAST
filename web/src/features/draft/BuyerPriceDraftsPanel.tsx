import {NativeBuyerPricePanel} from "./NativeBuyerPricePanel";
import type {NativePriceApi,NativePriceSelection,NativeGenerationIntents} from "./nativePriceTypes";
import {useCallback, useEffect} from "react";
import type {ApiClient} from "../../infrastructure/api";
import type {PublishedFinancialReport} from "../../shared/types";
import {BuyerPriceCommercialReview} from "./BuyerPriceCommercialReview";
import {BuyerPriceDraftDownload} from "./BuyerPriceDraftDownload";
import {useOwnedState} from "../../shared/useOwnedState";
import {BuyerPricePreviewContent, BuyerPricePreviewPanel, isPrivateBuyerPricePreview} from "./BuyerPricePreviewPanel";
import type {BuyerPriceReleaseIntents, BuyerPriceDraftCatalog, BuyerPriceDraftReference, BuyerPriceDraftVersion, BuyerPricePreview, BuyerPricePreviewInput, SaveBuyerPriceDraftInput} from "./buyerPriceTypes";

type Api = NativePriceApi & Pick<ApiClient, "recordBuyerPriceRelease" | "listBuyerPriceReleases" | "readBuyerPriceCommercialReview" | "downloadBuyerPriceDraft" | "listBuyerPriceDrafts" | "getBuyerPriceDraftVersion" | "saveBuyerPriceDraft" | "previewBuyerPrice">;
type Pending = {request: SaveBuyerPriceDraftInput; reportId: string; received: boolean};
function validReference(ref: BuyerPriceDraftReference): boolean {
  return !!ref && typeof ref.document_id === "string" && !!ref.document_id && typeof ref.report_id === "string" && !!ref.report_id
    && Number.isSafeInteger(ref.version) && ref.version > 0 && Number.isSafeInteger(ref.report_revision) && ref.report_revision >= 0
    && /^[0-9a-f]{64}$/.test(ref.content_sha256) && Number.isFinite(Date.parse(ref.created_at));
}
function validCatalog(catalog: BuyerPriceDraftCatalog, caseId: string): boolean {
  return catalog?.case_id === caseId && catalog.coverage === "PARTIAL" && Array.isArray(catalog.items) && catalog.items.length <= 50
    && catalog.items.every(validReference) && new Set(catalog.items.map(ref => `${ref.document_id}/${ref.version}`)).size === catalog.items.length;
}
function validVersion(view: BuyerPriceDraftVersion, caseId: string, documentId: string, version: number): boolean {
  if (!view || view.state !== "PRIVATE_DRAFT" || !validReference(view.reference) || view.reference.document_id !== documentId || view.reference.version !== version
    || !["EXACT_PUBLISHED", "UNKNOWN"].includes(view.source_state)) return false;
  const preview = view.preview;
  return preview === null ? view.source_state === "UNKNOWN" : isPrivateBuyerPricePreview(preview) && preview?.case_id === caseId && preview.report_id === view.reference.report_id
    && preview.report_revision === view.reference.report_revision && preview.content_sha256 === view.reference.content_sha256
    && preview.schema_version === 1 && preview.state === "PRIVATE_PREVIEW" && preview.coverage === "UNKNOWN" && preview.gate_effect === "NONE"
    && Array.isArray(preview.lines) && preview.lines.length > 0 && preview.lines.length <= 200;
}

export function BuyerPriceDraftsPanel({api, caseId, ownerKey, report, releaseIntents, nativeGenerationIntents}: {api: Api; caseId: string; ownerKey: string; report: PublishedFinancialReport | null; releaseIntents: BuyerPriceReleaseIntents; nativeGenerationIntents: NativeGenerationIntents}) {
  const scope = JSON.stringify([ownerKey, caseId]);
  const [state, setState, owns] = useOwnedState(scope, {
    catalog: null as BuyerPriceDraftCatalog | null, selection: "", view: null as BuyerPriceDraftVersion | null,
    busy: false, loading: false, error: "", notice: "", pending: null as Pending | null,
    conflict: false, epoch: 0, nativeSelection:null as NativePriceSelection|null,
  });
  const openedKey = state.view ? `${state.view.reference.document_id}/${state.view.reference.version}` : "";
  const targetReady = !state.selection || state.selection === openedKey;
  const refresh = useCallback(async () => {
    setState(current => ({...current, loading: true, error: ""}));
    try {
      const catalog = await api.listBuyerPriceDrafts(caseId);
      if (!owns()) return;
      if (!validCatalog(catalog, caseId)) throw Error("PRICE_CATALOG_CHANGED");
      setState(current => ({...current, catalog, loading: false}));
    } catch {
      setState(current => ({...current, catalog: null, loading: false, error: "Catalogue privé indisponible. Actualisez avant de reprendre."}));
    }
  }, [api, caseId, owns, setState]);
  useEffect(() => {void refresh();}, [refresh]);

  async function openSelected() {
    const ref = state.catalog?.items.find(item => `${item.document_id}/${item.version}` === state.selection);
    if (!ref || state.busy || state.pending) return;
    setState(current => ({...current, busy: true, error: ""}));
    try {
      const view = await api.getBuyerPriceDraftVersion(caseId, ref.document_id, ref.version);
      if (!owns()) return;
      if (!validVersion(view, caseId, ref.document_id, ref.version) || view.reference.content_sha256 !== ref.content_sha256) throw Error("PRICE_VERSION_CHANGED");
      setState(current => ({...current, busy: false, view, conflict: false, notice: "Version privée relue. Aucun accord ni publication déduit."}));
    } catch {
      setState(current => ({...current, busy: false, error: "Version indisponible ou référence changée. Relisez le catalogue."}));
    }
  }
  async function readExpected(pending: Pending) {
    const request = pending.request;
    const version = request.expected_document_version + 1;
    const view = await api.getBuyerPriceDraftVersion(caseId, request.document_id, version);
    if (!owns()) return;
    if (!validVersion(view, caseId, request.document_id, version) || view.preview === null) throw Error("EXPECTED_VERSION_UNKNOWN");
    if (view.reference.content_sha256 !== request.expected_preview_sha256) {
      setState(current => ({...current, busy: false, pending: null, conflict: true, error: "La version attendue contient une autre intention. Relisez la version courante avant de continuer."}));
      return;
    }
    if (view.reference.report_id !== pending.reportId || view.reference.report_revision !== request.expected_revision) throw Error("EXPECTED_SOURCE_CHANGED");
    setState(current => ({...current, busy: false, pending: null, view, selection: `${view.reference.document_id}/${view.reference.version}`, conflict: false, notice: `Brouillon privé enregistré et relu · version ${version}. Aucune publication.`}));
    await refresh();
  }
  async function execute(pending: Pending) {
    setState(current => ({...current, busy: true, pending, error: "", notice: ""}));
    let received = pending.received;
    try {
      if (!received) {
        const receipt = await api.saveBuyerPriceDraft(caseId, pending.reportId, pending.request);
        if (!owns()) return;
        const ref = receipt?.aggregate_refs?.find(item => item.aggregate_type === "BuyerPriceDraft");
        if (receipt.result_code !== "BUYER_PRICE_DRAFT_SAVED" || receipt.command_id !== pending.request.command_id || receipt.idempotency_key !== pending.request.idempotency_key
          || ref?.aggregate_id !== pending.request.document_id || ref.aggregate_revision !== pending.request.expected_document_version + 1) throw Error("RECEIPT_UNKNOWN");
        received = true;
        pending = {...pending, received: true};
        setState(current => ({...current, pending}));
      }
      await readExpected(pending);
    } catch (error) {
      if (!owns()) return;
      const failure = error as {status?: number; detail?: string};
      const conflict = !received && failure.status === 409 && failure.detail === "VERSION_CONFLICT";
      const refused = !received && !!failure.status && failure.status >= 400 && failure.status < 500 && ![408, 409].includes(failure.status);
      setState(current => ({...current, busy: false, pending: conflict || refused ? null : {...pending, received}, conflict,
        epoch: refused ? current.epoch + 1 : current.epoch,
        error: conflict ? "Version changée. Relisez la version courante avant tout nouvel enregistrement." : refused ? "Enregistrement refusé. Relisez les sources avant de préparer une nouvelle intention." : received ? "Enregistrement reçu ; relecture à reprendre, sans nouvel enregistrement." : "Résultat incertain. Reprenez la même intention ou retrouvez la version attendue."}));
    }
  }
  async function save(input: BuyerPricePreviewInput, preview: BuyerPricePreview) {
    if (state.busy || state.pending || state.conflict || !targetReady || !report || report.case_id !== caseId || preview.case_id !== caseId || preview.report_id !== report.report_id || preview.report_revision !== report.aggregate_revision) return;
    if (state.view?.reference.content_sha256 === preview.content_sha256) return;
    const ref = state.view?.reference;
    const request: SaveBuyerPriceDraftInput = {...structuredClone(input), document_id: ref?.document_id ?? crypto.randomUUID(), expected_document_version: ref?.version ?? 0,
      expected_preview_sha256: preview.content_sha256, command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID()};
    await execute({request, reportId: report.report_id, received: false});
  }
  async function recover() {
    if (!state.pending || state.busy) return;
    setState(current => ({...current, busy: true, error: ""}));
    try {await readExpected(state.pending);} catch {setState(current => ({...current, busy: false, error: "Version attendue non confirmée. Conservez la même intention ; aucun nouvel effet n’est déduit."}));}
  }
  const locked = state.busy || !!state.pending || state.conflict || !targetReady;
  return <>
    <section className="section-block" aria-label="Versions privées de prix">
      <div className="section-heading"><h2>Versions privées de prix</h2><span className="rule-tag">FINANCIAL_PRIVATE</span></div>
      <p>Les 50 versions les plus récentes de cette Affaire. Le catalogue ne montre aucun montant ; ouvrir une version relit son contenu et sa source. Un brouillon privé n’est pas une pièce publiée du pli.</p>
      <div className="workflow-form">
        <label>Version privée à relire<select disabled={state.busy || !!state.pending || state.loading} value={state.selection} onChange={event => setState(current => ({...current, selection: event.target.value, notice: ""}))}>
          <option value="">Choisir une version sauvegardée</option>
          {state.catalog?.items.map(ref => <option key={`${ref.document_id}/${ref.version}`} value={`${ref.document_id}/${ref.version}`}>Brouillon {ref.document_id} · v{ref.version} · {new Date(ref.created_at).toLocaleString("fr-FR")}</option>)}
        </select></label>
        <button className="secondary-button" type="button" disabled={!state.selection || state.busy || !!state.pending} onClick={() => void openSelected()}>Ouvrir la version choisie</button>
        <button className="secondary-button" type="button" disabled={state.busy || state.loading} onClick={() => void refresh()}>Actualiser les versions privées</button>
        <button className="secondary-button" type="button" disabled={state.busy || !!state.pending} onClick={() => setState(current => ({...current, view: null, selection: "", conflict: false, notice: "Nouveau brouillon privé : aucune saisie ni validation héritée.", epoch: current.epoch + 1}))}>Préparer un nouveau brouillon privé</button>
      </div>
      {!targetReady && !state.busy && !state.pending && <p>Ouvrez la version choisie avant d’enregistrer, ou préparez explicitement un nouveau brouillon privé.</p>}
      {state.notice && <p role="status">{state.notice}</p>}
      {state.error && <p role="alert">{state.error}</p>}
      {state.pending && <div>
        <button className="secondary-button" disabled={state.busy} onClick={() => void execute(state.pending!)}>{state.pending.received ? "Relire la version enregistrée" : "Réessayer le même enregistrement"}</button>
        <button className="secondary-button" disabled={state.busy} onClick={() => void recover()}>Retrouver la version attendue</button>
      </div>}
      {state.view && <div role="region" aria-label="Version privée de prix ouverte">
        <h3>Brouillon privé · version {state.view.reference.version}</h3>
        <p>Source : {state.view.source_state === "EXACT_PUBLISHED" ? "Publié exact relu" : "UNKNOWN — source à requalifier"}. Aucun accord transféré.</p>
        {state.view.preview ? <BuyerPricePreviewContent preview={state.view.preview}/> : <p>Contenu non vérifiable : UNKNOWN. Aucun contenu présenté comme courant.</p>}
        {state.view.preview && <BuyerPriceDraftDownload api={api} ownerKey={ownerKey} caseId={caseId} reference={state.view.reference}/>}
        {state.view.source_state === "EXACT_PUBLISHED" && state.view.preview?.lines.every(line => line.missing.length === 0)
          ? <BuyerPriceCommercialReview api={api} intents={releaseIntents} ownerKey={ownerKey} caseId={caseId} reference={state.view.reference}/>
          : <p>Complétez les données de prix et relisez leur source avant la revue commerciale.</p>}
        <p>Les versions précédentes restent dans l’historique. Un nouvel enregistrement crée une version privée supplémentaire du brouillon ouvert.</p>
      </div>}
    </section>
    <NativeBuyerPricePanel api={api} ownerKey={ownerKey} caseId={caseId} report={report} selection={state.nativeSelection} generationIntents={nativeGenerationIntents} releaseIntents={releaseIntents}/>
    {report?.case_id === caseId ? <BuyerPricePreviewPanel key={JSON.stringify([scope, state.epoch, report.report_id, report.aggregate_revision])} api={api} report={report} ownerKey={ownerKey}
      onNative={(input,preview)=>setState(c=>({...c,nativeSelection:{report_id:preview.report_id,input,preview}}))}      onSave={save} saveLocked={locked} savedPreviewSha={state.view?.reference.content_sha256}/> : <p>Ouvrez un chiffrage publié de cette Affaire pour préparer une nouvelle version privée. Les versions déjà sauvegardées restent consultables ci-dessus.</p>}
  </>;
}
