import {fireEvent,render,screen,waitFor} from "@testing-library/react";
import {describe,it,expect,vi} from "vitest";
import {PreparationOpeningPanel} from "./PreparationOpeningPanel";

const entry={case_id:"case-1",case_revision:2,case_title:"Affaire synthétique",assignment_id:"assignment-1",assignment_revision:1,dce_version_id:"dce-1",corpus_sha256:"a".repeat(64),dce_freshness:"CURRENT",package_id:"package-1",package_revision:0,package_exists:false,package_state:null,can_start:true,issues:[],read_at:"2026-11-14T08:00:00Z"};
function setup(){
 const api={getPreparationEntry:vi.fn().mockResolvedValue(entry),evaluatePreparationReadiness:vi.fn().mockImplementation(async(_case,input)=>{
  api.getPreparationEntry.mockResolvedValue({...entry,package_exists:true,package_revision:1,package_state:"BLOCKED"});
  return {status:"SUCCEEDED",command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:"PREPARATION_READINESS_EVALUATED",aggregate_refs:[{aggregate_type:"PreparationPackage",aggregate_id:input.package_id,aggregate_revision:1}]};
 })};const onOpened=vi.fn();return{api,onOpened,element:<PreparationOpeningPanel api={api} caseId="case-1" onOpened={onOpened}/>};
}
describe("PreparationOpeningPanel",()=>{
 it("reads source references then explicitly starts the native blocked preparation without typed UUIDs",async()=>{
  const s=setup();render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire ma préparation"}));await screen.findByRole("button",{name:"Démarrer ma préparation sourcée"});expect(s.api.evaluatePreparationReadiness).not.toHaveBeenCalled();
  fireEvent.click(screen.getByRole("button",{name:"Démarrer ma préparation sourcée"}));await waitFor(()=>expect(s.onOpened).toHaveBeenCalledWith({caseId:"case-1",packageId:"package-1"}));
  expect(s.api.evaluatePreparationReadiness).toHaveBeenCalledWith("case-1",expect.objectContaining({package_id:"package-1",assignment_id:"assignment-1",dce_version_id:"dce-1",expected_revision:0,command_id:expect.any(String),idempotency_key:expect.any(String)}));
  expect(screen.getByRole("status")).toHaveTextContent("BLOCKED");
 });
 it("reopens an existing exact package without creating another readiness act",async()=>{
  const s=setup();s.api.getPreparationEntry.mockResolvedValue({...entry,package_exists:true,package_revision:3,package_state:"BLOCKED"});render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire ma préparation"}));fireEvent.click(await screen.findByRole("button",{name:"Ouvrir ma préparation courante"}));expect(s.onOpened).toHaveBeenCalledOnce();expect(s.api.evaluatePreparationReadiness).not.toHaveBeenCalled();
 });
 it("retains the exact first evaluation on an uncertain response",async()=>{
  const s=setup();s.api.evaluatePreparationReadiness.mockRejectedValueOnce(new TypeError("offline"));render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire ma préparation"}));fireEvent.click(await screen.findByRole("button",{name:"Démarrer ma préparation sourcée"}));fireEvent.click(await screen.findByRole("button",{name:"Reprendre le même démarrage"}));await waitFor(()=>expect(s.onOpened).toHaveBeenCalledOnce());expect(s.api.evaluatePreparationReadiness.mock.calls[1]).toEqual(s.api.evaluatePreparationReadiness.mock.calls[0]);
 });
 it("does not start from stale DCE sources or a different case projection",async()=>{
  const s=setup();s.api.getPreparationEntry.mockResolvedValue({...entry,can_start:false,package_id:null,issues:["DCE_REVIEW_REQUIRED"]});render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire ma préparation"}));await screen.findByText(/DCE à requalifier/);expect(screen.queryByRole("button",{name:"Démarrer ma préparation sourcée"})).toBeNull();expect(s.api.evaluatePreparationReadiness).not.toHaveBeenCalled();
 });
});

it("retries only the read after the native evaluation receipt is already confirmed",async()=>{
 const s=setup();s.api.evaluatePreparationReadiness.mockImplementation(async(_case,input)=>{
  s.api.getPreparationEntry.mockRejectedValueOnce(new TypeError("read offline")).mockResolvedValue({...entry,package_exists:true,package_revision:1,package_state:"BLOCKED"});
  return {status:"SUCCEEDED",command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:"PREPARATION_READINESS_EVALUATED",aggregate_refs:[{aggregate_type:"PreparationPackage",aggregate_id:input.package_id,aggregate_revision:1}]};
 });render(s.element);fireEvent.click(screen.getByRole("button",{name:"Relire ma préparation"}));fireEvent.click(await screen.findByRole("button",{name:"Démarrer ma préparation sourcée"}));await screen.findByText(/Ouverture non confirmée/);fireEvent.click(screen.getByRole("button",{name:"Reprendre le même démarrage"}));await waitFor(()=>expect(s.onOpened).toHaveBeenCalledOnce());expect(s.api.evaluatePreparationReadiness).toHaveBeenCalledOnce();
});
