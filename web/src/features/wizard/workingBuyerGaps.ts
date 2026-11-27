import type {WorkingBuyerSource} from '../../shared/types';

/** Explains an existing diagnostic; never changes reading state or admissibility. */
export function sourceReadingNextStep(source:Pick<WorkingBuyerSource,'state'|'reason'>):{title:string;action:string}{
 switch(source.reason){
  case 'MEDIA_TYPE_UNSUPPORTED':
   return {title:'Format non lu par le logiciel',action:'Conserver l’original et fournir, si disponible, un export lisible et sourcé. Le format d’origine reste non pris en charge.'};
  case 'DOCUMENT_PROTECTED':
   return {title:'Document protégé',action:'Obtenir une version lisible ou un accès de lecture autorisé. Aucune protection n’est retirée automatiquement.'};
  case 'PDF_LARGE_IMAGE_REVIEW_REQUIRED':
   return {title:'Lecture à qualifier',action:'Organiser une relecture ciblée : aucune lecture complète n’est déduite du seul texte disponible.'};
  default:
   return {title:'Cause non qualifiée',action:'Relire le diagnostic de cette source ; aucune lecture, exclusion ou conformité n’est déduite.'};
 }
}
