import { useLayoutEffect, useRef, useState } from "react";
import type { ApiClient } from "../../infrastructure/api";
import type { InvitationReceipt, TeamAssignmentInput, TeamMemberOption, TeamScopeAction, TeamScopeAmendInput } from "../../shared/types";

const actions: ReadonlyArray<[TeamScopeAction, string]> = [
  ["case.dce.read", "Lire le DCE de cette Affaire"],
  ["case.handover.receipt.write", "Recevoir la passation exacte (profil Responsable)"],
  ["dce.requirement.confirm", "Confirmer les exigences dans son périmètre"],
  ["document.administrative.read", "Lire les pièces administratives autorisées"],
  ["preparation.transmit", "Transmettre une préparation à revue humaine"],
  ["assignment.acknowledge", "Accuser réception de l’affectation"],
  ["assignment.clarify", "Demander une clarification"],
  ["assignment.history.read", "Lire l’historique de l’affectation"],
  ["assignment.unavailability", "Déclarer une indisponibilité"],
  ["work.task.read", "Lire les tâches et points à résoudre"],
  ["work.task.write", "Préparer les tâches de cette Affaire"],
  ["preparation.readiness.write", "Déclarer la préparation au contrôle humain"],
  ["preparation.document.write", "Préparer les pièces de réponse autorisées"],
  ["preparation.capability.propose", "Proposer un moyen sourcé pour l’Affaire"],
  ["preparation.capability.gap.report", "Signaler un manque de moyens"],
  ["preparation.review.request", "Demander une revue de préparation"],
  ["case.partner.read", "Lire les partenaires dans son périmètre"],
  ["case.partner.write", "Préparer les consultations partenaires"],
];
const isAction = (value: string): value is TeamScopeAction => actions.some(([action]) => action === value);
const ids = () => ({ command_id: crypto.randomUUID(), idempotency_key: crypto.randomUUID(), correlation_id: crypto.randomUUID() });
type WriteIntent = ({ kind: "CREATE"; caseId: string; input: TeamAssignmentInput } | { kind: "AMEND"; assignmentId: string; input: TeamScopeAmendInput }) & { membershipId: string };
type Props = { api: Pick<ApiClient, "listTeamMembers" | "issueInvitation" | "reissueInvitation" | "createTeamAssignment" | "amendTeamAssignment">; caseId?: string; caseRevision?: number };

