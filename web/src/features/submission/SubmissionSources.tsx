import type {ApiClient} from "../../infrastructure/api";
import type {PreparationTransmissionDelivery} from "../../shared/types";
import {useOwnedState} from "../../shared/useOwnedState";

export type SubmissionSnapshotSource = {snapshot_id: string; snapshot_version: number; manifest_sha256: string};
type PreparationChoice = {package_id: string; revision: number; state: string; dce_version_id: string; dce_current: boolean};

type PackageChoice = {package_id: string; package_version: number; manifest_sha256: string; created_at: string};

export function SubmissionPackagePicker({api, caseId, locked, onChoose}: {
  api: Pick<ApiClient, "listSubmissionPackages">; caseId: string; locked: boolean;
  onChoose: (id: string, version: number) => void;
}) {
  const [state, setState, owns] = useOwnedState(caseId, {busy: false, loaded: false, error: false, selected: "", items: [] as PackageChoice[]});
  async function load() {
    if (!caseId || state.busy || locked) return;
    setState({busy: true, loaded: false, error: false, selected: "", items: []});
    try {
      const result = await api.listSubmissionPackages(caseId);
      if (!owns()) return;
      if (result.case_id !== caseId || result.coverage !== "PARTIAL" || !Array.isArray(result.items) || result.items.length > 20
        || new Set(result.items.map(i => i.package_id)).size !== result.items.length
        || result.items.some(i => typeof i.package_id !== "string" || !i.package_id || !Number.isSafeInteger(i.package_version) || i.package_version < 1
          || typeof i.manifest_sha256 !== "string" || !/^[a-f0-9]{64}$/.test(i.manifest_sha256)
          || typeof i.created_at !== "string" || !Number.isFinite(Date.parse(i.created_at)))) throw Error("PACKAGE_CONTEXT_UNKNOWN");
      setState({busy: false, loaded: true, error: false, selected: "", items: result.items});
    } catch {setState({busy: false, loaded: false, error: true, selected: "", items: []});}
  }
  return <section aria-label="Plis de l’Affaire" aria-busy={state.busy}>
    <button className="secondary-button" type="button" disabled={!caseId || state.busy || locked} onClick={() => void load()}>Retrouver les plis de l’Affaire</button>
    <p>Les 20 plis les plus récents. Choisissez une version puis relisez son manifeste et ses manques. Aucun nouvel accord ou export n’est créé par ce choix.</p>
    {state.busy && <p role="status">Lecture des plis…</p>}
    {state.error && <p role="alert">Lecture des plis indisponible. Vérifiez votre session, vos droits et votre validation MFA, puis relancez la lecture.</p>}
    {state.loaded && state.items.length === 0 && <p>Aucun pli enregistré pour cette Affaire.</p>}
    <label>Pli existant à reprendre
      <select value={state.selected} disabled={!state.loaded || state.busy || locked} onChange={e => {
        const item = state.items.find(i => i.package_id === e.target.value);
        setState(current => ({...current, selected: item?.package_id ?? ""}));
        if (item) onChoose(item.package_id, item.package_version);
      }}>
        <option value="">Choisir un pli relu</option>
        {state.items.map(i => <option key={i.package_id} value={i.package_id}>Pli v{i.package_version} · {new Date(i.created_at).toLocaleString("fr-FR")} · empreinte {i.manifest_sha256.slice(0,12)}</option>)}
      </select>
    </label>
  </section>;
}

