import {expect,test} from 'vitest';
import {sourceReadingNextStep} from './workingBuyerGaps';

test.each([
 ['UNSUPPORTED','MEDIA_TYPE_UNSUPPORTED','Format non lu par le logiciel','export lisible'],
 ['FAILED_SAFE','DOCUMENT_PROTECTED','Document protégé','autorisé'],
 ['REVIEW_REQUIRED','PDF_LARGE_IMAGE_REVIEW_REQUIRED','Lecture à qualifier','relecture'],
])('explains %s without qualifying the source', (state,reason,title,action)=>{
 const source={state,reason};const before=structuredClone(source);
 const result=sourceReadingNextStep(source);
 expect(result.title).toBe(title);expect(result.action.toLowerCase()).toContain(action);
 expect(source).toEqual(before);
});

test.each([undefined,'UNRECOGNIZED_DIAGNOSTIC'])('keeps an unknown reason unresolved: %s',reason=>{
 expect(sourceReadingNextStep({state:'UNKNOWN',reason})).toEqual({title:'Cause non qualifiée',action:'Relire le diagnostic de cette source ; aucune lecture, exclusion ou conformité n’est déduite.'});
});
