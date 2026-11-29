import {fireEvent,render,screen,waitFor} from '@testing-library/react';
import {expect,test,vi} from 'vitest';
import {WorkingBuyerPanel} from './WorkingBuyerPanel';
import {BuyerDocxIntentStore} from './BuyerDocxIntentStore';
import type {ApiClient} from '../../infrastructure/api';
import type {WorkingBuyerReading} from '../../shared/types';
const template={document_id:'doc',dce_version_id:'dce',sha256:'a'.repeat(64)};
function reading():WorkingBuyerReading{return {package_id:'pkg',package_revision:7,non_releaseable:true,source_context_sha256:'b'.repeat(64),
 source_context:{dce_version_id:'dce',coverage:'UNKNOWN',gate_effect:'NONE',documents:[{document_id:'doc',sha256:template.sha256,filename:'CRT.xlsx',media_type:'xlsx',state:'COMPLETED'},...Array.from({length:7},(_,i)=>({document_id:`unread-${i}`,sha256:'c'.repeat(64),filename:`Pièce non lue ${i}.pdf`,media_type:'pdf',state:'REVIEW_REQUIRED'}))]},
 templates:[{reference:template,filename:'CRT.xlsx',state:'INSPECTED',regions:[{locator:'CRT!D6',xml_sha256:'d'.repeat(64),text:''}]}],history:[]}}
async function enter(){
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));
 await screen.findByText(/7 pièces sans lecture prouvée/);
 fireEvent.change(screen.getByLabelText('Cadre Excel acheteur'),{target:{value:'doc'}});
 fireEvent.click(screen.getByRole('checkbox',{name:'CRT!D6'}));
 fireEvent.change(screen.getByLabelText('Texte proposé · CRT!D6'),{target:{value:'Méthode proposée'}});
 fireEvent.change(screen.getByLabelText('Manques · CRT!D6'),{target:{value:'Équipe non fournie'}});
 fireEvent.change(screen.getByLabelText('Pièce source déclarée · CRT!D6'),{target:{value:'doc'}});
 fireEvent.change(screen.getByLabelText('Page ou repère déclaré · CRT!D6'),{target:{value:'CCTP page 4'}});
}
test('preserves the same exact unknown create through navigation and verifies its result before review',async()=>{
 const store=new BuyerDocxIntentStore();const read=vi.fn().mockResolvedValue(reading());
 const write=vi.fn().mockRejectedValueOnce(Error('lost after commit')).mockImplementationOnce(async(_pkg,_op,input)=>({command_id:input.command_id,idempotency_key:input.idempotency_key}));
 const api={readWorkingBuyerResponses:read,writeWorkingBuyerResponse:write} as unknown as ApiClient;
 const props={api,store,ownerKey:'owner',caseId:'case',packageId:'pkg'};
 const first=render(<WorkingBuyerPanel {...props}/>);await enter();
 expect(screen.queryByRole('button',{name:/Accepter/})).not.toBeInTheDocument();
 fireEvent.click(screen.getByRole('button',{name:'Enregistrer le brouillon Excel non libérable'}));
 await screen.findByText(/Résultat inconnu/);const original=structuredClone(write.mock.calls[0][2]);
 expect(original.fields[0].missing).toBe('Équipe non fournie');
 first.unmount();render(<WorkingBuyerPanel {...props}/>);
 fireEvent.click(screen.getByRole('button',{name:'Reprendre la même intention Excel'}));
 await screen.findByText(/Commande reçue/);
 expect(write.mock.calls[1][2]).toEqual(original);
 const after=reading();after.package_revision=8;after.history=[{command_id:original.command_id,draft_id:original.draft_id,version:1,revision:1,state:'DRAFT',content_sha256:'f'.repeat(64),context_state:'CURRENT',review_note:null,content:'Proposition avec manques',source_context_sha256:'b'.repeat(64),authoring:{template,fields:original.fields},source_context:after.source_context}];
 read.mockResolvedValue({...after,history:[{...after.history[0],draft_id:'different-target'}]});
 fireEvent.click(screen.getByRole('button',{name:'Vérifier le résultat Excel'}));
 await screen.findByText(/Résultat incompatible/);
 expect(screen.getByText(/Intention conservée/)).toBeInTheDocument();
 read.mockResolvedValue(after);
 fireEvent.click(screen.getByRole('button',{name:'Vérifier le résultat Excel'}));
 await screen.findByText(/Version exacte relue/);
 expect(screen.getByRole('button',{name:'Demander la relecture de rédaction'})).toBeEnabled();
 expect(write).toHaveBeenCalledTimes(2);
});
test('shows stale sources and only offers writing observations to Patron',async()=>{
 const data=reading();data.history=[{command_id:'old',draft_id:'draft',version:1,revision:2,state:'REVIEW_REQUESTED',content_sha256:'f'.repeat(64),context_state:'STALE',review_note:null,content:'Texte exact',source_context_sha256:'b'.repeat(64),authoring:{template,fields:[]},source_context:data.source_context}];
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:vi.fn()} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={new BuyerDocxIntentStore()} ownerKey="patron" caseId="case" packageId="pkg" patron/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));
 await screen.findByText(/Sources remplacées/);
 fireEvent.change(screen.getByLabelText('Observations de rédaction'),{target:{value:'Relu'}});
 expect(screen.getByRole('button',{name:/Enregistrer la relecture avec observations/})).toBeDisabled();
 expect(screen.queryByRole('button',{name:'Enregistrer le brouillon Excel non libérable'})).not.toBeInTheDocument();
 expect(api.writeWorkingBuyerResponse).not.toHaveBeenCalled();
});
test('keeps an uncertain intent hidden when the owner or case changes',async()=>{
 const store=new BuyerDocxIntentStore();const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(reading()),writeWorkingBuyerResponse:vi.fn().mockRejectedValue(Error('lost'))} as unknown as ApiClient;
 const view=render(<WorkingBuyerPanel api={api} store={store} ownerKey="owner" caseId="case" packageId="pkg"/>);
 await enter();fireEvent.click(screen.getByRole('button',{name:'Enregistrer le brouillon Excel non libérable'}));await screen.findByText(/Résultat inconnu/);
 view.rerender(<WorkingBuyerPanel api={api} store={store} ownerKey="other" caseId="case" packageId="pkg"/>);
 await waitFor(()=>expect(screen.queryByText(/Intention conservée/)).not.toBeInTheDocument());
});

