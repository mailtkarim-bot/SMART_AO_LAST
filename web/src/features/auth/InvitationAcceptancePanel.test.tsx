import {fireEvent,render,screen,waitFor} from "@testing-library/react";
import {describe,it,expect,vi} from "vitest";
import {InvitationAcceptancePanel} from "./InvitationAcceptancePanel";

describe("InvitationAcceptancePanel",()=>{
 it("verifies the exact secret before explicit acceptance without opening a session",async()=>{
  const api={verifyInvitation:vi.fn().mockResolvedValue(undefined),acceptInvitation:vi.fn().mockResolvedValue(undefined)};
  render(<InvitationAcceptancePanel api={api}/>);
  fireEvent.change(screen.getByLabelText("Secret d’invitation reçu"),{target:{value:"synthetic-invitation"}});
  expect(screen.getByRole("button",{name:"Accepter l’invitation"})).toBeDisabled();
  fireEvent.click(screen.getByRole("button",{name:"Vérifier l’invitation"}));
  await screen.findByText(/Invitation vérifiée/);
  fireEvent.change(screen.getByLabelText("Mot de passe du compte invité"),{target:{value:"Synthetic#Password123"}});
  fireEvent.change(screen.getByLabelText("Confirmer ce mot de passe"),{target:{value:"Synthetic#Password123"}});
  fireEvent.click(screen.getByRole("button",{name:"Accepter l’invitation"}));
  await waitFor(()=>expect(api.acceptInvitation).toHaveBeenCalledWith("synthetic-invitation","Synthetic#Password123"));
  await screen.findByText(/Connectez-vous ensuite/);
  expect(screen.getByLabelText("Secret d’invitation reçu")).toHaveValue("");
 });
 it("invalidates verification after editing the secret and refuses mismatched passwords",async()=>{
  const api={verifyInvitation:vi.fn().mockResolvedValue(undefined),acceptInvitation:vi.fn()};render(<InvitationAcceptancePanel api={api}/>);
  fireEvent.change(screen.getByLabelText("Secret d’invitation reçu"),{target:{value:"secret-a"}});fireEvent.click(screen.getByRole("button",{name:"Vérifier l’invitation"}));
  await screen.findByText(/Invitation vérifiée/);
  fireEvent.change(screen.getByLabelText("Secret d’invitation reçu"),{target:{value:"secret-b"}});
  fireEvent.change(screen.getByLabelText("Mot de passe du compte invité"),{target:{value:"Synthetic#Password123"}});
  fireEvent.change(screen.getByLabelText("Confirmer ce mot de passe"),{target:{value:"Different#Password123"}});
  expect(screen.getByRole("button",{name:"Accepter l’invitation"})).toBeDisabled();expect(api.acceptInvitation).not.toHaveBeenCalled();
 });
});
