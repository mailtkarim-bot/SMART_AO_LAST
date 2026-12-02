import {fireEvent,render,screen} from '@testing-library/react';
import {it,expect,vi} from 'vitest';
import {NativeBuyerPricePanel} from './NativeBuyerPricePanel';
import type {NativePriceInput,NativePriceView,NativePriceApi} from './nativePriceTypes';
import type {BuyerPriceReleaseInput} from './buyerPriceTypes';
const template={document_id:'tpl',dce_version_id:'dce',sha256:'a'.repeat(64)};
const item={source_line_id:'line',lot_reference:'6',buyer_label:'Prestation',amount_is_ht:true,unit_price_ht_minor:1000};
const priceLine={...item,quantity_decimal:'2',unit:'u',amount_minor:2000,amount_basis:'HT' as const,missing:[]};
const report={case_id:'case',report_id:'report',aggregate_revision:2,currency_code:'EUR'};
async function harness(){
 const blob=new Blob(['native workbook fixture'],{type:'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'});const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await blob.arrayBuffer())),b=>b.toString(16).padStart(2,'0')).join('');let view:NativePriceView;
 const api={listNativePriceTemplates:vi.fn().mockResolvedValue({case_id:'case',case_revision:4,templates:[{...template,filename:'DPGF.xlsx'}]}),inspectNativePriceTemplate:vi.fn().mockResolvedValue({case_id:'case',case_revision:4,template,filename:'DPGF.xlsx',sheets:['Prix'],regions:[{locator:'Prix!G2',expected_xml_sha256:'c'.repeat(64),writable:true}],context:[],formulas:[]}),listNativePrices:vi.fn().mockResolvedValue({case_id:'case',items:[]}),getNativePrice:vi.fn(async()=>JSON.parse(JSON.stringify(view,(_key,value)=>value&&typeof value==='object'&&!Array.isArray(value)?Object.fromEntries(Object.entries(value).sort(([a],[b])=>a.localeCompare(b))):value))),downloadNativePrice:vi.fn(async()=>blob),generateNativePrice:vi.fn(async(_case:string,input:NativePriceInput)=>{view={case_id:'case',artifact_id:input.command_id,document_id:input.document_id,version:input.expected_version+1,case_revision:4,report_id:'report',report_revision:2,source_state:'CURRENT',source_sha256:'b'.repeat(64),sha256:sha,byte_size:blob.size,request:{template,items:[item],bindings:input.bindings},review:{lines:[priceLine],cells:input.bindings.map(b=>({...b,value:'10.00',state:'FILLED'})),formulas:[],currency_code:'EUR',coverage:'UNKNOWN'},missing:[],release_acts:[]};return {command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:'NATIVE_BUYER_PRICE_GENERATED',aggregate_refs:[{aggregate_type:'NativeBuyerPrice',aggregate_id:input.command_id,aggregate_revision:1}],replayed:false}}),releaseNativePrice:vi.fn(async(_case:string,_id:string,input:BuyerPriceReleaseInput)=>{view.release_acts=[{id:input.command_id,source_sha256:'b'.repeat(64),content_sha256:sha,justification:input.justification,created_at:'2026-11-29'}];return {command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:'NATIVE_BUYER_PRICE_RELEASED',aggregate_refs:[{aggregate_type:'NativeBuyerPriceRelease',aggregate_id:input.command_id,aggregate_revision:1}],replayed:false}})};
 const props={api:api as NativePriceApi,ownerKey:'owner',caseId:'case',report,selection:{report_id:'report',input:{expected_revision:2,items:[item]},preview:{case_id:'case',report_id:'report',report_revision:2,content_sha256:'d'.repeat(64),lines:[priceLine]}},generationIntents:new Map(),releaseIntents:new Map()};
 return {api,props,blob,getView:()=>view};
}
async function prepare(){
 fireEvent.click(screen.getByRole('button',{name:'Relire les cadres de prix reçus'}));await screen.findByRole('option',{name:'DPGF.xlsx'});
 fireEvent.change(screen.getByLabelText('Cadre de prix acheteur'),{target:{value:'tpl'}});
 fireEvent.click(screen.getByRole('button',{name:'Inspecter le cadre choisi'}));await screen.findByText(/Feuilles : Prix/);
 fireEvent.change(screen.getByLabelText('Cellule à renseigner'),{target:{value:'Prix!G2'}});
 fireEvent.change(screen.getByLabelText('Ligne de prix source'),{target:{value:'line'}});
 fireEvent.click(screen.getByRole('button',{name:'Ajouter la liaison'}));
 fireEvent.click(screen.getByRole('button',{name:'Générer la pièce de prix native'}));
}
it('generates, verifies exact bytes and requires a new human release',async()=>{
 const h=await harness();render(<NativeBuyerPricePanel {...h.props}/>);await prepare();await screen.findByText(/Pièce native · version 1/);
 expect(h.api.releaseNativePrice).not.toHaveBeenCalled();expect(screen.getByRole('button',{name:'Libérer cette pièce native exacte'})).toBeDisabled();
 Object.defineProperty(URL,'createObjectURL',{configurable:true,value:vi.fn(()=> 'blob:price')});Object.defineProperty(URL,'revokeObjectURL',{configurable:true,value:vi.fn()});vi.spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
 fireEvent.click(screen.getByRole('button',{name:'Télécharger et vérifier le XLSX exact'}));await screen.findByText(/Octets XLSX exacts vérifiés/);
 fireEvent.change(screen.getByLabelText('Motif de libération native'),{target:{value:'Nouvelle revue de la pièce native'}});fireEvent.click(screen.getByRole('checkbox',{name:/Je confirme la libération de ce XLSX exact/}));
 fireEvent.click(screen.getByRole('button',{name:'Libérer cette pièce native exacte'}));await screen.findByText(/Acte natif enregistré/);
 expect(h.api.releaseNativePrice).toHaveBeenCalledTimes(1);
});
it('recovers the exact generation through navigation instead of creating another version',async()=>{
 const h=await harness();const original=h.api.generateNativePrice.getMockImplementation()!;h.api.generateNativePrice.mockImplementationOnce(async(...args)=>{await original(...args);throw Error('lost');});const v=render(<NativeBuyerPricePanel {...h.props}/>);await prepare();await screen.findByText(/Résultat non vérifié/);const first=structuredClone(h.api.generateNativePrice.mock.calls[0][1]);v.unmount();render(<NativeBuyerPricePanel {...h.props}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Reprendre la génération exacte'}));await screen.findByText(/Pièce native · version 1/);expect(h.api.generateNativePrice.mock.calls[1][1]).toEqual(first);expect(h.props.generationIntents.size).toBe(0);
});
it('refuses a workbook whose downloaded bytes do not match the reviewed hash',async()=>{
 const h=await harness();h.api.downloadNativePrice.mockResolvedValue(new Blob(['changed']));render(<NativeBuyerPricePanel {...h.props}/>);await prepare();await screen.findByText(/Pièce native · version 1/);
 fireEvent.click(screen.getByRole('button',{name:'Télécharger et vérifier le XLSX exact'}));await screen.findByText(/Téléchargement non vérifié/);expect(screen.getByRole('button',{name:'Libérer cette pièce native exacte'})).toBeDisabled();
 expect(h.api.releaseNativePrice).not.toHaveBeenCalled();
});
it('does not render a malformed template inspection as a usable price frame',async()=>{
 const h=await harness();h.api.inspectNativePriceTemplate.mockResolvedValue({...await h.api.inspectNativePriceTemplate(),context:undefined});render(<NativeBuyerPricePanel {...h.props}/>);
 fireEvent.click(screen.getByRole('button',{name:'Relire les cadres de prix reçus'}));await screen.findByRole('option',{name:'DPGF.xlsx'});fireEvent.change(screen.getByLabelText('Cadre de prix acheteur'),{target:{value:'tpl'}});fireEvent.click(screen.getByRole('button',{name:'Inspecter le cadre choisi'}));
 await screen.findByText(/Cadre non pris en charge/);expect(screen.queryByLabelText('Cellule à renseigner')).not.toBeInTheDocument();expect(h.api.generateNativePrice).not.toHaveBeenCalled();
});
it('does not render an artifact from another case or inherit an approval',async()=>{
 const h=await harness();const native=h.api.getNativePrice.getMockImplementation()!;h.api.getNativePrice.mockImplementation(async()=>({...await native(),case_id:'foreign'}));render(<NativeBuyerPricePanel {...h.props}/>);await prepare();await screen.findByText(/Résultat non vérifié/);expect(screen.queryByLabelText('Motif de libération native')).not.toBeInTheDocument();expect(h.api.releaseNativePrice).not.toHaveBeenCalled();
});
it('keeps another case selection out of the native frame fields',async()=>{
 const h=await harness();h.props.selection.preview.case_id='foreign';render(<NativeBuyerPricePanel {...h.props}/>);
 fireEvent.click(screen.getByRole('button',{name:'Relire les cadres de prix reçus'}));await screen.findByRole('option',{name:'DPGF.xlsx'});fireEvent.change(screen.getByLabelText('Cadre de prix acheteur'),{target:{value:'tpl'}});fireEvent.click(screen.getByRole('button',{name:'Inspecter le cadre choisi'}));await screen.findByText(/Feuilles : Prix/);
 expect(screen.queryByRole('option',{name:/Prestation/})).not.toBeInTheDocument();expect(screen.getByRole('button',{name:'Générer la pièce de prix native'})).toBeDisabled();expect(h.api.generateNativePrice).not.toHaveBeenCalled();
});