export function TeamAccessPanel({ api, caseId, caseRevision }: Props) {
  const active = useRef(true), sending = useRef(false);
  useLayoutEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  const [members, setMembers] = useState<TeamMemberOption[]>([]), [tenant, setTenant] = useState("");
  const [email, setEmail] = useState(""), [profile, setProfile] = useState<"" | "RESPONSABLE" | "EXPERT">("");
  const [secret, setSecret] = useState<InvitationReceipt | null>(null), [busy, setBusy] = useState(false), [message, setMessage] = useState("");
  const [invitationUnknown, setInvitationUnknown] = useState(false), [refused, setRefused] = useState(false);
  const [invitationMfaRefused, setInvitationMfaRefused] = useState(false);
  const [selected, setSelected] = useState(""), [starts, setStarts] = useState(""), [ends, setEnds] = useState("");
  const [scope, setScope] = useState<TeamScopeAction[]>([]), [confirmed, setConfirmed] = useState(false), [intent, setIntent] = useState<WriteIntent | null>(null);
  const member = members.find(item => item.membership_id === selected);
  const existing = member?.assignment;
  const unsupported = !!existing && (existing.scope_actions.some(value => !isAction(value)) || existing.scope_classifications.length !== 1 || existing.scope_classifications[0] !== "INTERNAL_OPERATIONAL");

  async function read(resetSelection = true) {
    const result = await api.listTeamMembers(caseId);
    if (!active.current) return;
    if ((result.case_id ?? null) !== (caseId ?? null)) throw Error("Relecture d’équipe discordante ; aucun droit proposé.");
    setMembers(result.items); setTenant(result.tenant_id); setInvitationUnknown(false); setInvitationMfaRefused(false);
    if (resetSelection) { setSelected(""); setScope([]); setConfirmed(false); }
    return result;
  }
  async function run(action: () => Promise<unknown>) {
    if (sending.current) return;
    sending.current = true; setBusy(true); setMessage(""); setRefused(false);
    try { await action(); }
    catch (error) {
      if (active.current) {
        const failure = error as Error & {status?:number;detail?:string};
        setRefused(error instanceof Error && (failure.status === 422 || (failure.status === 409 && failure.detail === "VERSION_CONFLICT")));
        setMessage(error instanceof Error ? error.message : "Action refusée ou résultat inconnu ; relisez l’état serveur avant un nouvel acte.");
      }
    } finally { sending.current = false; if (active.current) setBusy(false); }
  }
  function issue(reissueId?: string) {
    void run(async () => {
      setSecret(null); setInvitationUnknown(true); setInvitationMfaRefused(false);
      let result: InvitationReceipt;
      try {
        result = reissueId ? await api.reissueInvitation(reissueId) : await api.issueInvitation(email.trim(), profile as "RESPONSABLE" | "EXPERT");
      } catch (error) {
        const failure = error as Error & { status?: number; detail?: string };
        if (active.current && error instanceof Error && failure.status === 403 && failure.detail === "STEP_UP_REQUIRED") setInvitationMfaRefused(true);
        throw error;
      }
      if (!active.current) return;
      setSecret(result); setInvitationUnknown(false);
      setMessage("Invitation nominative émise. Aucun courriel envoyé par ce poste. Copiez personnellement le secret ; il ne sera pas relu depuis le serveur.");
    });
  }
  function selectMember(id: string) {
    const assignment = members.find(item => item.membership_id === id)?.assignment;
    setSelected(id); setConfirmed(false);
    setScope(assignment?.scope_actions.filter(isAction) ?? []);
  }
  function assign(event: React.FormEvent) {
    event.preventDefault();
    if (!intent && (!caseId || member?.membership_state !== "ACTIVE" || !scope.length || !confirmed || unsupported)) return;
    let next = intent;
    if (!next) {
      if (existing) {
        if (existing.state !== "ACTIVE") return;
        next = { kind: "AMEND", membershipId: selected, assignmentId: existing.assignment_id, input: { ...ids(), expected_revision: existing.aggregate_revision, scope_actions: [...scope].sort(), scope_classifications: ["INTERNAL_OPERATIONAL"] } };
      } else {
        if (typeof caseRevision !== "number" || !starts) return;
        if (!Number.isFinite(new Date(starts).getTime()) || (ends && (!Number.isFinite(new Date(ends).getTime()) || new Date(ends) <= new Date(starts)))) {
          setMessage("La fin doit suivre le début déclaré."); return;
        }
        next = { kind: "CREATE", membershipId: selected, caseId: caseId!, input: { ...ids(), assignment_id: crypto.randomUUID(), target_membership_id: selected, expected_case_revision: caseRevision, starts_at: new Date(starts).toISOString(), ...(ends ? { ends_at: new Date(ends).toISOString() } : {}), scope_actions: [...scope].sort(), scope_classifications: ["INTERNAL_OPERATIONAL"] } };
      }
    }
    const write = next;
    void run(async () => {
      setIntent(write);
      const receipt = write.kind === "CREATE" ? await api.createTeamAssignment(write.caseId, write.input) : await api.amendTeamAssignment(write.assignmentId, write.input);
      if (!active.current) return;
      const expectedId = write.kind === "CREATE" ? write.input.assignment_id : write.assignmentId;
      const expectedRevision = write.kind === "CREATE" ? 0 : write.input.expected_revision + 1;
      const expectedCode = write.kind === "CREATE" ? "CASE_ASSIGNMENT_CREATED" : "CASE_ASSIGNMENT_SCOPE_AMENDED";
      if (receipt.command_id !== write.input.command_id || receipt.idempotency_key !== write.input.idempotency_key || receipt.result_code !== expectedCode || !receipt.aggregate_refs.some(ref => ref.aggregate_type === "Assignment" && ref.aggregate_id === expectedId && ref.aggregate_revision === expectedRevision)) throw Error("Reçu d’affectation discordant ; conservez cette intention.");
      const reread = await read(false);
      if (!active.current) return;
      const registered = reread?.items.find(item => item.membership_id === write.membershipId)?.assignment;
      if (!registered || registered.assignment_id !== expectedId || registered.aggregate_revision !== expectedRevision || JSON.stringify([...registered.scope_actions].sort()) !== JSON.stringify([...write.input.scope_actions].sort()) || JSON.stringify(registered.scope_classifications) !== JSON.stringify(write.input.scope_classifications)) throw Error("Relecture d’affectation non confirmée ; reprenez le même acte sans en déduire de nouveaux droits.");
      setIntent(null); setConfirmed(false);
      setMessage(write.kind === "CREATE" ? "Affectation créée et relue. Le collaborateur doit se connecter, valider sa MFA et relire son périmètre ; aucun accord métier n’est transféré." : "Droits révisés et relus sur cette affectation exacte. Le collaborateur doit actualiser son contexte ; aucun accord ni validation métier n’est transféré.");
    });
  }
  return <section className="section-block" aria-label="Équipe et invitations">
    <div className="section-heading"><h2>Inviter et affecter l’équipe</h2><button className="secondary-button" type="button" disabled={busy || !!intent} onClick={() => void run(() => read())}>Relire les membres et invitations</button></div>
    <p className="section-note">Actes Patron soumis aux droits et à la MFA serveur. Le profil Responsable permet la préparation et la réception dans le périmètre affecté ; Expert reste un avis sourcé. Aucun profil ne donne les droits Patron ni les finances privées.</p>
    <p>Tenant ID à communiquer après relecture serveur : {tenant || "UNKNOWN"}. Liste partielle : au plus 50 membres collaborateurs de cette entreprise.</p>
    <form className="create-case-form" onSubmit={event => { event.preventDefault(); if (email.trim() && profile && !invitationUnknown) issue(); }}>
      <fieldset disabled={busy || invitationUnknown || !!intent}><legend>Invitation nominative</legend>
        <label><span>Email du collaborateur invité</span><input required type="email" autoComplete="off" maxLength={320} value={email} onChange={event => setEmail(event.target.value)} /></label>
        <label><span>Profil opérationnel demandé</span><select required value={profile} onChange={event => setProfile(event.target.value as typeof profile)}><option value="">Choisir explicitement</option><option value="RESPONSABLE">Responsable — préparation / conduite dans son périmètre</option><option value="EXPERT">Expert — contribution dans son périmètre</option></select></label>
        <button className="primary-button" type="submit">Inviter cette personne</button>
      </fieldset>
    </form>
    {invitationUnknown && <p role="status">{invitationMfaRefused
      ? "Invitation refusée : vérification MFA récente requise. Validez le step-up, puis relisez les membres avant un nouvel acte. Aucun nouveau secret retourné."
      : "Résultat de l’invitation inconnu. Relisez les membres avant de créer une autre invitation ; si nécessaire, réémettez le secret de l’invitation relue."}</p>}
    {secret && <div className="detail-panel"><p>Expiration : {secret.expires_at}. Une réémission invalide le secret précédent.</p><label><span>Secret d’invitation à copier</span><input type="password" autoComplete="off" readOnly value={secret.token} onFocus={event => event.target.select()} /></label><button className="secondary-button" type="button" onClick={() => setSecret(null)}>Masquer le secret</button></div>}
    <ul>{members.map(item => <li key={item.membership_id}><strong>{item.email}</strong> · {item.operational_profile ?? "Profil UNKNOWN"} · {item.membership_state}{item.membership_state === "INVITED" && <span> · expiration du secret : {item.invitation_expires_at ?? "UNKNOWN"}</span>}{item.membership_state === "INVITED" && item.invitation_id && <button className="secondary-button" type="button" disabled={busy || !!intent} onClick={() => issue(item.invitation_id!)}>Réémettre pour {item.email}</button>}</li>)}</ul>
    {caseId && <form className="create-case-form" onSubmit={assign}>
      <fieldset disabled={busy || !!intent}><legend>Affectation explicite à l’Affaire courante</legend>
        <p>Révision Affaire : {caseRevision ?? "UNKNOWN"}. Toutes les dates sont déclarées à l’heure locale de ce poste. Classification limitée à INTERNAL_OPERATIONAL.</p>
        <label><span>Membre à affecter à l’Affaire</span><select required value={selected} onChange={event => selectMember(event.target.value)}><option value="">Sélectionner un membre actif relu</option>{members.filter(item => item.membership_state === "ACTIVE").map(item => <option key={item.membership_id} value={item.membership_id}>{item.email} — {item.operational_profile ?? "Profil UNKNOWN"}</option>)}</select></label>
        {existing ? <p>Affectation relue : {existing.assignment_id} · révision {existing.aggregate_revision} · {existing.state}. Période conservée : {existing.starts_at} → {existing.ends_at ?? "fin non déclarée"}. La révision des droits ne réactive pas une affectation suspendue ou expirée.</p> : <>
          <label><span>Début déclaré de l’affectation</span><input required type="datetime-local" value={starts} onChange={event => { setStarts(event.target.value); setConfirmed(false); }} /></label>
          <label><span>Fin déclarée (facultative)</span><input type="datetime-local" value={ends} onChange={event => { setEnds(event.target.value); setConfirmed(false); }} /></label>
        </>}
        {unsupported && <p role="alert">Droits enregistrés hors du contrat proposé : {existing?.scope_actions.join(", ")}. Aucune réécriture de cette portée n’est proposée.</p>}
        {actions.map(([value, label]) => <label key={value}><input type="checkbox" checked={scope.includes(value)} onChange={event => { setScope(current => event.target.checked ? [...current, value] : current.filter(item => item !== value)); setConfirmed(false); }} />{label}</label>)}
        <label><input type="checkbox" checked={confirmed} onChange={event => setConfirmed(event.target.checked)} />Je confirme cette affectation et chacun des droits sélectionnés sur cette Affaire exacte.</label>
      </fieldset>
      <button className="primary-button" type="submit" disabled={busy || (!intent && (!confirmed || !selected || !scope.length || unsupported || (existing ? existing.state !== "ACTIVE" : !starts || typeof caseRevision !== "number")))}>{intent ? "Reprendre l’affectation exacte" : existing ? "Réviser les droits de cette affectation" : "Créer cette affectation"}</button>
    </form>}
    {refused && intent && <button className="secondary-button" type="button" disabled={busy} onClick={() => void run(async () => { await read(); if (active.current) { setIntent(null); setMessage("Refus conservé. Sources relues ; préparez et confirmez une nouvelle intention."); } })}>Relire après refus certain</button>}
    {message && <p role="status">{message}</p>}
  </section>;
}
