import {act, fireEvent, render, screen} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import {PreparationPicker, SubmissionSnapshotSelection} from "./SubmissionSources";

describe("native submission sources", () => {
  it("chooses a preparation from the selected case without entering an identifier", async () => {
    const list = vi.fn().mockResolvedValue({case_id: "case-1", items: [{package_id: "prep-1", revision: 4, state: "A_REVIEW", dce_version_id: "dce-2", dce_current: true}]});
    const onChoose = vi.fn();
    render(<PreparationPicker api={{listSubmissionPreparations: list}} caseId="case-1" onChoose={onChoose} />);
    fireEvent.click(screen.getByRole("button", {name: "Retrouver les préparations de l’Affaire"}));
    await screen.findByRole("option", {name: /révision 4/});
    expect(onChoose).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText("Préparation à ouvrir"), {target: {value: "prep-1"}});
    expect(onChoose).toHaveBeenCalledWith("prep-1", 4);
  });
  it("selects the exact transmitted snapshot without carrying over a former choice", async () => {
    const delivery = {snapshot_id: "snap-1", snapshot_version: 2, snapshot_manifest_sha256: "a".repeat(64), snapshot_manifest: {documents: [{kind: "TECHNICAL_RESPONSE"}]}};
    const list = vi.fn().mockResolvedValue({package_id: "prep-1", deliveries: [delivery]});
    const onSelect = vi.fn();
    render(<SubmissionSnapshotSelection api={{listPreparationTransmissions: list as never}} preparationId="prep-1" selected="" onSelect={onSelect} />);
    fireEvent.click(screen.getByRole("button", {name: "Relire les snapshots transmis"}));
    await screen.findByRole("option", {name: /Snapshot v2/});
    fireEvent.change(screen.getByLabelText("Snapshot exact à inclure"), {target: {value: "snap-1"}});
    expect(onSelect).toHaveBeenLastCalledWith({snapshot_id: "snap-1", snapshot_version: 2, manifest_sha256: "a".repeat(64)});
    expect(screen.getByText(/documents/)).toBeInTheDocument();
  });
  it("discards late preparation lists for another case", async () => {
    let resolve!: (value: unknown) => void;
    const list = vi.fn().mockImplementation(() => new Promise(r => {resolve = r;}));
    const onChoose = vi.fn();
    const {rerender} = render(<PreparationPicker api={{listSubmissionPreparations: list}} caseId="old" onChoose={onChoose} />);
    fireEvent.click(screen.getByRole("button", {name: "Retrouver les préparations de l’Affaire"}));
    rerender(<PreparationPicker api={{listSubmissionPreparations: list}} caseId="new" onChoose={onChoose} />);
    await act(async () => resolve({case_id: "old", items: [{package_id: "foreign", revision: 1, state: "READY", dce_current: true, dce_version_id: "dce-1"}]}));
    expect(screen.queryByRole("option", {name: /foreign/})).not.toBeInTheDocument();
    expect(onChoose).not.toHaveBeenCalled();
  });
});
