import {describe,expect,it} from "vitest";
import {parseWorkingContributions,workingDataPrefix} from "./workingResponseContent";
const expected={packageId:"package-1",dceVersionId:"dce-1",planId:"plan-1",planVersion:1,items:[{requirement_id:"r1",section_code:"METHOD"}]};
const data={schema_version:1,package_id:"package-1",dce_version_id:"dce-1",plan_id:"plan-1",plan_version:1,contributions:[{requirement_id:"r1",section_code:"METHOD",content:"Texte relu",missing:"Pièce UNKNOWN"}]};
describe("working response reload",()=>{
 it("restores only the exact saved source context and human fields",()=>{
  expect(parseWorkingContributions(workingDataPrefix+JSON.stringify(data)+"\n# Travail",expected)).toEqual({"r1/METHOD":{content:"Texte relu",missing:"Pièce UNKNOWN"}});
 });
 it.each([{package_id:"foreign-package"},{dce_version_id:"old-dce"},{plan_version:2},{contributions:[...data.contributions,...data.contributions]},{contributions:[{...data.contributions[0],requirement_id:"other"}]}])("refuses another source context or ambiguous contributions",patch=>{
  expect(parseWorkingContributions(workingDataPrefix+JSON.stringify({...data,...patch}),expected)).toBeNull();
 });
});
