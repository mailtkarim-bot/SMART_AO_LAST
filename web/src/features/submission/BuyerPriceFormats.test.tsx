import {render,screen} from '@testing-library/react';
import {expect,it} from 'vitest';
import {BuyerFormatComparisons} from './BuyerFormatComparisons';
import {controlFixture} from './finalControl.testdata';
import type {SubmissionFinalControl} from '../../shared/types';

it.each(['XLSX','JSON'] as const)('shows the price file, its source and the observed %s result without conformity',wanted=>{
 const mismatch=wanted==='XLSX';
 const report:SubmissionFinalControl={...controlFixture(),local_delivery_mode:'LOCAL_ZIP',buyer_formats_state:'OBSERVATIONS_AVAILABLE',
  format_comparisons:[{requirement_id:'price-format',source_excerpt:`Le fichier de prix doit être remis au format ${wanted}.`,source_locator:'RC · ligne 18',source_anchor:{source_sha256:'d'.repeat(64)},confirmation:'CONFIRMED',scope:'BUYER_PRICE',requested:wanted,
   files:[{archive_path:'buyer-price.json',document_id:'price-document',sha256:'e'.repeat(64),byte_size:120,requirement_ids:[],presence:'VERIFIED_SOURCE',signature:'UNKNOWN',document_kind:'RELEASED_BUYER_PRICE',media_type:'application/json'}],state:mismatch?'OBSERVED_MISMATCH':'OBSERVED_MATCH',reason_code:mismatch?'MIME_DIFFERS':'MIME_EQUAL',applicability:'UNKNOWN',conformity:'UNKNOWN'}]};
 render(<BuyerFormatComparisons report={report}/>);
 expect(screen.getByText(new RegExp(`${mismatch?'Écart observé':'Concordance observée'} · Prix commercial libéré · ${wanted}`))).toBeInTheDocument();
 expect(screen.getByText(/buyer-price.json · MIME : application\/json/)).toHaveTextContent('e'.repeat(64));
 expect(screen.getByText(/RC · ligne 18/)).toBeInTheDocument();
 expect(screen.getByText(/Applicabilité : UNKNOWN · Conformité : UNKNOWN/)).toBeInTheDocument();
 expect(screen.queryByRole('button')).not.toBeInTheDocument();
});