test('qualifies source causes and shows exact declared company gaps without any write',async()=>{
 const data=reading();data.source_context.documents[1].reason='MEDIA_TYPE_UNSUPPORTED';
 data.source_context.documents[2].reason='DOCUMENT_PROTECTED';
 data.source_context.documents[3].reason='PDF_LARGE_IMAGE_REVIEW_REQUIRED';
 const field={locator:'CRT!D6',expected_xml_sha256:'d'.repeat(64),content:'Proposition à relire',missing:'Équipe et justificatifs entreprise non fournis.',source_note:'CCTP page 4',source_document_id:'doc',source_sha256:template.sha256};
 data.history=[{command_id:'created',draft_id:'draft',version:1,revision:2,state:'REVIEW_REQUESTED',content_sha256:'f'.repeat(64),context_state:'CURRENT',review_note:null,content:'Texte exact',source_context_sha256:'b'.repeat(64),source_context:data.source_context,authoring:{template,fields:[field]}}];
 const before=structuredClone(data);const write=vi.fn();
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:write} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={new BuyerDocxIntentStore()} ownerKey="patron" caseId="case" packageId="pkg" patron/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));
 expect(await screen.findByRole('region',{name:'Pièces dont la lecture reste à qualifier'})).toBeInTheDocument();
 expect(screen.getByText('Format non lu par le logiciel')).toBeInTheDocument();
 expect(screen.getByText('Document protégé')).toBeInTheDocument();
 expect(screen.getByText('Lecture à qualifier')).toBeInTheDocument();
 expect(screen.getByRole('region',{name:'Informations entreprise déclarées manquantes'})).toHaveTextContent(field.missing);
 expect(data).toEqual(before);expect(write).not.toHaveBeenCalled();
});

