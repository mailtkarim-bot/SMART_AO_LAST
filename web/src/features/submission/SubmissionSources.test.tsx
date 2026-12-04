import {act, fireEvent, render, screen} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import {PreparationPicker, SubmissionPackagePicker, SubmissionSnapshotSelection} from "./SubmissionSources";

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

describe("existing exact package choices",()=>{
 const row={package_id:"packet-1",package_version:1,manifest_sha256:"a".repeat(64),created_at:"2026-12-04T00:00:00Z"};
 it.each(["foreign case","duplicate","too many","bad hash","bad version","hash array","numeric date","refused"])("refuses an unusable package list (%s)",async(kind)=>{
  const value={case_id:kind==="foreign case"?"other":"case-1",coverage:"PARTIAL",items:kind==="duplicate"?[row,row]:kind==="too many"?Array.from({length:21},(_,i)=>({...row,package_id:String(i)})):[{...row,...(kind==="bad hash"?{manifest_sha256:"wrong"}:{}),...(kind==="bad version"?{package_version:0}:{}),...(kind==="hash array"?{manifest_sha256:["a".repeat(64)]}:{}),...(kind==="numeric date"?{created_at:2026}:{})}]};
  const list=kind==="refused"?vi.fn().mockRejectedValue(new Error("FORBIDDEN")):vi.fn().mockResolvedValue(value);const onChoose=vi.fn();
  render(<SubmissionPackagePicker api={{listSubmissionPackages:list}} caseId="case-1" locked={false} onChoose={onChoose}/>);
  fireEvent.click(screen.getByRole("button",{name:"Retrouver les plis de l’Affaire"}));
  await screen.findByRole("alert");
  expect(screen.getByLabelText("Pli existant à reprendre")).toBeDisabled();
  expect(onChoose).not.toHaveBeenCalled();
 });
 it("discards late package metadata from a previous case",async()=>{
  let resolve!:(v:unknown)=>void;const list=vi.fn().mockImplementation(()=>new Promise(r=>{resolve=r;})),onChoose=vi.fn();
  const {rerender}=render(<SubmissionPackagePicker api={{listSubmissionPackages:list}} caseId="old" locked={false} onChoose={onChoose}/>);
  fireEvent.click(screen.getByRole("button",{name:"Retrouver les plis de l’Affaire"}));
  rerender(<SubmissionPackagePicker api={{listSubmissionPackages:list}} caseId="new" locked={false} onChoose={onChoose}/>);
  await act(async()=>resolve({case_id:"old",coverage:"PARTIAL",items:[row]}));
  expect(screen.queryByRole("option",{name:/Pli v1/})).not.toBeInTheDocument();expect(onChoose).not.toHaveBeenCalled();
 });
 it("does not load metadata while a human act remains unresolved",()=>{
  const list=vi.fn(),onChoose=vi.fn();render(<SubmissionPackagePicker api={{listSubmissionPackages:list}} caseId="case-1" locked onChoose={onChoose}/>);
  expect(screen.getByRole("button",{name:"Retrouver les plis de l’Affaire"})).toBeDisabled();expect(screen.getByLabelText("Pli existant à reprendre")).toBeDisabled();expect(list).not.toHaveBeenCalled();
 });
});
