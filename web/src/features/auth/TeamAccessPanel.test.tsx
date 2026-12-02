import {fireEvent,render,screen,waitFor} from "@testing-library/react";
import {describe,it,expect,vi} from "vitest";
import {TeamAccessPanel} from "./TeamAccessPanel";
const member={membership_id:"member-1",email:"conducteur@synthetic.invalid",operational_profile:"RESPONSABLE" as const,membership_state:"ACTIVE",invitation_id:null,invitation_expires_at:null};
function setup(){
 const api={
  listTeamMembers:vi.fn().mockResolvedValue({tenant_id:"tenant-1",case_id:"case-1",coverage:"PARTIAL",items:[member]}),
  issueInvitation:vi.fn().mockResolvedValue({invitation_id:"invite-1",token:"synthetic-only-secret",expires_at:"2026-11-20T12:00:00Z"}),
  reissueInvitation:vi.fn(),
  amendTeamAssignment:vi.fn().mockImplementation(async(id,input)=>{
   api.listTeamMembers.mockResolvedValue({tenant_id:"tenant-1",case_id:"case-1",coverage:"PARTIAL",items:[{...member,assignment:{assignment_id:id,aggregate_revision:input.expected_revision+1,state:"ACTIVE",starts_at:"2026-11-13T08:00:00Z",ends_at:null,scope_actions:input.scope_actions,scope_classifications:input.scope_classifications}}]});
   return {status:"SUCCEEDED",command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:"CASE_ASSIGNMENT_SCOPE_AMENDED",aggregate_refs:[{aggregate_type:"Assignment",aggregate_id:id,aggregate_revision:input.expected_revision+1}]};
  }),
  createTeamAssignment:vi.fn().mockImplementation(async(_id,input)=>{
   api.listTeamMembers.mockResolvedValue({tenant_id:"tenant-1",case_id:"case-1",coverage:"PARTIAL",items:[{...member,assignment:{assignment_id:input.assignment_id,aggregate_revision:0,state:"ACTIVE",starts_at:input.starts_at,ends_at:input.ends_at??null,scope_actions:input.scope_actions,scope_classifications:input.scope_classifications}}]});
   return {status:"SUCCEEDED",command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:"CASE_ASSIGNMENT_CREATED",aggregate_refs:[{aggregate_type:"Assignment",aggregate_id:input.assignment_id,aggregate_revision:0}]};
  }),
 };
 return{api,element:<TeamAccessPanel api={api} caseId="case-1" caseRevision={2}/>};
}

describe("TeamAccessPanel",()=>{
 it("requires explicit profile and never issues an invitation on a read",async()=>{
  const s=setup();render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);expect(s.api.issueInvitation).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText("Email du collaborateur invité"),{target:{value:"preparateur@synthetic.invalid"}});
  fireEvent.change(screen.getByLabelText("Profil opérationnel demandé"),{target:{value:"RESPONSABLE"}});
  fireEvent.click(screen.getByRole("button",{name:"Inviter cette personne"}));await waitFor(()=>expect(s.api.issueInvitation).toHaveBeenCalledWith("preparateur@synthetic.invalid","RESPONSABLE"));
  expect(screen.getByLabelText("Secret d’invitation à copier")).toHaveAttribute("type","password");expect(screen.queryByText("synthetic-only-secret")).toBeNull();
 });
 it("assigns only a reread active member with explicit nonfinancial rights and exact case revision",async()=>{
  const s=setup();render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);
  fireEvent.change(screen.getByLabelText("Membre à affecter à l’Affaire"),{target:{value:member.membership_id}});
  fireEvent.change(screen.getByLabelText("Début déclaré de l’affectation"),{target:{value:"2026-11-13T10:00"}});
  fireEvent.click(screen.getByLabelText("Lire le DCE de cette Affaire"));fireEvent.click(screen.getByLabelText(/Je confirme cette affectation/));
  fireEvent.click(screen.getByRole("button",{name:"Créer cette affectation"}));
  await waitFor(()=>expect(s.api.createTeamAssignment).toHaveBeenCalledOnce());
  expect(s.api.createTeamAssignment).toHaveBeenCalledWith("case-1",expect.objectContaining({target_membership_id:member.membership_id,expected_case_revision:2,scope_actions:["case.dce.read"],scope_classifications:["INTERNAL_OPERATIONAL"]}));
  await screen.findByText(/Affectation créée et relue/);
 });
 it("keeps the exact assignment intent on network loss",async()=>{
  const s=setup();s.api.createTeamAssignment.mockRejectedValueOnce(new TypeError("offline"));render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);
  fireEvent.change(screen.getByLabelText("Membre à affecter à l’Affaire"),{target:{value:member.membership_id}});fireEvent.change(screen.getByLabelText("Début déclaré de l’affectation"),{target:{value:"2026-11-13T10:00"}});fireEvent.click(screen.getByLabelText("Lire le DCE de cette Affaire"));fireEvent.click(screen.getByLabelText(/Je confirme cette affectation/));fireEvent.click(screen.getByRole("button",{name:"Créer cette affectation"}));
  fireEvent.click(await screen.findByRole("button",{name:"Reprendre l’affectation exacte"}));await waitFor(()=>expect(s.api.createTeamAssignment).toHaveBeenCalledTimes(2));expect(s.api.createTeamAssignment.mock.calls[1]).toEqual(s.api.createTeamAssignment.mock.calls[0]);
 });
});

