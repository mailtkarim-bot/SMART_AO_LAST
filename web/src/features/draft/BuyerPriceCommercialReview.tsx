import type {ApiClient} from "../../infrastructure/api";
import {useOwnedState} from "../../shared/useOwnedState";
import type {BuyerPriceDraftReference} from "./buyerPriceTypes";

export function BuyerPriceCommercialReview({api, ownerKey, caseId, reference}: {
  api: Pick<ApiClient, "readBuyerPriceCommercialReview">;
  ownerKey: string;
  caseId: string;
  reference: BuyerPriceDraftReference;
}) {
  const scope = JSON.stringify([ownerKey, caseId, reference.document_id, reference.version, reference.content_sha256]);
  const [state, setState, owns] = useOwnedState(scope, {
    busy: false, error: false, content: "", digest: "",
  });

  async function read() {
    if (state.busy) return;
    setState({busy: true, error: false, content: "", digest: ""});
    try {
      const file = await api.readBuyerPriceCommercialReview(caseId, reference.document_id, reference.version);
      if (file.size < 1 || file.size > 131072) throw Error("INVALID_PRICE_FILE_SIZE");
      const bytes = await file.arrayBuffer();
      const digest = Array.from(
        new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)),
        byte => byte.toString(16).padStart(2, "0"),
      ).join("");
      if (!owns()) return;
      const content = new TextDecoder("utf-8", {fatal: true}).decode(bytes);
      setState({busy: false, error: false, content, digest});
    } catch {
      setState({busy: false, error: true, content: "", digest: ""});
    }
  }

  return <div>
    <button className="secondary-button" type="button" disabled={state.busy} onClick={() => void read()}>
      {state.busy ? "Relecture du prix…" : "Relire le prix destiné à l’acheteur"}
    </button>
    {state.error && <p role="alert">Prix commercial indisponible. Relisez la version et ses manques.</p>}
    {state.content && <div aria-label="Prix commercial proposé" role="region">
      <p>Proposition pour revue Patron · version {reference.version}</p>
      <p>Empreinte SHA-256</p>
      <pre className="review-draft-content">{state.digest}</pre>
      <pre className="review-draft-content">{state.content}</pre>
    </div>}
  </div>;
}