export function PreparationPicker({api, caseId, onChoose}: {
  api: Pick<ApiClient, "listSubmissionPreparations">; caseId: string;
  onChoose: (id: string, revision: number) => void;
}) {
  const [state, setState, owns] = useOwnedState(caseId, {busy: false, loaded: false, error: false, selected: "", items: [] as PreparationChoice[]});
  async function load() {
    if (!caseId || state.busy) return;
    setState({busy: true, loaded: false, error: false, selected: "", items: []});
    try {
      const result = await api.listSubmissionPreparations(caseId);
      if (!owns()) return;
      if (result.case_id !== caseId || !Array.isArray(result.items) || result.items.length > 20
        || result.items.some(i => typeof i.package_id !== "string" || !Number.isSafeInteger(i.revision) || i.revision < 0 || typeof i.dce_current !== "boolean")) throw Error("PREPARATION_CONTEXT_UNKNOWN");
      setState({busy: false, loaded: true, error: false, selected: "", items: result.items});
    } catch {setState({busy: false, loaded: false, error: true, selected: "", items: []});}
  }
  return <section aria-label="Préparations de l’Affaire">
    <button className="secondary-button" type="button" disabled={!caseId || state.busy} onClick={() => void load()}>Retrouver les préparations de l’Affaire</button>
    <p>Les 20 préparations les plus récentes, avec leur DCE et révision relus. Choisir une préparation ne valide ni son contenu ni ses sources.</p>
    {state.error && <p role="alert">Préparations indisponibles. Relancez la lecture.</p>}
    {state.loaded && state.items.length === 0 && <p>Aucune préparation enregistrée pour cette Affaire.</p>}
    <label>Préparation à ouvrir
      <select value={state.selected} disabled={!state.loaded || state.busy} onChange={e => {
        const item = state.items.find(i => i.package_id === e.target.value);
        setState(current => ({...current, selected: item?.package_id ?? ""}));
        if (item) onChoose(item.package_id, item.revision);
      }}>
        <option value="">Choisir une préparation relue</option>
        {state.items.map(i => <option key={i.package_id} value={i.package_id}>Préparation {i.package_id} · révision {i.revision} · {i.state} · DCE {i.dce_current ? "courant" : "historique"}</option>)}
      </select>
    </label>
  </section>;
}

export function SubmissionSnapshotSelection({api, preparationId, selected, onSelect}: {
  api: Pick<ApiClient, "listPreparationTransmissions">; preparationId: string; selected: string;
  onSelect: (source: SubmissionSnapshotSource | null) => void;
}) {
  const [state, setState, owns] = useOwnedState(preparationId, {busy: false, loaded: false, error: false, items: [] as PreparationTransmissionDelivery[]});
  async function load() {
    if (!preparationId || state.busy) return;
    onSelect(null);
    setState({busy: true, loaded: false, error: false, items: []});
    try {
      const result = await api.listPreparationTransmissions(preparationId);
      if (!owns()) return;
      if (result.package_id !== preparationId || !Array.isArray(result.deliveries)
        || result.deliveries.some(i => typeof i.snapshot_id !== "string" || !Number.isSafeInteger(i.snapshot_version) || i.snapshot_version < 1 || !/^[a-f0-9]{64}$/.test(i.snapshot_manifest_sha256))) throw Error("SNAPSHOT_CONTEXT_UNKNOWN");
      setState({busy: false, loaded: true, error: false, items: result.deliveries});
    } catch {setState({busy: false, loaded: false, error: true, items: []});}
  }
  return <section aria-label="Snapshot transmis pour le pli">
    <button className="secondary-button" type="button" disabled={!preparationId || state.busy} onClick={() => void load()}>Relire les snapshots transmis</button>
    <p>Choisissez le snapshot exact après relecture du manifeste. La transmission interne, la revue Patron et P5 restent des actes distincts ; les sources seront vérifiées à nouveau.</p>
    {state.error && <p role="alert">Snapshots indisponibles. Relancez leur lecture.</p>}
    {state.loaded && state.items.length === 0 && <p>Aucun snapshot transmis. Le Collaborateur doit compléter la réponse, obtenir sa revue et transmettre un snapshot exact ; les manques restent ouverts.</p>}
    <label>Snapshot exact à inclure
      <select value={selected} disabled={!state.loaded || state.busy} onChange={e => {
        const item = state.items.find(i => i.snapshot_id === e.target.value);
        onSelect(item ? {snapshot_id: item.snapshot_id, snapshot_version: item.snapshot_version, manifest_sha256: item.snapshot_manifest_sha256} : null);
      }}>
        <option value="">Aucun snapshot sélectionné</option>
        {state.items.map(i => <option key={i.snapshot_id} value={i.snapshot_id}>Snapshot v{i.snapshot_version} · {i.snapshot_id} · SHA {i.snapshot_manifest_sha256}</option>)}
      </select>
    </label>
    {state.items.map(i => <details key={i.snapshot_id}><summary>Manifeste exact du snapshot v{i.snapshot_version}</summary><pre>{JSON.stringify(i.snapshot_manifest, null, 2)}</pre></details>)}
  </section>;
}