function previousWriting(data:WorkingBuyerReading){
 const field={locator:'CRT!D6',expected_xml_sha256:'d'.repeat(64),content:'Méthode déjà rédigée',missing:'Équipe réelle manquante',source_note:'CCTP page 4',source_document_id:'unread-0',source_sha256:'c'.repeat(64)};
 data.history=[{command_id:'old-note',draft_id:'draft',version:2,revision:3,state:'REVIEWED_WITH_NOTES',content_sha256:'f'.repeat(64),context_state:'STALE',review_note:'Observation ancienne',content:'Ancien texte',source_context_sha256:'e'.repeat(64),source_context:data.source_context,authoring:{template,fields:[field]}}];
 return field;
}
test('resumes prior wording explicitly into current context without inheriting a human act',async()=>{
 const data=reading();const field=previousWriting(data);const before=structuredClone(data);const write=vi.fn().mockResolvedValue({});
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:write} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={new BuyerDocxIntentStore()} ownerKey="owner" caseId="case" packageId="pkg"/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));await screen.findByText(/Sources remplacées/);
 fireEvent.change(screen.getByLabelText('Cadre Excel acheteur'),{target:{value:'doc'}});
 fireEvent.click(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'}));
 expect(screen.getByLabelText('Texte proposé · CRT!D6')).toHaveValue(field.content);
 expect(screen.getByLabelText('Manques · CRT!D6')).toHaveValue(field.missing);
 expect(screen.getByLabelText('Page ou repère déclaré · CRT!D6')).toHaveValue(field.source_note);
 expect(write).not.toHaveBeenCalled();expect(data).toEqual(before);
 fireEvent.click(screen.getByRole('button',{name:'Enregistrer le brouillon Excel non libérable'}));
 await waitFor(()=>expect(write).toHaveBeenCalledTimes(1));
 const [_pkg,operation,input]=write.mock.calls[0];expect(operation).toBe('CREATE');expect(input.expected_source_context_sha256).toBe(data.source_context_sha256);
 expect(input.fields).toEqual([field]);expect(input).not.toHaveProperty('review_note');expect(input).not.toHaveProperty('expected_revision');
});
test('clears a replaced source and its locator while retaining the proposed wording',async()=>{
 const data=reading();const old=previousWriting(data);data.source_context.documents[1].sha256='9'.repeat(64);
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:vi.fn()} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={new BuyerDocxIntentStore()} ownerKey="owner" caseId="case" packageId="pkg"/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));await screen.findByText(/Sources remplacées/);
 fireEvent.change(screen.getByLabelText('Cadre Excel acheteur'),{target:{value:'doc'}});
 fireEvent.click(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'}));
 expect(screen.getByLabelText('Texte proposé · CRT!D6')).toHaveValue(old.content);
 expect(screen.getByLabelText('Pièce source déclarée · CRT!D6')).toHaveValue('');
 expect(screen.getByLabelText('Page ou repère déclaré · CRT!D6')).toHaveValue('');
 expect(screen.getByRole('button',{name:'Enregistrer le brouillon Excel non libérable'})).toBeDisabled();
 expect(api.writeWorkingBuyerResponse).not.toHaveBeenCalled();
});
test('refuses to copy wording into a changed buyer frame',async()=>{
 const data=reading();previousWriting(data);data.templates[0].reference={...template,sha256:'9'.repeat(64)};
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:vi.fn()} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={new BuyerDocxIntentStore()} ownerKey="owner" caseId="case" packageId="pkg"/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));await screen.findByText(/Sources remplacées/);
 fireEvent.change(screen.getByLabelText('Cadre Excel acheteur'),{target:{value:'doc'}});
 fireEvent.click(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'}));
 expect(screen.getByRole('status')).toHaveTextContent('Cadre acheteur modifié');
 expect(screen.queryByLabelText('Texte proposé · CRT!D6')).not.toBeInTheDocument();
 expect(api.writeWorkingBuyerResponse).not.toHaveBeenCalled();
});

test('does not overwrite current edits or resume while an outcome remains uncertain',async()=>{
 const data=reading();previousWriting(data);const store=new BuyerDocxIntentStore();
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:vi.fn().mockRejectedValue(Error('lost'))} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={store} ownerKey="owner" caseId="case" packageId="pkg"/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));await screen.findByText(/Sources remplacées/);
 fireEvent.change(screen.getByLabelText('Cadre Excel acheteur'),{target:{value:'doc'}});
 fireEvent.click(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'}));
 fireEvent.change(screen.getByLabelText('Texte proposé · CRT!D6'),{target:{value:'Modification utilisateur'}});
 expect(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'})).toBeDisabled();
 fireEvent.click(screen.getByRole('button',{name:'Enregistrer le brouillon Excel non libérable'}));await screen.findByText(/Résultat inconnu/);
 expect(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'})).toBeDisabled();
 expect(screen.getByLabelText('Texte proposé · CRT!D6')).toHaveValue('Modification utilisateur');
 expect(api.writeWorkingBuyerResponse).toHaveBeenCalledTimes(1);
});
test('refuses a changed cell fingerprint even when the frame reference is unchanged',async()=>{
 const data=reading();previousWriting(data);data.templates[0].regions[0].xml_sha256='9'.repeat(64);
 const api={readWorkingBuyerResponses:vi.fn().mockResolvedValue(data),writeWorkingBuyerResponse:vi.fn()} as unknown as ApiClient;
 render(<WorkingBuyerPanel api={api} store={new BuyerDocxIntentStore()} ownerKey="owner" caseId="case" packageId="pkg"/>);
 fireEvent.click(screen.getByRole('button',{name:'Lire les brouillons Excel de travail'}));await screen.findByText(/Sources remplacées/);
 fireEvent.change(screen.getByLabelText('Cadre Excel acheteur'),{target:{value:'doc'}});
 fireEvent.click(screen.getByRole('button',{name:'Reprendre les textes de la version précédente'}));
 expect(screen.getByRole('status')).toHaveTextContent('régions incompatibles');
 expect(screen.queryByLabelText('Texte proposé · CRT!D6')).not.toBeInTheDocument();
 expect(api.writeWorkingBuyerResponse).not.toHaveBeenCalled();
});