it("does not confirm an assignment receipt from a different command",async()=>{
 const s=setup();s.api.createTeamAssignment.mockImplementation(async(_id,input)=>({status:"SUCCEEDED",command_id:"other-command",idempotency_key:input.idempotency_key,result_code:"CASE_ASSIGNMENT_CREATED",aggregate_refs:[{aggregate_type:"Assignment",aggregate_id:input.assignment_id,aggregate_revision:0}]}));render(s.element);
 fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);
 fireEvent.change(screen.getByLabelText("Membre à affecter à l’Affaire"),{target:{value:member.membership_id}});fireEvent.change(screen.getByLabelText("Début déclaré de l’affectation"),{target:{value:"2026-11-13T10:00"}});fireEvent.click(screen.getByLabelText("Lire le DCE de cette Affaire"));fireEvent.click(screen.getByLabelText(/Je confirme cette affectation/));fireEvent.click(screen.getByRole("button",{name:"Créer cette affectation"}));
 await screen.findByText(/Reçu d’affectation discordant/);
 expect(screen.getByRole("button",{name:"Reprendre l’affectation exacte"})).toBeEnabled();
});

it("amends the reread exact assignment only after explicit confirmation of added task rights",async()=>{
 const s=setup();s.api.listTeamMembers.mockResolvedValue({tenant_id:"tenant-1",case_id:"case-1",coverage:"PARTIAL",items:[{...member,assignment:{assignment_id:"assignment-1",aggregate_revision:4,state:"ACTIVE",starts_at:"2026-11-13T08:00:00Z",ends_at:null,scope_actions:["case.dce.read"],scope_classifications:["INTERNAL_OPERATIONAL"]}}]});render(s.element);
 fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);
 fireEvent.change(screen.getByLabelText("Membre à affecter à l’Affaire"),{target:{value:member.membership_id}});
 expect(screen.getByLabelText("Lire le DCE de cette Affaire")).toBeChecked();
 fireEvent.click(screen.getByLabelText("Lire les tâches et points à résoudre"));fireEvent.click(screen.getByLabelText("Préparer les tâches de cette Affaire"));
 expect(s.api.amendTeamAssignment).not.toHaveBeenCalled();fireEvent.click(screen.getByLabelText(/Je confirme cette affectation/));
 fireEvent.click(screen.getByRole("button",{name:"Réviser les droits de cette affectation"}));
 await waitFor(()=>expect(s.api.amendTeamAssignment).toHaveBeenCalledOnce());
 expect(s.api.amendTeamAssignment).toHaveBeenCalledWith("assignment-1",expect.objectContaining({expected_revision:4,scope_actions:["case.dce.read","work.task.read","work.task.write"],scope_classifications:["INTERNAL_OPERATIONAL"]}));
 expect(s.api.createTeamAssignment).not.toHaveBeenCalled();
});

it("does not claim a scope was reread when the returned assignment is older than its receipt",async()=>{
 const s=setup();s.api.listTeamMembers.mockResolvedValue({tenant_id:"tenant-1",case_id:"case-1",coverage:"PARTIAL",items:[{...member,assignment:{assignment_id:"assignment-1",aggregate_revision:4,state:"ACTIVE",starts_at:"2026-11-13T08:00:00Z",ends_at:null,scope_actions:["case.dce.read"],scope_classifications:["INTERNAL_OPERATIONAL"]}}]});s.api.amendTeamAssignment.mockImplementation(async(id,input)=>({status:"SUCCEEDED",command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:"CASE_ASSIGNMENT_SCOPE_AMENDED",aggregate_refs:[{aggregate_type:"Assignment",aggregate_id:id,aggregate_revision:input.expected_revision+1}]}));render(s.element);
 fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);fireEvent.change(screen.getByLabelText("Membre à affecter à l’Affaire"),{target:{value:member.membership_id}});fireEvent.click(screen.getByLabelText("Lire les tâches et points à résoudre"));fireEvent.click(screen.getByLabelText(/Je confirme cette affectation/));fireEvent.click(screen.getByRole("button",{name:"Réviser les droits de cette affectation"}));
 await screen.findByText(/Relecture d’affectation non confirmée/);expect(screen.getByRole("button",{name:"Reprendre l’affectation exacte"})).toBeEnabled();
});

