import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { ConsultationOpeningPanel } from "./ConsultationOpeningPanel";

const option = { id: "consultation-1", aggregate_revision: 3, buyer_legal_name: "Acheteur synthétique", object_label: "École", external_reference: null, source_reference: "RC synthétique", source_received_at: "2026-11-13T09:00:00Z" };
function setup() {
  const api = { listCaseConsultationOptions: vi.fn().mockResolvedValue({ coverage: "PARTIAL", items: [option] }), createConsultation: vi.fn().mockImplementation(async (input) => ({ status: "SUCCEEDED", command_id:input.command_id,idempotency_key:input.idempotency_key,result_code: "CONSULTATION_CREATED", aggregate_refs: [{ aggregate_type: "DCE", aggregate_id: input.consultation_id, aggregate_revision: 0 }] })), linkCaseConsultation: vi.fn().mockImplementation(async (_id,input) => ({ status: "SUCCEEDED", command_id:input.command_id,idempotency_key:input.idempotency_key,result_code: "CASE_CONSULTATION_LINKED", aggregate_refs: [{ aggregate_type: "AFF", aggregate_id: "case-1", aggregate_revision: 5 }] })) };
  const onLinked = vi.fn().mockResolvedValue(undefined);
  return { api, onLinked, element: <ConsultationOpeningPanel api={api} caseId="case-1" caseRevision={4} onLinked={onLinked} /> };
}
async function selectExisting() {
  fireEvent.click(screen.getByRole("button", { name: "Relire mes consultations disponibles" }));
  await screen.findByRole("option", { name: /Acheteur synthétique/ });
  fireEvent.change(screen.getByLabelText("Consultation à rattacher"), { target: { value: option.id } });
  fireEvent.change(screen.getByLabelText("Motif sourcé du rattachement"), { target: { value: "RC reçu pour ce lot" } });
  fireEvent.click(screen.getByLabelText(/Je confirme ce rattachement/));
}
describe("ConsultationOpeningPanel", () => {
  it("requires an explicit choice, reason and human act before linking exact revisions", async () => {
    const s = setup(); render(s.element);
    expect(screen.getByRole("button", { name: "Rattacher la consultation" })).toBeDisabled();
    await selectExisting();
    expect(s.api.linkCaseConsultation).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", { name: "Rattacher la consultation" }));
    await waitFor(() => expect(s.onLinked).toHaveBeenCalledOnce());
    expect(s.api.linkCaseConsultation).toHaveBeenCalledWith("case-1", expect.objectContaining({ consultation_id: option.id, consultation_revision: 3, expected_case_revision: 4, reason: "RC reçu pour ce lot", command_id: expect.any(String), idempotency_key: expect.any(String) }));
    expect(s.api.createConsultation).not.toHaveBeenCalled();
  });
  it("declares a consultation without linking it implicitly", async () => {
    const s = setup(); render(s.element);
    for (const [label, value] of [["Acheteur déclaré", "Acheteur synthétique"], ["Objet de la consultation", "École"], ["Référence de la source reçue", "RC synthétique"], ["Date et heure de réception déclarées", "2026-11-13T09:00"]]) {
      fireEvent.change(screen.getByLabelText(label), { target: { value } });
    }
    fireEvent.click(screen.getByRole("button", { name: "Déclarer la consultation" }));
    await waitFor(() => expect(s.api.listCaseConsultationOptions).toHaveBeenCalledOnce());
    expect(s.api.createConsultation).toHaveBeenCalledWith(expect.objectContaining({ source_reference: "RC synthétique", source_channel: "MANUAL_UPLOAD", source_received_at: expect.stringMatching(/Z$/), consultation_id: expect.any(String) }));
    expect(s.api.linkCaseConsultation).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Rattacher la consultation" })).toBeDisabled();
  });
  it("replays an uncertain link with identical identifiers and payload", async () => {
    const s = setup(); s.api.linkCaseConsultation.mockRejectedValueOnce(new TypeError("offline")); render(s.element);
    await selectExisting();
    fireEvent.click(screen.getByRole("button", { name: "Rattacher la consultation" }));
    await screen.findByText(/Résultat inconnu/);
    fireEvent.click(screen.getByRole("button", { name: "Reprendre le rattachement exact" }));
    await waitFor(() => expect(s.onLinked).toHaveBeenCalledOnce());
    expect(s.api.linkCaseConsultation.mock.calls[1]).toEqual(s.api.linkCaseConsultation.mock.calls[0]);
  });
  it("discards a late declaration response after leaving the owning case", async () => {
    const s = setup(); let resolve!: (x: unknown) => void;
    s.api.createConsultation.mockImplementation(() => new Promise(r => { resolve = r; }));
    const { unmount } = render(s.element);
    for (const [label, value] of [["Acheteur déclaré", "Acheteur"], ["Objet de la consultation", "École"], ["Référence de la source reçue", "RC"], ["Date et heure de réception déclarées", "2026-11-13T09:00"]]) fireEvent.change(screen.getByLabelText(label), { target: { value } });
    fireEvent.click(screen.getByRole("button", { name: "Déclarer la consultation" }));
    unmount(); resolve({ status: "SUCCEEDED", command_id:"late-command",idempotency_key:"late-key",result_code: "CONSULTATION_CREATED", aggregate_refs: [] });
    await Promise.resolve();
    expect(s.api.listCaseConsultationOptions).not.toHaveBeenCalled();
    expect(s.api.linkCaseConsultation).not.toHaveBeenCalled();
  });
  it("keeps linking blocked when the case revision is unknown", async () => {
    const s = setup(); render(<ConsultationOpeningPanel api={s.api} caseId="case-1" caseRevision={undefined} onLinked={s.onLinked} />);
    await selectExisting();
    expect(screen.getByRole("button", { name: "Rattacher la consultation" })).toBeDisabled();
    expect(screen.getByRole("alert")).toHaveTextContent("Révision de l’Affaire inconnue");
    expect(s.api.linkCaseConsultation).not.toHaveBeenCalled();
  });
  it("does not accept a receipt referring to a different case revision", async () => {
    const s = setup(); s.api.linkCaseConsultation.mockResolvedValue({ status: "SUCCEEDED", result_code: "CASE_CONSULTATION_LINKED", aggregate_refs: [{ aggregate_type: "AFF", aggregate_id: "other-case", aggregate_revision: 5 }] }); render(s.element);
    await selectExisting();
    fireEvent.click(screen.getByRole("button", { name: "Rattacher la consultation" }));
    await screen.findByText(/Résultat inconnu/);
    expect(s.onLinked).not.toHaveBeenCalled();
  });

});

it("requires an explicit end and new source read after a certain stale link refusal",async()=>{
 const s=setup();s.api.linkCaseConsultation.mockRejectedValueOnce(Object.assign(new Error("CONSULTATION_LINK_REJECTED"),{status:422}));render(s.element);
 await selectExisting();fireEvent.click(screen.getByRole("button",{name:"Rattacher la consultation"}));
 fireEvent.click(await screen.findByRole("button",{name:"Terminer l’intention refusée et relire"}));
 expect(screen.getByRole("button",{name:"Rattacher la consultation"})).toBeDisabled();
 expect(screen.getByRole("button",{name:"Relire mes consultations disponibles"})).toBeEnabled();
 expect(s.api.linkCaseConsultation).toHaveBeenCalledOnce();
});
