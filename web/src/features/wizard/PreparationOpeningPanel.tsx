import { useLayoutEffect, useRef, useState } from "react";
import type { ApiClient } from "../../infrastructure/api";
import type { PreparationEntry, PreparationReadinessInput } from "./preparationOpeningTypes";

type Pending = { entry: PreparationEntry; input: PreparationReadinessInput; recorded: boolean };
type Props = {
  api: Pick<ApiClient, "getPreparationEntry" | "evaluatePreparationReadiness">;
  caseId: string;
  onOpened: (target: { caseId: string; packageId: string }) => void;
};
const issueLabels = {
  CASE_NOT_ACTIVE: "Cette Affaire n’est pas active.",
  DCE_MISSING: "Aucun DCE applicable n’est relu pour cette Affaire.",
  DCE_REVIEW_REQUIRED: "DCE à requalifier : les anciennes sources ne sont pas tenues pour courantes.",
  WRITE_SCOPE_MISSING: "Le droit de préparer les tâches n’est pas attribué à cette affectation.",
};
export function PreparationOpeningPanel({ api, caseId, onOpened }: Props) {
  const active = useRef(true), sending = useRef(false);
  useLayoutEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  const [entry, setEntry] = useState<PreparationEntry | null>(null);
  const [pending, setPending] = useState<Pending | null>(null);
  const [busy, setBusy] = useState(false), [message, setMessage] = useState("");
  const [refused, setRefused] = useState(false), [historical, setHistorical] = useState(false);
  async function read() {
    const value = await api.getPreparationEntry(caseId);
    if (value.case_id !== caseId) throw Error("Sources de préparation discordantes ; aucune ouverture proposée.");
    return value;
  }
  async function run(action: () => Promise<void>) {
    if (sending.current) return;
    sending.current = true; setBusy(true); setMessage("");
    try { await action(); }
    catch (error) {
      if (active.current) {
        const failure = error as Error & { status?: number; detail?: string };
        setRefused(error instanceof Error && (failure.status === 422 || (failure.status === 409 && failure.detail === "VERSION_CONFLICT")));
        setMessage("Ouverture non confirmée ou refusée. Reprenez le même démarrage ; aucun nouvel accord n’est déduit.");
      }
    } finally { sending.current = false; if (active.current) setBusy(false); }
  }
  function refresh() {
    void run(async () => {
      const value = await read();
      if (!active.current) return;
      setEntry(value); setPending(null); setRefused(false); setHistorical(false);
    });
  }
  function start() {
    if (!pending && (!entry?.can_start || entry.package_exists || !entry.package_id || !entry.dce_version_id)) return;
    const intent = pending ?? {
      entry: entry!, recorded: false,
      input: { command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID(), package_id: entry!.package_id!, assignment_id: entry!.assignment_id, dce_version_id: entry!.dce_version_id!, expected_revision: 0 },
    };
    void run(async () => {
      setPending(intent); setRefused(false);
      if (!intent.recorded) {
        const receipt = await api.evaluatePreparationReadiness(caseId, intent.input);
        if (!active.current) return;
        if (receipt.status !== "SUCCEEDED" || receipt.command_id !== intent.input.command_id || receipt.idempotency_key !== intent.input.idempotency_key || receipt.result_code !== "PREPARATION_READINESS_EVALUATED" || !receipt.aggregate_refs.some(ref => ref.aggregate_type === "PreparationPackage" && ref.aggregate_id === intent.input.package_id && ref.aggregate_revision === 1)) throw Error("RECEIPT_MISMATCH");
        setPending({ ...intent, recorded: true });
      }
      const value = await read();
      if (!active.current) return;
      if (value.assignment_id !== intent.entry.assignment_id || value.dce_version_id !== intent.entry.dce_version_id || value.package_id !== intent.input.package_id) {
        setHistorical(true); setEntry(null);
        setMessage("Évaluation enregistrée sur des sources remplacées. Terminez ce démarrage historique puis relisez l’Affaire avant une nouvelle préparation."); return;
      }
      if (!value.package_exists || value.package_revision < 1) throw Error("PREPARATION_READ_REQUIRED");
      setEntry(value); setPending(null);
      setMessage(`Évaluation enregistrée · ${value.package_state ?? "UNKNOWN"}. Les manques restent visibles ; aucune analyse complète ni décision GO n’est déduite. Ouvrez le wizard ci-dessous pour poursuivre.`);
      onOpened({ caseId, packageId: intent.input.package_id });
    });
  }
  return <section className="section-block" aria-label="Ouverture de ma préparation">
    <div className="section-heading"><h2>Ma préparation de l’Affaire</h2><button className="secondary-button" type="button" disabled={busy || (!!pending && !refused && !historical)} onClick={refresh}>Relire ma préparation</button></div>
    <p className="section-note">Les références proviennent du serveur et de votre affectation active. La première évaluation enregistre la préparation avec ses manques ; elle ne vaut ni accord Patron, ni conformité.</p>
    {entry && <div className="detail-panel">
      <h3>{entry.case_title}</h3><p>Sources relues : {entry.read_at} · Affaire révision {entry.case_revision} · affectation révision {entry.assignment_revision} · DCE {entry.dce_freshness}.</p>
      <p>Version DCE : {entry.dce_version_id ?? "UNKNOWN"} · empreinte du corpus admis : {entry.corpus_sha256 ?? "UNKNOWN"}.</p>
      {entry.issues.map(issue => <p key={issue}>{issueLabels[issue]}</p>)}
      {entry.package_exists ? <><p>Dernier état enregistré : {entry.package_state ?? "UNKNOWN"} · révision {entry.package_revision}. Les validations restent attachées à leurs versions exactes.</p><button className="primary-button" type="button" disabled={busy || !!pending || !entry.package_id} onClick={() => { if (entry.package_id) onOpened({ caseId, packageId: entry.package_id }); }}>Ouvrir ma préparation courante</button></> : entry.can_start && !pending && <button className="primary-button" type="button" disabled={busy || !entry.package_id || !entry.dce_version_id} onClick={start}>Démarrer ma préparation sourcée</button>}
    </div>}
    {pending && !historical && <button className="primary-button" type="button" disabled={busy} onClick={start}>Reprendre le même démarrage</button>}
    {historical && pending?.recorded && <button className="secondary-button" type="button" disabled={busy} onClick={() => { setPending(null); setEntry(null); setHistorical(false); setMessage("Évaluation historique conservée. Actualisez l’Affaire puis relisez vos sources pour la reprise."); }}>Terminer ce démarrage historique</button>}
    {message && <p role="status">{message}</p>}
  </section>;
}
