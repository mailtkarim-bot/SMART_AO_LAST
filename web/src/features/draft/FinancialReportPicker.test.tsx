import {act, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {describe, expect, it, vi} from "vitest";
import {FinancialReportPicker} from "./FinancialReportPicker";

const row = {report_id:"report-1",status:"DRAFT" as const,aggregate_revision:2,currency_code:"EUR",created_at:"2026-11-14T10:00:00Z"};
const page = (caseId="case-1") => ({case_id:caseId,coverage:"PARTIAL" as const,items:[row]});
describe("existing financial reports",()=>{
 it("offers an explicit selection after reload without creating a report or exposing totals",async()=>{
  const onOpen=vi.fn();const api={listFinancialReports:vi.fn().mockResolvedValue(page())};
  render(<FinancialReportPicker api={api} caseId="case-1" locked={false} onOpen={onOpen}/>);
  await screen.findByRole("option",{name:/Brouillon.*révision 2/});
  expect(onOpen).not.toHaveBeenCalled();
  fireEvent.change(screen.getByLabelText("Chiffrage existant de cette Affaire"),{target:{value:row.report_id}});
  fireEvent.click(screen.getByRole("button",{name:"Ouvrir le chiffrage sélectionné"}));
  expect(onOpen).toHaveBeenCalledWith(row);
  expect(screen.getByText(/50 derniers rapports/)).toBeTruthy();
 });
 it("does not show a foreign case response or accept a late response after changing case",async()=>{
  let resolve!:(value:ReturnType<typeof page>)=>void;
  const api={listFinancialReports:vi.fn().mockReturnValueOnce(new Promise(r=>{resolve=r;})).mockResolvedValueOnce(page("foreign-case"))};
  const {rerender}=render(<FinancialReportPicker api={api} caseId="case-1" locked={false} onOpen={vi.fn()}/>);
  rerender(<FinancialReportPicker api={api} caseId="case-2" locked={false} onOpen={vi.fn()}/>);
  await screen.findByRole("alert");
  await act(async()=>resolve(page()));
  expect(screen.queryByRole("option",{name:/Brouillon.*révision 2/})).toBeNull();
 });
 it("keeps opening locked during an unresolved publication",async()=>{
  const onOpen=vi.fn();const api={listFinancialReports:vi.fn().mockResolvedValue(page())};
  render(<FinancialReportPicker api={api} caseId="case-1" locked onOpen={onOpen}/>);
  const button=screen.getByRole("button",{name:"Ouvrir le chiffrage sélectionné"}) as HTMLButtonElement;
  await waitFor(()=>expect(api.listFinancialReports).toHaveBeenCalled());
  expect(button.disabled).toBe(true);
  fireEvent.click(button);expect(onOpen).not.toHaveBeenCalled();
 });
});

it.each([
 { ...page(), items:[row,row] },
 { ...page(), items:[{...row,status:"UNKNOWN"}] },
 { ...page(), items:[{...row,aggregate_revision:-1}] },
 { ...page(), items:[{...row,created_at:"not-a-date"}] },
])("refuses a discordant server selection",async value=>{
 const onOpen=vi.fn();const api={listFinancialReports:vi.fn().mockResolvedValue(value)};
 render(<FinancialReportPicker api={api} caseId="case-1" locked={false} onOpen={onOpen}/>);
 await screen.findByRole("alert");
 expect(screen.queryByRole("option",{name:/Brouillon.*révision/})).toBeNull();
 expect(onOpen).not.toHaveBeenCalled();
});
