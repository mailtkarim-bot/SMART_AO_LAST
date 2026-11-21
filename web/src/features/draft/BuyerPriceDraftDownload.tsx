import type {ApiClient} from "../../infrastructure/api";
import {useOwnedState} from "../../shared/useOwnedState";
import type {BuyerPriceDraftReference} from "./buyerPriceTypes";

export function BuyerPriceDraftDownload({api, ownerKey, caseId, reference}: {
  api: Pick<ApiClient, "downloadBuyerPriceDraft">; ownerKey: string; caseId: string; reference: BuyerPriceDraftReference;
}) {
  const key = JSON.stringify([ownerKey, caseId, reference.document_id, reference.version, reference.content_sha256]);
  const [state, setState, owns] = useOwnedState(key, {busy: false, notice: ""});
  async function download() {
    if (state.busy) return;
    setState({busy: true, notice: ""});
    try {
      const blob = await api.downloadBuyerPriceDraft(caseId, reference.document_id, reference.version);
      if (!owns()) return;
      if (blob.size > 131072) throw Error("Fichier privé hors limite : UNKNOWN.");
      const bytes = await blob.arrayBuffer();
      const digest = Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), value => value.toString(16).padStart(2, "0")).join("");
      if (!owns()) return;
      if (digest !== reference.content_sha256) throw Error("SHA-256 discordant : téléchargement privé refusé.");
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url; link.download = `prix-prive-v${reference.version}.json`;
      link.click(); URL.revokeObjectURL(url);
      setState({busy: false, notice: "Fichier privé exact vérifié et demandé au navigateur. Aucune publication ni inclusion au pli."});
    } catch {
      setState({busy: false, notice: "Fichier privé non vérifié : téléchargement refusé. Relisez la version et son empreinte."});
    }
  }
  return <div><button className="secondary-button" disabled={state.busy} type="button" onClick={() => void download()}>Télécharger le brouillon privé exact</button>{state.notice && <p role="status">{state.notice}</p>}</div>;
}
