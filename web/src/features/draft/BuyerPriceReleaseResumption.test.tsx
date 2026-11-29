import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {expect,test,vi} from 'vitest';
import {BuyerPriceCommercialReview} from './BuyerPriceCommercialReview';
import type {BuyerPriceReleaseInput} from './buyerPriceTypes';
const reference={document_id:'price',version:1,report_id:'report',report_revision:2,content_sha256:'a'.repeat(64),created_at:'2026-11-29T00:00:00Z'};
async function setup(){
 const content='{"currency_code":"EUR","lines":[],"schema_version":1}';
 const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(content))),x=>x.toString(16).padStart(2,'0')).join('');
 const api={readBuyerPriceCommercialReview:vi.fn().mockResolvedValue({case_id:'case',document_id:'price',version:1,case_revision:4,private_sha256:reference.content_sha256,commercial_sha256:sha,content}),recordBuyerPriceRelease:vi.fn().mockRejectedValue(new TypeError('response lost')),listBuyerPriceReleases:vi.fn().mockResolvedValue({case_id:'case',document_id:'price',version:1,items:[]})};
 const intents=new Map<string,BuyerPriceReleaseInput>();
 return {api,intents,props:{api,intents,ownerKey:'owner',caseId:'case',reference}};
}
async function submit(){
 fireEvent.click(screen.getByRole('button',{name:'Relire le prix destiné à l’acheteur'}));
 await screen.findByRole('region',{name:'Prix commercial proposé'});
 fireEvent.change(screen.getByLabelText('Motif de la décision'),{target:{value:'Relecture exacte du prix de test'}});
 fireEvent.click(screen.getByRole('checkbox',{name:/Je confirme la libération/}));
 fireEvent.click(screen.getByRole('button',{name:'Enregistrer l’acte du Patron'}));
 await screen.findByRole('button',{name:'Réessayer le même acte du Patron'});
}
test('recovers the same uncertain release after remount without a second human act',async()=>{
 const h=await setup();const view=render(<BuyerPriceCommercialReview {...h.props}/>);await submit();
 const original=structuredClone(h.api.recordBuyerPriceRelease.mock.calls[0][3]);view.unmount();
 h.api.recordBuyerPriceRelease.mockImplementation(async(_case,_doc,_version,input)=>({command_id:input.command_id,idempotency_key:input.idempotency_key,result_code:'BUYER_PRICE_RELEASE_RECORDED',aggregate_refs:[{aggregate_type:'BuyerPriceRelease',aggregate_id:input.command_id,aggregate_revision:1}],event_ids:[],replayed:true}));
 render(<BuyerPriceCommercialReview {...h.props}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Réessayer le même acte du Patron'}));
 await screen.findByText(/Acte du Patron enregistré/);
 expect(h.api.recordBuyerPriceRelease.mock.calls[1][3]).toEqual(original);
 expect(h.api.readBuyerPriceCommercialReview).toHaveBeenCalledTimes(1);
 expect(h.intents.size).toBe(0);
});
test('isolates pending releases by owner, case, version and exact private hash',async()=>{
 const h=await setup();const view=render(<BuyerPriceCommercialReview {...h.props}/>);await submit();
 for(const change of [{ownerKey:'other'},{caseId:'other'},{reference:{...reference,version:2}},{reference:{...reference,content_sha256:'b'.repeat(64)}}]){
  view.rerender(<BuyerPriceCommercialReview {...h.props} {...change}/>);
  expect(screen.queryByRole('button',{name:'Réessayer le même acte du Patron'})).not.toBeInTheDocument();
 }
 view.rerender(<BuyerPriceCommercialReview {...h.props}/>);
 expect(await screen.findByRole('button',{name:'Réessayer le même acte du Patron'})).toBeEnabled();
 expect(h.api.recordBuyerPriceRelease).toHaveBeenCalledTimes(1);
});
test('clears a definitively refused resumed act and requires a new reading',async()=>{
 const h=await setup();const view=render(<BuyerPriceCommercialReview {...h.props}/>);await submit();view.unmount();
 h.api.recordBuyerPriceRelease.mockRejectedValue({status:422,detail:'PRICE_SOURCE_CHANGED'});
 render(<BuyerPriceCommercialReview {...h.props}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Réessayer le même acte du Patron'}));
 await screen.findByText(/Acte refusé/);expect(h.intents.size).toBe(0);
 expect(screen.queryByRole('checkbox',{name:/Je confirme la libération/})).not.toBeInTheDocument();
 expect(screen.getByRole('button',{name:'Relire le prix destiné à l’acheteur'})).toBeEnabled();
 await waitFor(()=>expect(h.api.recordBuyerPriceRelease).toHaveBeenCalledTimes(2));
});

test.each([401,403,404])('keeps an uncertain act when access is refused before its retry (%s)',async status=>{
 const h=await setup();render(<BuyerPriceCommercialReview {...h.props}/>);await submit();
 const original=structuredClone(h.api.recordBuyerPriceRelease.mock.calls[0][3]);
 h.api.recordBuyerPriceRelease.mockRejectedValue({status,detail:'FORBIDDEN'});
 fireEvent.click(await screen.findByRole('button',{name:'Réessayer le même acte du Patron'}));
 await waitFor(()=>expect(h.api.recordBuyerPriceRelease).toHaveBeenCalledTimes(2));
 expect(h.api.recordBuyerPriceRelease.mock.calls[1][3]).toEqual(original);
 expect(await screen.findByRole('button',{name:'Réessayer le même acte du Patron'})).toBeEnabled();
 expect([...h.intents.values()]).toEqual([original]);
 expect(screen.queryByRole('region',{name:'Prix commercial proposé'})).not.toBeInTheDocument();
 expect(screen.getByRole('button',{name:'Relire le prix destiné à l’acheteur'})).toBeDisabled();
});