it.each(["VERSION_CONFLICT","COMMAND_IN_PROGRESS"])("only permits a new source read for the certain %s conflict",async(detail)=>{
 const s=setup();s.api.amendTeamAssignment.mockRejectedValueOnce(Object.assign(new Error(detail),{status:409,detail}));s.api.listTeamMembers.mockResolvedValue({tenant_id:"tenant-1",case_id:"case-1",coverage:"PARTIAL",items:[{...member,assignment:{assignment_id:"assignment-1",aggregate_revision:4,state:"ACTIVE",starts_at:"2026-11-13T08:00:00Z",ends_at:null,scope_actions:["case.dce.read"],scope_classifications:["INTERNAL_OPERATIONAL"]}}]});render(s.element);
 fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));await screen.findByText(member.email);fireEvent.change(screen.getByLabelText("Membre à affecter à l’Affaire"),{target:{value:member.membership_id}});fireEvent.click(screen.getByLabelText("Lire les tâches et points à résoudre"));fireEvent.click(screen.getByLabelText(/Je confirme cette affectation/));fireEvent.click(screen.getByRole("button",{name:"Réviser les droits de cette affectation"}));await screen.findByText(detail);
 if(detail==="VERSION_CONFLICT"){
  fireEvent.click(screen.getByRole("button",{name:"Relire après refus certain"}));await waitFor(()=>expect(screen.queryByRole("button",{name:"Reprendre l’affectation exacte"})).toBeNull());expect(s.api.amendTeamAssignment).toHaveBeenCalledOnce();
 }else expect(screen.queryByRole("button",{name:"Relire après refus certain"})).toBeNull();
});

it("shows a certain MFA refusal without allowing a new invitation before rereading", async () => {
 const s=setup();s.api.issueInvitation.mockRejectedValueOnce(Object.assign(new Error("STEP_UP_REQUIRED"),{status:403,detail:"STEP_UP_REQUIRED"}));render(s.element);
 fireEvent.change(screen.getByLabelText("Email du collaborateur invité"),{target:{value:"preparateur@synthetic.invalid"}});
 fireEvent.change(screen.getByLabelText("Profil opérationnel demandé"),{target:{value:"RESPONSABLE"}});
 fireEvent.click(screen.getByRole("button",{name:"Inviter cette personne"}));
 await screen.findByText(/Invitation refusée.*MFA/);
 expect(screen.queryByText(/Résultat de l’invitation inconnu/)).toBeNull();
 expect(screen.getByRole("button",{name:"Inviter cette personne"})).toBeDisabled();
 expect(screen.queryByLabelText("Secret d’invitation à copier")).toBeNull();
 expect(s.api.issueInvitation).toHaveBeenCalledOnce();
 fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));
 await waitFor(()=>expect(screen.getByRole("button",{name:"Inviter cette personne"})).toBeEnabled());
 expect(screen.queryByText(/Invitation refusée.*MFA/)).toBeNull();
 expect(s.api.issueInvitation).toHaveBeenCalledOnce();
});

it("keeps an invitation with a lost response unknown and never retries on its own",async()=>{
 const s=setup();s.api.issueInvitation.mockRejectedValueOnce(new TypeError("network response lost"));render(s.element);
 fireEvent.change(screen.getByLabelText("Email du collaborateur invité"),{target:{value:"preparateur@synthetic.invalid"}});
 fireEvent.change(screen.getByLabelText("Profil opérationnel demandé"),{target:{value:"RESPONSABLE"}});
 fireEvent.click(screen.getByRole("button",{name:"Inviter cette personne"}));
 await screen.findByText(/Résultat de l’invitation inconnu/);
 expect(screen.queryByText(/Invitation refusée.*MFA/)).toBeNull();
 expect(screen.getByRole("button",{name:"Inviter cette personne"})).toBeDisabled();
 expect(s.api.issueInvitation).toHaveBeenCalledOnce();
});

it("does not unlock invitations when the source reread is itself refused",async()=>{
 const s=setup();const refusal=Object.assign(new Error("STEP_UP_REQUIRED"),{status:403,detail:"STEP_UP_REQUIRED"});
 s.api.issueInvitation.mockRejectedValueOnce(refusal);s.api.listTeamMembers.mockRejectedValueOnce(refusal);render(s.element);
 fireEvent.change(screen.getByLabelText("Email du collaborateur invité"),{target:{value:"preparateur@synthetic.invalid"}});
 fireEvent.change(screen.getByLabelText("Profil opérationnel demandé"),{target:{value:"RESPONSABLE"}});
 fireEvent.click(screen.getByRole("button",{name:"Inviter cette personne"}));await screen.findByText(/Invitation refusée.*MFA/);
 fireEvent.click(screen.getByRole("button",{name:"Relire les membres et invitations"}));
 await waitFor(()=>expect(screen.getByRole("button",{name:"Relire les membres et invitations"})).toBeEnabled());
 expect(screen.getByRole("button",{name:"Inviter cette personne"})).toBeDisabled();expect(screen.getByText(/Invitation refusée.*MFA/)).toBeInTheDocument();
 expect(screen.queryByLabelText("Secret d’invitation à copier")).toBeNull();expect(s.api.issueInvitation).toHaveBeenCalledOnce();
});
