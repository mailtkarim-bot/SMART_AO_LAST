import {sourceReadingNextStep} from './workingBuyerGaps';
import {useEffect,useRef,useState} from 'react';
import type {ApiClient} from '../../infrastructure/api';
import type {WorkingBuyerPending,WorkingBuyerReading,WorkingBuyerWriteInput,WorkingXlsxField} from '../../shared/types';
import {BuyerDocxIntentStore} from './BuyerDocxIntentStore';

type Props={api:ApiClient;store:BuyerDocxIntentStore;ownerKey:string;caseId:string;packageId:string;patron?:boolean};
export function WorkingBuyerPanel(props:Props){
 return <WorkingBuyerBody key={JSON.stringify([props.ownerKey,props.caseId,props.packageId])} {...props}/>;
}
function WorkingBuyerBody({api,store,ownerKey,caseId,packageId,patron=false}:Props){
 const key=JSON.stringify(['WORKING_XLSX',ownerKey,caseId,packageId]);
 const [pending,setPending]=useState<WorkingBuyerPending|null>(()=>store.working.get(key)??null);
 const [reading,setReading]=useState<WorkingBuyerReading|null>(null);
 const [templateId,setTemplateId]=useState('');
 const [fields,setFields]=useState<WorkingXlsxField[]>([]);
 const [message,setMessage]=useState('');const [busy,setBusy]=useState(false);const [note,setNote]=useState('');
 const [refusedRead,setRefusedRead]=useState(false);
 const alive=useRef(true);const sequence=useRef(0);
 useEffect(()=>{alive.current=true;return()=>{alive.current=false}},[]);
 const template=reading?.templates.find(t=>t.reference.document_id===templateId);
 const latest=reading?.history.at(-1);
 function put(value:WorkingBuyerPending|null){
  if(value)store.working.set(key,structuredClone(value));else store.working.delete(key);
  if(alive.current)setPending(value);
 }
 async function load(){
  const request=++sequence.current;setBusy(true);setMessage('');
  try{
   const value=await api.readWorkingBuyerResponses(packageId);
   if(!alive.current||request!==sequence.current)return;
   if(value.package_id!==packageId||value.non_releaseable!==true)throw Error('WORKING_CONTEXT_UNKNOWN');
   setReading(value);
   const intent=store.working.get(key);
   if(intent){
    const found=value.history.find(r=>r.command_id===intent.input.command_id);
    const input=intent.input;
    const sameTarget=found?.draft_id===input.draft_id;
    const exact=found&&sameTarget&&('fields' in input
     ? found.source_context_sha256===input.expected_source_context_sha256
       && Object.entries(input.template).every(([k,v])=>found.authoring.template[k as keyof typeof input.template]===v)
       && found.authoring.fields.length===input.fields.length
       && input.fields.every((f,i)=>Object.entries(f).every(([k,v])=>found.authoring.fields[i][k as keyof WorkingXlsxField]===v))
     : found.version===input.version&&found.revision===input.expected_revision+1
       && found.content_sha256===input.expected_content_sha256
       && found.state===(intent.operation==='REQUEST'?'REVIEW_REQUESTED':'REVIEWED_WITH_NOTES')
       && (intent.operation!=='NOTE'||found.review_note===input.review_note));
    if(found&&!exact){setMessage('Résultat incompatible : intention conservée, aucun accord déduit.');return;}
    if(exact){
     put(null);setMessage('Version exacte relue sur le serveur. Aucun accord de dépôt.');
    }else if(intent.phase==='REJECTED')setRefusedRead(true);
    else setMessage('Résultat non retrouvé : conserver et reprendre la même intention.');
   }
  }catch{if(alive.current&&request===sequence.current)setMessage('Lecture indisponible. Aucun résultat déduit.');}
  finally{if(alive.current&&request===sequence.current)setBusy(false)}
 }
 async function send(intent:WorkingBuyerPending){
  if(busy)return;
  put(intent);setBusy(true);setRefusedRead(false);setMessage('');
  try{
   const receipt=await api.writeWorkingBuyerResponse(packageId,intent.operation,intent.input);
   if(!alive.current)return;
   if(receipt.command_id!==intent.input.command_id||receipt.idempotency_key!==intent.input.idempotency_key)throw Error('RECEIPT_UNKNOWN');
   put({...intent,phase:'READ_REQUIRED'});setMessage('Commande reçue : relire le résultat exact.');
  }catch(error){
   if(!alive.current)return;
   const failure=error as {status?:number;detail?:string;validationRejected?:boolean};
   const knownRefusal=typeof failure.detail==='string'&&/^(WORKING_BUYER_|XLSX_|FINANCIAL_DATA_FORBIDDEN)/.test(failure.detail);
   const definitive=[403,404].includes(failure.status??0)||(failure.status===422&&(knownRefusal||failure.validationRejected===true))||(failure.status===409&&failure.detail==='VERSION_CONFLICT');
   put({...intent,phase:definitive?'REJECTED':'UNKNOWN'});
   setMessage(definitive?'Essai refusé. Relire avant de terminer cet essai.':'Résultat inconnu : reprendre exactement la même commande.');
  }finally{if(alive.current)setBusy(false)}
 }
 function resumePrevious(){
  if(!reading||!template||!latest||busy||pending||fields.length)return;
  const previous=latest.authoring;
  if(template.state!=='INSPECTED'||template.reference.sha256!==previous.template.sha256||
   !previous.fields.length||previous.fields.some(f=>!template.regions.some(r=>r.locator===f.locator&&r.xml_sha256===f.expected_xml_sha256))){
   setMessage('Cadre acheteur modifié ou régions incompatibles : choisir les cellules et relire la rédaction manuellement.');return;
  }
  let replaced=0;
  const copied=previous.fields.map(f=>{
   const copy=structuredClone(f);
   const source=reading.source_context.documents.find(d=>d.document_id===f.source_document_id&&d.sha256===f.source_sha256);
   if(!source){copy.source_document_id='';copy.source_sha256='';copy.source_note='';replaced++;}
   return copy;
  });
  setFields(copied);
  setMessage(`Textes et manques repris dans le formulaire, sans enregistrement ni observation héritée. ${replaced} source(s) à choisir et repère(s) à relire avant sauvegarde.`);
 }
 function create(){
  if(!reading||!template||!fields.length||pending)return;
  const input:WorkingBuyerWriteInput={command_id:crypto.randomUUID(),idempotency_key:crypto.randomUUID(),package_id:packageId,
   expected_package_revision:reading.package_revision,draft_id:latest?.draft_id??crypto.randomUUID(),
   expected_source_context_sha256:reading.source_context_sha256,template:template.reference,fields:structuredClone(fields)};
  void send({operation:'CREATE',input,phase:'UNKNOWN'});
 }
 function review(operation:'REQUEST'|'NOTE'){
  if(!reading||!latest||pending)return;
  const input:WorkingBuyerWriteInput={command_id:crypto.randomUUID(),idempotency_key:crypto.randomUUID(),package_id:packageId,
   expected_package_revision:reading.package_revision,draft_id:latest.draft_id,version:latest.version,
   expected_revision:latest.revision,expected_content_sha256:latest.content_sha256,...(operation==='NOTE'?{review_note:note.trim()}:{})};
  void send({operation,input,phase:'UNKNOWN'});
 }
 function patch(locator:string,value:Partial<WorkingXlsxField>){setFields(old=>old.map(f=>f.locator===locator?{...f,...value}:f));}
 async function download(row:NonNullable<typeof latest>){
  setBusy(true);try{
   const blob=await api.downloadWorkingBuyerResponse(packageId,row.draft_id,row.version);
   const bytes=await blob.arrayBuffer();const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(b=>b.toString(16).padStart(2,'0')).join('');
   if(!alive.current)return;
   if(hash!==row.content_sha256)throw Error('WORKING_BYTES_UNKNOWN');
   const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`brouillon-non-liberable-v${row.version}.xlsx`;a.click();URL.revokeObjectURL(url);
   setMessage('Classeur téléchargé ; empreinte exacte vérifiée. Aucune libération.');
  }catch{if(alive.current)setMessage('Téléchargement non vérifié. Aucun fichier accepté.');}finally{if(alive.current)setBusy(false)}
 }
 return <section className="workspace-card">
  <div className="section-kicker">RÉDACTION · SANS EFFET DE PORTE</div><h3>CRT Excel de travail · non libérable</h3>
  <p className="muted-copy">Relecture de rédaction uniquement. Aucun accord de dépôt, aucune conformité présumée. Les références déclarées restent à vérifier. La mise en page Excel n’est pas qualifiée : relire le texte intégral ci-dessous.</p>
  <button type="button" className="secondary-button" disabled={busy||!packageId} onClick={()=>void load()}>Lire les brouillons Excel de travail</button>
  {message&&<p role="status">{message}</p>}
  {pending&&<div className="readiness-blocker"><strong>Intention conservée · {pending.phase}</strong><p>Les saisies et la cible restent figées jusqu’à vérification.</p>
   {pending.phase!=='READ_REQUIRED'&&<button type="button" className="secondary-button" disabled={busy} onClick={()=>void send(pending)}>Reprendre la même intention Excel</button>}
   <button type="button" className="secondary-button" disabled={busy} onClick={()=>void load()}>Vérifier le résultat Excel</button>
   {pending.phase==='REJECTED'&&refusedRead&&<button type="button" className="secondary-button" disabled={busy} onClick={()=>{put(null);setRefusedRead(false);setMessage('Essai refusé terminé après lecture. Nouvelle saisie explicite requise.')}}>Terminer cet essai refusé</button>}
  </div>}
  {reading&&<>
   <p>Sources DCE : {reading.source_context.documents.length} pièces connues · {reading.source_context.documents.filter(d=>d.state!=='COMPLETED').length} pièces sans lecture prouvée.</p>
   <section aria-label="Pièces dont la lecture reste à qualifier">
    <h4>Pièces dont la lecture reste à qualifier</h4>
    <p className="muted-copy">Suites proposées à partir du diagnostic existant. Aucun statut de lecture, droit ou porte n’est modifié.</p>
    <ul>{reading.source_context.documents.filter(d=>d.state!=='COMPLETED').map(d=>{const next=sourceReadingNextStep(d);return <li key={d.document_id}>
     <strong>{d.filename}</strong><p>{next.title}</p><p className="muted-copy">{next.action}</p><small>{d.state} · {d.reason??'UNKNOWN'}</small>
    </li>})}</ul>
   </section>
   {!patron&&<fieldset disabled={busy||!!pending}><legend>Proposer une nouvelle version de rédaction</legend>
    <p className="muted-copy">Les saisies non enregistrées ne sont pas une version sauvegardée.</p>
    <label>Cadre Excel acheteur<select value={templateId} onChange={e=>{setTemplateId(e.target.value);setFields([])}}><option value="">Choisir explicitement un cadre</option>{reading.templates.map(t=><option key={t.reference.document_id} value={t.reference.document_id} disabled={t.state!=='INSPECTED'}>{t.filename} · {t.state}</option>)}</select></label>
    {template&&latest&&latest.authoring.fields.length>0&&<button type="button" className="secondary-button" disabled={busy||!!pending||fields.length>0} onClick={resumePrevious}>Reprendre les textes de la version précédente</button>}
    {template?.regions.map(region=>{const field=fields.find(f=>f.locator===region.locator);return <div key={region.locator}>
     <label><input type="checkbox" checked={!!field} onChange={e=>setFields(old=>e.target.checked?[...old,{locator:region.locator,expected_xml_sha256:region.xml_sha256,content:'',missing:'',source_note:'',source_document_id:'',source_sha256:''}]:old.filter(f=>f.locator!==region.locator))}/>{region.locator}</label>
     {field&&<div className="form-grid"><label>Texte proposé · {region.locator}<textarea maxLength={6000} value={field.content} onChange={e=>patch(region.locator,{content:e.target.value})}/></label>
      <label>Manques · {region.locator}<textarea maxLength={2000} value={field.missing} onChange={e=>patch(region.locator,{missing:e.target.value})}/></label>
      <label>Pièce source déclarée · {region.locator}<select value={field.source_document_id} onChange={e=>{const d=reading.source_context.documents.find(d=>d.document_id===e.target.value);patch(region.locator,{source_document_id:d?.document_id??'',source_sha256:d?.sha256??''})}}><option value="">Choisir une pièce</option>{reading.source_context.documents.map(d=><option key={d.document_id} value={d.document_id}>{d.filename} · {d.state}</option>)}</select></label>
      <label>Page ou repère déclaré · {region.locator}<input maxLength={1000} value={field.source_note} onChange={e=>patch(region.locator,{source_note:e.target.value})}/></label>
     </div>}
    </div>})}
    <button type="button" className="primary-button" disabled={!template||!fields.length||fields.some(f=>!f.missing.trim()||!f.source_note.trim()||!f.source_document_id)} onClick={create}>Enregistrer le brouillon Excel non libérable</button>
   </fieldset>}
   {latest&&<div><h4>Version {latest.version} · révision {latest.revision} · {latest.state}</h4><p>Contexte source : {latest.context_state==='CURRENT'?'métadonnées inchangées, citations déclarées':'remplacé ou à revoir'} · SHA-256 <code>{latest.content_sha256}</code></p>
    <section aria-label="Informations entreprise déclarées manquantes">
     <h4>Informations entreprise déclarées manquantes</h4>
     <p className="muted-copy">Manques déclarés dans cette version, sans audit exhaustif ni résolution déduite d’une relecture. Les exigences et actes formels restent contrôlés séparément.</p>
     <ul>{latest.authoring.fields.map(field=><li key={field.locator}><strong>{field.locator}</strong><p>{field.missing}</p></li>)}</ul>
    </section>
    <details><summary>Relire le texte exact et ses manques</summary><pre>{latest.content}</pre></details>
    <button type="button" className="secondary-button" disabled={busy} onClick={()=>void download(latest)}>Télécharger le classeur exact de travail</button>
    {!patron&&latest.state==='DRAFT'&&<button type="button" className="secondary-button" disabled={busy||!!pending||latest.context_state!=='CURRENT'} onClick={()=>review('REQUEST')}>Demander la relecture de rédaction</button>}
    {patron&&latest.state==='REVIEW_REQUESTED'&&<div><label>Observations de rédaction<textarea maxLength={2000} value={note} onChange={e=>setNote(e.target.value)}/></label><button type="button" className="secondary-button" disabled={busy||!!pending||!note.trim()||latest.context_state!=='CURRENT'} onClick={()=>review('NOTE')}>Enregistrer la relecture avec observations · sans libération</button></div>}
    {latest.context_state==='STALE'&&<p role="alert">Sources remplacées : nouvelle version et nouvelle relecture requises. Aucun accord transféré.</p>}
   </div>}
   <details><summary>Historique des versions et relectures ({reading.history.length})</summary>{reading.history.map(r=><div key={r.command_id}><p>v{r.version} · r{r.revision} · {r.state} · {r.context_state}</p><p>{r.review_note??'Aucune observation humaine enregistrée.'}</p></div>)}</details>
  </>}
 </section>;
}
