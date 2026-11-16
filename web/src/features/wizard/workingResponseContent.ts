export const workingDataPrefix = "- Working response data : ";
type Fields = Record<string, {content:string;missing:string}>;
type Scope = {packageId:string;dceVersionId:string;planId:string;planVersion:number;items:Array<{requirement_id:string;section_code:string}>};
export function parseWorkingContributions(content:string,scope:Scope):Fields|null {
 try {
  const line=content.split("\n",1)[0];
  if(!line.startsWith(workingDataPrefix))return null;
  const data=JSON.parse(line.slice(workingDataPrefix.length));
  if(data.schema_version!==1||data.package_id!==scope.packageId||data.dce_version_id!==scope.dceVersionId||data.plan_id!==scope.planId||data.plan_version!==scope.planVersion||!Array.isArray(data.contributions)||data.contributions.length!==scope.items.length||data.contributions.length>64)return null;
  const expected=new Set(scope.items.map(i=>`${i.requirement_id}/${i.section_code}`));
  const values:Fields={};
  for(const item of data.contributions){
   const key=`${item.requirement_id}/${item.section_code}`;
   if(!expected.has(key)||Object.hasOwn(values,key)||typeof item.content!=="string"||typeof item.missing!=="string"||item.content.length>12000||item.missing.length>2000||(!item.content.trim()&&!item.missing.trim()))return null;
   values[key]={content:item.content,missing:item.missing};
  }
  return values;
 }catch{return null;}
}
