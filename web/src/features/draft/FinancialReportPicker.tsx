import {useEffect, useState} from "react";
import type {ApiClient} from "../../infrastructure/api";
import type {FinancialReportOption} from "./financialReportTypes";

type Props = {
  api: Pick<ApiClient, "listFinancialReports">;
  caseId: string;
  locked: boolean;
  refreshKey?: string;
  onOpen: (report: FinancialReportOption) => void;
};
export function FinancialReportPicker({api,caseId,locked,refreshKey="",onOpen}:Props) {
  const [refresh,setRefresh]=useState(0);
  const [view,setView]=useState<{caseId:string;rows:FinancialReportOption[];error:string;loading:boolean}>({caseId:"",rows:[],error:"",loading:false});
  const [selection,setSelection]=useState({caseId:"",id:""});
  useEffect(()=>{
    let active=true;
    if(!caseId)return;
    setView({caseId,rows:[],error:"",loading:true});
    void api.listFinancialReports(caseId).then(page=>{
      if(!active)return;
      if(page.case_id!==caseId||page.coverage!=="PARTIAL"||!Array.isArray(page.items)||page.items.length>50||new Set(page.items.map(row=>row.report_id)).size!==page.items.length||page.items.some(row=>!row.report_id||!["DRAFT","PUBLISHED"].includes(row.status)||!Number.isSafeInteger(row.aggregate_revision)||row.aggregate_revision<0||!Number.isFinite(Date.parse(row.created_at))))throw Error("REPORT_OPTIONS_MISMATCH");
      setView({caseId,rows:page.items,error:"",loading:false});
    }).catch(()=>{if(active)setView({caseId,rows:[],error:"Les chiffrages n’ont pas pu être relus. Actualisez la liste avant de choisir.",loading:false});});
    return ()=>{active=false;};
  },[api,caseId,refresh,refreshKey]);
  const current=view.caseId===caseId?view:null;
  const selected=current?.rows.find(row=>selection.caseId===caseId&&row.report_id===selection.id);
  return <section className="detail-panel" aria-label="Retrouver un chiffrage privé">
    <h3>Retrouver un chiffrage de l’Affaire</h3>
    <p>Liste limitée aux 50 derniers rapports privés, sans montant. Choisissez le brouillon à poursuivre ou la publication à relire ; aucun nouveau rapport n’est créé.</p>
    {current?.loading&&<p role="status">Lecture des chiffrages…</p>}
    {current?.error&&<p role="alert">{current.error}</p>}
    {current&&!current.loading&&!current.error&&!current.rows.length&&<p>Aucun chiffrage enregistré pour cette Affaire.</p>}
    <label><span>Chiffrage existant de cette Affaire</span><select value={selected?.report_id??""} disabled={locked||!current||current.loading||!!current.error} onChange={event=>setSelection({caseId,id:event.target.value})}>
      <option value="">Choisir un chiffrage relu</option>
      {current?.rows.map(row=><option key={row.report_id} value={row.report_id}>{row.status==="DRAFT"?"Brouillon":"Publié"} · {new Date(row.created_at).toLocaleString("fr-FR")} · révision {row.aggregate_revision} · {row.currency_code}</option>)}
    </select></label>
    <div className="draft-actions"><button className="primary-button" type="button" disabled={locked||!selected||current?.loading||!!current?.error} onClick={()=>{if(selected&&!locked&&!current?.loading&&!current?.error)onOpen(selected);}}>Ouvrir le chiffrage sélectionné</button><button className="secondary-button" type="button" disabled={locked||current?.loading} onClick={()=>setRefresh(value=>value+1)}>Actualiser les chiffrages</button></div>
  </section>;
}
