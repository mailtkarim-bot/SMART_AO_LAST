import type {ApiClient} from "../../infrastructure/api";
import {useOwnedState} from "../../shared/useOwnedState";

type Choice = {release_id: string; document_id: string; version: number; sha256: string;media_type?:string;archive_path?:string};
export function ReleasedPriceSelection({api, preparationId, selected, onSelect}: {
  api: Pick<ApiClient, "listSubmissionPriceReleases">;
  preparationId: string;
  selected: string;
  onSelect: (id: string) => void;
}) {
  const [state, setState, owns] = useOwnedState(preparationId, {busy: false, loaded: false, error: false, items: [] as Choice[]});
  async function load() {
    if (state.busy || !preparationId.trim()) return;
    onSelect("");
    setState({busy: true, loaded: false, error: false, items: []});
    try {
      const result = await api.listSubmissionPriceReleases(preparationId.trim());
      if (!owns()) return;
      if (result.preparation_package_id !== preparationId.trim() || !Array.isArray(result.items) || result.items.length > 50
        || result.items.some(i => typeof i.release_id !== "string" || typeof i.document_id !== "string" || !Number.isSafeInteger(i.version) || i.version < 1 || !/^[a-f0-9]{64}$/.test(i.sha256))) throw Error("PRICE_LIST_UNKNOWN");
      setState({busy: false, loaded: true, error: false, items: result.items});
    } catch {setState({busy: false, loaded: false, error: true, items: []});}
  }
  return <section aria-label="Prix commercial du pli">
    <button className="secondary-button" type="button" disabled={state.busy || !preparationId.trim()} onClick={() => void load()}>Relire les prix libérés</button>
    <p>Sans sélection, le paquet conserve un manque de fichier de prix. Au plus 50 actes récents sont examinés ; seules leurs sources encore courantes sont proposées. La sélection ne vaut ni conformité ni P5.</p>
    {state.error && <p role="alert">Lecture indisponible. Relisez les prix libérés avant de choisir.</p>}
    {state.loaded && state.items.length === 0 && <p>Aucun acte de prix courant disponible. Complétez et relisez le prix puis enregistrez un nouvel acte Patron.</p>}
    <label>Prix commercial à inclure
      <select value={selected} disabled={!state.loaded || state.busy} onChange={e => onSelect(e.target.value)}>
        <option value="">Aucun prix sélectionné</option>
        {state.items.map(i => <option key={i.release_id} value={i.release_id}>Prix {i.document_id} · version {i.version} · acte {i.release_id} · {i.media_type==='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'?'XLSX':i.media_type==='application/json'?'JSON':'format UNKNOWN'} · {i.archive_path??'nom UNKNOWN'} · SHA {i.sha256}</option>)}
      </select>
    </label>
  </section>;
}
