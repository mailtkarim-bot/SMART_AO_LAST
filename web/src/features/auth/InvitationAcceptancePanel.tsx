import {useLayoutEffect,useRef,useState} from "react";
import type {ApiClient} from "../../infrastructure/api";

export function InvitationAcceptancePanel({api}:{api:Pick<ApiClient,"verifyInvitation"|"acceptInvitation">}){
 const active=useRef(true),sending=useRef(false);
 useLayoutEffect(()=>{active.current=true;return()=>{active.current=false;};},[]);
 const[token,setToken]=useState(""),[password,setPassword]=useState(""),[confirmation,setConfirmation]=useState("");
 const[verified,setVerified]=useState(""),[busy,setBusy]=useState(false),[message,setMessage]=useState("");
 async function run(action:()=>Promise<void>){
  if(sending.current)return;sending.current=true;setBusy(true);setMessage("");
  try{await action();}catch{if(active.current)setMessage("Invitation indisponible, refusée ou résultat inconnu. En cas d’acceptation incertaine, essayez la connexion avant de demander une réémission.");}
  finally{sending.current=false;if(active.current)setBusy(false);}
 }
 return <section className="section-block" aria-label="Accepter une invitation">
  <div className="section-heading"><h2>Vous avez reçu une invitation</h2></div>
  <p>Le secret reste dans ce formulaire. L’acceptation ne crée aucune session, affectation ni validation MFA.</p>
  <form className="create-case-form" onSubmit={event=>{event.preventDefault();if(verified!==token||!token||password.length<14||password!==confirmation)return;void run(async()=>{await api.acceptInvitation(token,password);if(active.current){setToken("");setVerified("");setPassword("");setConfirmation("");setMessage("Invitation acceptée. Connectez-vous ensuite avec votre email, le Tenant ID communiqué par le Patron et votre mot de passe, puis validez votre MFA.");}});}}>
   <fieldset disabled={busy}>
    <legend>Vérifier puis accepter personnellement</legend>
    <label><span>Secret d’invitation reçu</span><input required type="password" autoComplete="off" maxLength={512} value={token} onChange={e=>{setToken(e.target.value);setVerified("");setMessage("");}}/></label>
    <button className="secondary-button" type="button" disabled={!token||busy} onClick={()=>void run(async()=>{await api.verifyInvitation(token);if(active.current){setVerified(token);setMessage("Invitation vérifiée. Choisissez votre mot de passe pour l’accepter.");}})}>Vérifier l’invitation</button>
    <label><span>Mot de passe du compte invité</span><input required type="password" autoComplete="new-password" minLength={14} maxLength={1024} value={password} onChange={e=>setPassword(e.target.value)}/></label>
    <label><span>Confirmer ce mot de passe</span><input required type="password" autoComplete="new-password" minLength={14} maxLength={1024} value={confirmation} onChange={e=>setConfirmation(e.target.value)}/></label>
    <button className="primary-button" type="submit" disabled={busy||!token||verified!==token||password.length<14||password!==confirmation}>Accepter l’invitation</button>
   </fieldset>
  </form>
  {message&&<p role="status">{message}</p>}
 </section>;
}
