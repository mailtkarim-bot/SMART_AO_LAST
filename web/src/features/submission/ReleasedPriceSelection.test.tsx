import {fireEvent, render, screen} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import {ReleasedPriceSelection} from "./ReleasedPriceSelection";

const item = {release_id: "act-1", document_id: "doc-1", version: 2, sha256: "a".repeat(64), byte_size: 123, archive_path: "buyer-price.json", media_type: "application/json", kind: "RELEASED_BUYER_PRICE"};
describe("commercial price selection", () => {
  it("loads only on request and requires an explicit choice of exact act", async () => {
    const list = vi.fn().mockResolvedValue({preparation_package_id: "prep-1", items: [item]});
    const onSelect = vi.fn();
    render(<ReleasedPriceSelection api={{listSubmissionPriceReleases: list}} preparationId="prep-1" selected="" onSelect={onSelect} />);
    expect(list).not.toHaveBeenCalled();
    fireEvent.click(screen.getByRole("button", {name: "Relire les prix libérés"}));
    await screen.findByRole("option", {name: /version 2/});
    expect(onSelect).not.toHaveBeenCalledWith("act-1");
    fireEvent.change(screen.getByLabelText("Prix commercial à inclure"), {target: {value: "act-1"}});
    expect(onSelect).toHaveBeenLastCalledWith("act-1");
    expect(screen.getByText(/Sans sélection/)).toBeInTheDocument();
  });
  it("hides a late list belonging to another preparation", async () => {
    let resolve!: (value: unknown) => void;
    const list = vi.fn().mockImplementation(() => new Promise(r => {resolve = r;}));
    const onSelect = vi.fn();
    const {rerender} = render(<ReleasedPriceSelection api={{listSubmissionPriceReleases: list}} preparationId="old" selected="" onSelect={onSelect} />);
    fireEvent.click(screen.getByRole("button", {name: "Relire les prix libérés"}));
    rerender(<ReleasedPriceSelection api={{listSubmissionPriceReleases: list}} preparationId="new" selected="" onSelect={onSelect} />);
    resolve({preparation_package_id: "old", items: [item]});
    expect(screen.queryByRole("option", {name: /version 2/})).not.toBeInTheDocument();
  });
});
it('distinguishes the native workbook from a legacy JSON price without selecting either automatically',async()=>{
 const list=vi.fn().mockResolvedValue({preparation_package_id:'prep-1',items:[item,{...item,release_id:'native-act',version:3,archive_path:'buyer-price.xlsx',media_type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'}]});const choose=vi.fn();render(<ReleasedPriceSelection api={{listSubmissionPriceReleases:list}} preparationId="prep-1" selected="" onSelect={choose}/>);
 fireEvent.click(screen.getByRole('button',{name:'Relire les prix libérés'}));expect(await screen.findByRole('option',{name:/buyer-price.xlsx/})).toHaveTextContent('XLSX');expect(screen.getByRole('option',{name:/buyer-price.json/})).toHaveTextContent('JSON');expect(choose).not.toHaveBeenCalledWith('native-act');
});
