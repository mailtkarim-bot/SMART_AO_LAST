import {useRef} from "react";
import type {ApiClient} from "../../infrastructure/api";
import {useOwnedState} from "../../shared/useOwnedState";
import type {BuyerPriceReleaseInput, BuyerPriceReleaseActs, BuyerPriceReleaseIntents} from "./buyerPriceTypes";
import type {BuyerPriceDraftReference} from "./buyerPriceTypes";

export function BuyerPriceCommercialReview({api, ownerKey, caseId, reference, intents}: {
  api: Pick<ApiClient, "readBuyerPriceCommercialReview" | "recordBuyerPriceRelease" | "listBuyerPriceReleases">;
  intents: BuyerPriceReleaseIntents;
  ownerKey: string;
  caseId: string;
  reference: BuyerPriceDraftReference;
}) {
  const scope = JSON.stringify([ownerKey, caseId, reference.document_id, reference.version, reference.content_sha256]);
  const [state, setState, owns] = useOwnedState(scope, {
    busy: false, error: false, content: "", digest: "", caseRevision: null as number | null, confirmed: false, justification: "", pending: null as BuyerPriceReleaseInput | null, releaseNotice: "", recorded: false, acts: null as BuyerPriceReleaseActs | null,
  });

  const pending = state.pending ?? intents.get(scope) ?? null;

  async function read() {
    if (state.busy || pending || !owns()) return;
    setState(current => ({...current, busy: true, error: false, content: "", digest: "", confirmed: false, justification: "", recorded: false, releaseNotice: ""}));
    try {
      const review = await api.readBuyerPriceCommercialReview(caseId, reference.document_id, reference.version);
      if (!owns()) return;
      if (review.case_id !== caseId || review.document_id !== reference.document_id || review.version !== reference.version || review.private_sha256 !== reference.content_sha256
        || !Number.isSafeInteger(review.case_revision) || review.case_revision < 0 || typeof review.content !== "string" || review.content.length > 131072) throw Error("REVIEW_CONTEXT_CHANGED");
      const content = review.content;
      const bytes = new TextEncoder().encode(content);
      if (bytes.length < 1 || bytes.length > 131072) throw Error("INVALID_PRICE_FILE_SIZE");
      const digest = Array.from(
        new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
        byte => byte.toString(16).padStart(2, "0"),
      ).join("");
      if (!owns()) return;
      if (digest !== review.commercial_sha256) throw Error("COMMERCIAL_SHA_CHANGED");
      setState(current => ({...current, busy: false, error: false, content, digest, caseRevision: review.case_revision}));
    } catch {
      setState(current => ({...current, busy: false, error: true, content: "", digest: ""}));
    }
  }

  const historySequence = useRef(0);
  async function history() {
    const sequence = ++historySequence.current;
    try {
      const acts = await api.listBuyerPriceReleases(caseId, reference.document_id, reference.version);
      if (!owns() || sequence !== historySequence.current) return;
      if (acts.case_id !== caseId || acts.document_id !== reference.document_id || acts.version !== reference.version || !Array.isArray(acts.items) || acts.items.length > 50) throw Error("ACT_CONTEXT_CHANGED");
      setState(current => ({...current, acts}));
    } catch {if (!owns() || sequence !== historySequence.current) return; setState(current => ({...current, releaseNotice: "Historique des actes indisponible."}));}
  }
  async function release() {
    if (state.busy || state.recorded || !owns()) return;
    if (!pending && (!state.confirmed || !state.justification.trim() || !state.digest || !state.content || state.caseRevision === null)) return;
    const request = pending ?? {
      command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID(),
      expected_case_revision: state.caseRevision!,
      expected_private_sha256: reference.content_sha256, expected_commercial_sha256: state.digest,
      human_confirmed: state.confirmed, justification: state.justification.trim(),
    };
    intents.set(scope, structuredClone(request));
    historySequence.current++;
    setState(current => ({...current, busy: true, pending: request, releaseNotice: ""}));
    try {
      const receipt = await api.recordBuyerPriceRelease(caseId, reference.document_id, reference.version, request);
      if (!owns()) return;
      const target = receipt?.aggregate_refs?.find(item => item.aggregate_type === "BuyerPriceRelease");
      if (receipt.result_code !== "BUYER_PRICE_RELEASE_RECORDED" || receipt.command_id !== request.command_id || receipt.idempotency_key !== request.idempotency_key || target?.aggregate_id !== request.command_id || target.aggregate_revision !== 1) throw Error("ACT_RECEIPT_UNKNOWN");
      intents.delete(scope);
      setState(current => ({...current, busy: false, pending: null, recorded: true, releaseNotice: "Acte du Patron enregistré sur cette version et ces empreintes."}));
      await history();
    } catch (error) {
      const failure = error as {status?: number; detail?: string};
      // A denied retry cannot establish whether the earlier uncertain write committed.
      const accessOutcomeUnknown = pending !== null && [401, 403, 404].includes(failure.status ?? 0);
      const refused = !accessOutcomeUnknown && !!failure.status && failure.status >= 400 && failure.status < 500 && failure.status !== 408 && !(failure.status === 409 && failure.detail === "IDEMPOTENCY_CONFLICT");
      if (refused) intents.delete(scope);
      setState(current => ({...current, busy: false, pending: refused ? null : request, content: refused || accessOutcomeUnknown ? "" : current.content, digest: refused || accessOutcomeUnknown ? "" : current.digest, confirmed: refused || accessOutcomeUnknown ? false : current.confirmed,
        releaseNotice: refused ? "Acte refusé. Relisez le prix et ses sources avant une nouvelle décision." : "Résultat incertain. Reprenez le même acte avec les mêmes empreintes."}));
    }
  }
  return <div>
    <button className="secondary-button" type="button" disabled={state.busy || !!pending} onClick={() => void read()}>
      {state.busy ? "Relecture du prix…" : "Relire le prix destiné à l’acheteur"}
    </button>
    {state.error && <p role="alert">Prix commercial indisponible. Relisez la version et ses manques.</p>}
    {state.content && <div aria-label="Prix commercial proposé" role="region">
      <p>Proposition pour revue Patron · version {reference.version} · révision Affaire {state.caseRevision}</p>
      <p>Empreinte SHA-256</p>
      <pre className="review-draft-content">{state.digest}</pre>
      <pre className="review-draft-content">{state.content}</pre>
      <form className="workflow-form" onSubmit={event => {event.preventDefault(); void release();}}>
        <fieldset disabled={state.busy || !!pending || state.recorded}>
          <legend>Décision Patron sur le contenu commercial</legend>
          <label>Motif de la décision<textarea required maxLength={2000} value={state.justification} onChange={event => {const justification = event.target.value; setState(current => ({...current, justification}));}}/></label>
          <label><input type="checkbox" checked={state.confirmed} onChange={event => {const confirmed = event.target.checked; setState(current => ({...current, confirmed}));}}/>Je confirme la libération des octets commerciaux affichés pour cette version.</label>
        </fieldset>
        <button className="primary-button" type="submit" disabled={state.busy || !!pending || state.recorded || !state.confirmed || !state.justification.trim()}>Enregistrer l’acte du Patron</button>
      </form>

    </div>}
    {pending && <button className="secondary-button" type="button" disabled={state.busy} onClick={() => void release()}>Réessayer le même acte du Patron</button>}
    {state.releaseNotice && <p role="status">{state.releaseNotice}</p>}
    <button className="secondary-button" type="button" disabled={state.busy} onClick={() => void history()}>Relire les actes enregistrés</button>
    {state.acts && <div aria-label="Actes Patron enregistrés" role="region">{state.acts.items.length === 0 ? <p>Aucun acte enregistré pour cette version.</p> : state.acts.items.map(act => <article className="response-plan-row" key={act.release_id}><strong>Acte enregistré · {act.created_at}</strong><p>{act.justification}</p><details><summary>Contexte et empreintes de l’acte</summary><pre className="review-draft-content">{JSON.stringify(act, null, 2)}</pre></details></article>)}</div>}
  </div>;
}
