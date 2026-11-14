import { useLayoutEffect, useRef, useState } from "react";
import type { ApiClient } from "../../infrastructure/api";
import type { CaseConsultationLinkInput, CaseConsultationOption, ConsultationOpeningInput } from "../../shared/types";

type Props = {
  api: Pick<ApiClient, "createConsultation" | "listCaseConsultationOptions" | "linkCaseConsultation">;
  caseId: string;
  caseRevision: number | undefined;
  onLinked: () => Promise<unknown>;
};
const ids = () => ({ command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID() });

// The App keys this panel by authenticated owner and case; no late response may start another act.
export function ConsultationOpeningPanel({ api, caseId, caseRevision, onLinked }: Props) {
  const active = useRef(true), sending = useRef(false);
  useLayoutEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  const [buyer, setBuyer] = useState(""), [subject, setSubject] = useState(""), [source, setSource] = useState(""), [received, setReceived] = useState("");
  const [options, setOptions] = useState<CaseConsultationOption[]>([]), [selection, setSelection] = useState("");
  const [reason, setReason] = useState(""), [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false), [message, setMessage] = useState("");
  const [refused, setRefused] = useState(false);
  const [createIntent, setCreateIntent] = useState<ConsultationOpeningInput | null>(null);
  const [linkIntent, setLinkIntent] = useState<CaseConsultationLinkInput | null>(null);
  const locked = busy || !!createIntent || !!linkIntent;
  const selected = options.find(item => item.id === selection);

  async function readOptions() {
    const result = await api.listCaseConsultationOptions(caseId);
    if (active.current) { setOptions(result.items); setSelection(""); setConfirmed(false); }
  }
  async function run(action: () => Promise<void>) {
    if (sending.current) return;
    sending.current = true; setBusy(true); setMessage("");
    try { await action(); }
    catch (error) { if (active.current) { setRefused(error instanceof Error && (error as Error & {status?:number}).status === 422); setMessage("Résultat inconnu ou refusé. Reprenez la même intention ; après rechargement, relisez les consultations et l’Affaire avant tout nouvel acte."); } }
    finally { sending.current = false; if (active.current) setBusy(false); }
  }
  function declare(event: React.FormEvent) {
    event.preventDefault();
    if (!createIntent && (!buyer.trim() || !subject.trim() || !source.trim() || !received || !Number.isFinite(new Date(received).getTime()))) return;
    const input = createIntent ?? { ...ids(), consultation_id: crypto.randomUUID(), buyer_legal_name: buyer.trim(), object_label: subject.trim(), source_reference: source.trim(), source_channel: "MANUAL_UPLOAD" as const, source_received_at: new Date(received).toISOString() };
    void run(async () => {
      setCreateIntent(input);
      const receipt = await api.createConsultation(input);
      if (!active.current) return;
      if (receipt.command_id !== input.command_id || receipt.idempotency_key !== input.idempotency_key || receipt.result_code !== "CONSULTATION_CREATED" || !receipt.aggregate_refs.some(ref => ref.aggregate_type === "DCE" && ref.aggregate_id === input.consultation_id)) throw Error("CONSULTATION_RECEIPT_MISMATCH");
      setCreateIntent(null);
      setMessage("Consultation déclarée. Relisez et sélectionnez la source avant de confirmer son rattachement ; aucune version DCE n’est admise.");
      await readOptions();
    });
  }
  function link(event: React.FormEvent) {
    event.preventDefault();
    if (!linkIntent && (!selected || !reason.trim() || !confirmed || typeof caseRevision !== "number")) return;
    const input = linkIntent ?? { ...ids(), consultation_id: selected!.id, consultation_revision: selected!.aggregate_revision, expected_case_revision: caseRevision!, reason: reason.trim() };
    void run(async () => {
      setLinkIntent(input);
      const receipt = await api.linkCaseConsultation(caseId, input);
      if (!active.current) return;
      if (receipt.command_id !== input.command_id || receipt.idempotency_key !== input.idempotency_key || receipt.result_code !== "CASE_CONSULTATION_LINKED" || !receipt.aggregate_refs.some(ref => ref.aggregate_type === "AFF" && ref.aggregate_id === caseId && ref.aggregate_revision === input.expected_case_revision + 1)) throw Error("CASE_LINK_RECEIPT_MISMATCH");
      await onLinked();
      if (active.current) { setLinkIntent(null); setMessage("Rattachement enregistré. Actualisez l’Affaire pour relire ses références serveur avant l’admission DCE."); }
    });
  }
  return <section className="section-block" aria-label="Consultation de l’Affaire">
    <div className="section-heading"><div><span className="section-kicker">ORIGINE DU DCE</span><h2>Rattacher une consultation</h2></div></div>
    <p className="section-note">Déclarez les informations reçues ou relisez vos déclarations disponibles. Ce rattachement initial est définitif dans ce parcours ; il ne vaut ni admission DCE, ni analyse, ni accord.</p>
    <form className="create-case-form" onSubmit={declare}>
      <fieldset disabled={locked}>
        <legend>Déclaration manuelle sourcée</legend>
        <label><span>Acheteur déclaré</span><input required maxLength={240} value={buyer} onChange={e => setBuyer(e.target.value)} /></label>
        <label><span>Objet de la consultation</span><input required maxLength={240} value={subject} onChange={e => setSubject(e.target.value)} /></label>
        <label><span>Référence de la source reçue</span><input required maxLength={500} value={source} onChange={e => setSource(e.target.value)} /></label>
        <label><span>Date et heure de réception déclarées</span><input required type="datetime-local" value={received} onChange={e => setReceived(e.target.value)} /></label>
        <p className="section-note">Heure locale de ce poste ; la source reste déclarative et sa validité inconnue.</p>
      </fieldset>
      <button className="secondary-button" disabled={busy || !!linkIntent} type="submit">{createIntent ? "Reprendre la déclaration exacte" : "Déclarer la consultation"}</button>
    </form>
    <button className="secondary-button" type="button" disabled={locked} onClick={() => void run(readOptions)}>Relire mes consultations disponibles</button>
    <p className="section-note">Liste partielle : au plus 50 consultations ouvertes déclarées par votre compte et encore sans Affaire liée. Aucun choix automatique.</p>
    <form className="create-case-form" onSubmit={link}>
      <fieldset disabled={locked}>
        <legend>Association explicite à cette Affaire</legend>
        <label><span>Consultation à rattacher</span><select required value={selection} onChange={e => { setSelection(e.target.value); setConfirmed(false); }}><option value="">Choisir après relecture</option>{options.map(item => <option key={item.id} value={item.id}>{item.buyer_legal_name} — {item.object_label} — {item.source_reference ?? "Source inconnue"}</option>)}</select></label>
        {selected && <p>Source : {selected.source_reference ?? "UNKNOWN"} · réception déclarée : {selected.source_received_at} · référence acheteur : {selected.external_reference ?? "UNKNOWN"} · révision {selected.aggregate_revision}. Affaire : révision {caseRevision ?? "UNKNOWN"}.</p>}
        <label><span>Motif sourcé du rattachement</span><textarea required maxLength={2000} value={reason} onChange={e => { setReason(e.target.value); setConfirmed(false); }} /></label>
        <label><input type="checkbox" checked={confirmed} onChange={e => setConfirmed(e.target.checked)} />Je confirme ce rattachement à l’Affaire et à son périmètre exact.</label>
      </fieldset>
      <button className="primary-button" type="submit" disabled={busy || !!createIntent || (!linkIntent && (!selected || !confirmed || !reason.trim() || typeof caseRevision !== "number"))}>{linkIntent ? "Reprendre le rattachement exact" : "Rattacher la consultation"}</button>
    </form>
    {refused && (createIntent || linkIntent) && <button className="secondary-button" type="button" disabled={busy} onClick={() => {
      setCreateIntent(null); setLinkIntent(null); setRefused(false); setOptions([]); setSelection(""); setConfirmed(false);
      setMessage("Refus conservé côté serveur. Relisez les consultations et les références de l’Affaire avant de préparer une nouvelle intention.");
    }}>Terminer l’intention refusée et relire</button>}
    {typeof caseRevision !== "number" && <p role="alert">Révision de l’Affaire inconnue : rattachement bloqué, actualisez les références serveur.</p>}
    {message && <p role="status">{message}</p>}
  </section>;
}
