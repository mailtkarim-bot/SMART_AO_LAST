import {act, fireEvent, render, screen} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import {ResponseRequirementSource} from "./ResponseRequirementSource";
import type {CaseDceReading, DceSourceAnchor, DceRequirementSource} from "../../shared/types";

const anchor: DceSourceAnchor = {source_anchor_id:"fragment-1", dce_version_id:"version-a", dce_document_id:"doc-1", extraction_id:"extract-1", fragment_ordinal:1, source_sha256:"a".repeat(64), fragment_sha256:"b".repeat(64), extractor_id:"native", extractor_version:"1", locator_state:"RESOLVED", locator:{kind:"docx_paragraph", coordinates:{paragraph_index:4}}};
const requirement: CaseDceReading["requirements"][number] = {requirement_id:"req-1", confirmation_revision:1, requirement_type:"TECHNICAL_PRESCRIPTION", directive_signal:"REQUIRED", confirmation_outcome:"CONFIRMED", uncertainty_status:"KNOWN", document_family:"CCTP", source_locator_label:"Article 4", source_anchor:anchor};
function summary(): DceRequirementSource {
  return {case_id:"case-a",dce_version_id:"version-a",requirement_id:"req-1",document_family:"CCTP",source_locator_label:"Article 4",source_anchor:anchor,
    source_excerpt:"Maintenir les accès pendant les travaux.",source_excerpt_state:"EXACT_SOURCE",source_excerpt_unknown_reason:null,coverage:"UNKNOWN"};
}
const props = {scopeKey:"actor-a",caseId:"case-a",dceVersionId:"version-a",requirement};
describe("buyer requirement re-reading", () => {
  it("reads the exact buyer text on demand without granting coverage", async () => {
    const read=vi.fn().mockResolvedValue(summary());
    render(<ResponseRequirementSource {...props} api={{getCaseDceRequirementSource:read}} />);
    expect(read).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button",{name:"Relire le texte acheteur"}));
    expect(await screen.findByText("Maintenir les accès pendant les travaux.")).toBeInTheDocument();
    expect(screen.getByText(/Couverture.*UNKNOWN/)).toBeInTheDocument();
    expect(read).toHaveBeenCalledWith("case-a", "req-1");
  });
  it.each(["case","requirement","dce","anchor","unproven"])("keeps mismatched or unproven text hidden: %s", async change => {
    const result=summary();
    if(change==="case")result.case_id="other";
    if(change==="requirement")result.requirement_id="other";
    if(change==="dce")result.dce_version_id="other";
    if(change==="anchor")result.source_anchor={...anchor,fragment_sha256:"c".repeat(64)};
    if(change==="unproven")result.source_excerpt_state="UNKNOWN";
    render(<ResponseRequirementSource {...props} api={{getCaseDceRequirementSource:vi.fn().mockResolvedValue(result)}} />);
    fireEvent.click(screen.getByRole("button",{name:"Relire le texte acheteur"}));
    await screen.findByText(/Texte acheteur non vérifié/);
    expect(screen.queryByText("Maintenir les accès pendant les travaux.")).not.toBeInTheDocument();
  });
  it("ignores a late excerpt from a previous owner", async () => {
    let resolve!: (value: unknown) => void;
    const api={getCaseDceRequirementSource:vi.fn().mockImplementation(()=>new Promise(r=>{resolve=r;}))};
    const {rerender}=render(<ResponseRequirementSource {...props} api={api} />);
    fireEvent.click(screen.getByRole("button",{name:"Relire le texte acheteur"}));
    rerender(<ResponseRequirementSource {...props} scopeKey="actor-b" api={api} />);
    await act(async ()=>resolve(summary()));
    expect(screen.queryByText("Maintenir les accès pendant les travaux.")).not.toBeInTheDocument();
  });
});
