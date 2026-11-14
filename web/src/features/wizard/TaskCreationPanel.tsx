import { useLayoutEffect, useRef, useState } from "react";
import type { ApiClient } from "../../infrastructure/api";
import type { CaseDceReading, CommandReceipt } from "../../shared/types";
import type { CreateCollaboratorTaskInput } from "./taskCreationTypes";

type Props = {
  api: Pick<ApiClient, "createCollaboratorTask" | "listCollaboratorTasks">;
  caseId: string;
  assignmentId: string;
  dceVersionId: string;
  requirements: CaseDceReading["requirements"];
  sourceCurrent: boolean;
  onCreated: (taskId: string) => void;
};
const kinds: Array<[CreateCollaboratorTaskInput["task_kind"], string]> = [
  ["REQUIREMENT_CHECK", "Vérification d’exigence"], ["DOCUMENT_PREPARATION", "Préparation de pièce"],
  ["SITE_VISIT", "Visite"], ["TECHNICAL_PREPARATION", "Préparation technique"], ["ADMINISTRATIVE_PREPARATION", "Préparation administrative"],
];
export function TaskCreationPanel({ api, caseId, assignmentId, dceVersionId, requirements, sourceCurrent, onCreated }: Props) {
  const active = useRef(true), sending = useRef(false);
  useLayoutEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  const [requirementId, setRequirementId] = useState("");
  const [kind, setKind] = useState<"" | CreateCollaboratorTaskInput["task_kind"]>("");
  const [title, setTitle] = useState(""), [objective, setObjective] = useState(""), [due, setDue] = useState("");
  const [pending, setPending] = useState<{ input: CreateCollaboratorTaskInput; receipt: CommandReceipt | null } | null>(null);
  const [busy, setBusy] = useState(false), [message, setMessage] = useState(""), [refused, setRefused] = useState(false);
  const requirement = requirements.find(item => item.requirement_id === requirementId);
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (sending.current || !sourceCurrent) return;
    if (!pending && (!requirement || !kind || !title.trim() || !objective.trim())) return;
    if (!pending && due && !Number.isFinite(new Date(due).getTime())) { setMessage("Date déclarée illisible."); return; }
    const intent = pending ?? { input: { command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID(), requirement_id: requirementId, task_kind: kind as CreateCollaboratorTaskInput["task_kind"], title: title.trim(), objective: objective.trim(), ...(due ? { due_at: new Date(due).toISOString() } : {}) }, receipt: null };
    sending.current = true; setBusy(true); setMessage(""); setRefused(false); setPending(intent);
    try {
      let receipt = intent.receipt;
      if (!receipt) {
        receipt = await api.createCollaboratorTask(caseId, assignmentId, intent.input);
        if (!active.current) return;
        if (receipt.status !== "SUCCEEDED" || receipt.command_id !== intent.input.command_id || receipt.idempotency_key !== intent.input.idempotency_key || !["TASK_CREATED", "TASK_CLAIMED", "TASK_UPDATED", "TASK_COMPLETED"].includes(receipt.result_code) || receipt.aggregate_refs.length !== 1 || receipt.aggregate_refs[0].aggregate_type !== "CollaboratorTask") throw Error("TASK_RECEIPT_MISMATCH");
        setPending({ ...intent, receipt });
      }
      const list = await api.listCollaboratorTasks(caseId);
      if (!active.current) return;
      const reference = receipt.aggregate_refs[0];
      const task = list.tasks.find(item => item.task_id === reference.aggregate_id);
      if (list.case_id !== caseId || !task || task.case_id !== caseId || task.assignment_id !== assignmentId || task.requirement_id !== intent.input.requirement_id || task.task_kind !== intent.input.task_kind || task.aggregate_revision < reference.aggregate_revision) throw Error("TASK_READ_REQUIRED");
      setPending(null); setRequirementId(""); setKind(""); setTitle(""); setObjective(""); setDue("");
      setMessage(`Tâche enregistrée ou existante relue · ${task.state}. Les états et résultats historiques sont conservés ; cette création ne vaut ni réalisation ni confirmation externe.`);
      onCreated(task.task_id);
    } catch (error) {
      if (active.current) {
        const failure = error as Error & { status?: number; detail?: string };
        setRefused(error instanceof Error && (failure.status === 422 || (failure.status === 409 && failure.detail === "VERSION_CONFLICT")));
        setMessage("Création non confirmée ou refusée. Reprenez la même création ; aucune nouvelle tâche n’est déduite sans relecture.");
      }
    } finally { sending.current = false; if (active.current) setBusy(false); }
  }
  return <section className="detail-panel" aria-label="Créer une tâche sourcée">
    <h4>Créer une tâche depuis une exigence</h4>
    <p>Une exigence et un type choisis explicitement. Version DCE relue : {dceVersionId}. Les constats inconnus restent inconnus ; l’échéance éventuelle est déclarative.</p>
    {!sourceCurrent && <p role="status">Sources non courantes ou non relues : actualisez la préparation avant toute création.</p>}
    <form className="create-case-form" onSubmit={event => void submit(event)}>
      <fieldset disabled={busy || !!pending || !sourceCurrent}>
        <legend>Travail à préparer dans votre affectation</legend>
        <label><span>Exigence source de la tâche</span><select required value={requirementId} onChange={event => setRequirementId(event.target.value)}><option value="">Choisir une exigence relue</option>{requirements.map(item => <option key={item.requirement_id} value={item.requirement_id}>{item.requirement_type} — {item.source_locator_label ?? "Source UNKNOWN"}</option>)}</select></label>
        {requirement && <p>État source : {requirement.confirmation_outcome} · {requirement.uncertainty_status} · {requirement.source_locator_label ?? "UNKNOWN"}.</p>}
        <label><span>Type de tâche</span><select required value={kind} onChange={event => setKind(event.target.value as typeof kind)}><option value="">Choisir le travail</option>{kinds.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
        <label><span>Titre de la tâche</span><input required maxLength={240} value={title} onChange={event => setTitle(event.target.value)} /></label>
        <label><span>Objectif et manques à traiter</span><textarea required maxLength={2000} value={objective} onChange={event => setObjective(event.target.value)} /></label>
        <label><span>Échéance déclarée (facultative)</span><input type="datetime-local" value={due} onChange={event => setDue(event.target.value)} /></label>
      </fieldset>
      <button className="secondary-button" type="submit" disabled={busy || !sourceCurrent}>{pending ? "Reprendre la même création" : "Créer cette tâche sourcée"}</button>
    </form>
    {refused && pending && <button className="secondary-button" type="button" disabled={busy} onClick={() => { setPending(null); setRefused(false); setMessage("Refus conservé ; relisez les sources et corrigez la tâche avant une nouvelle intention."); }}>Corriger après refus certain</button>}
    {message && <p role="status">{message}</p>}
  </section>;
}
