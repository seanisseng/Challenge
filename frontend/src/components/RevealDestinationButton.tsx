import {useRef,useState} from 'react';
import {MapPinned} from 'lucide-react';
import {ApiError,revealFinalDestination} from '../lib/api';
import {RaceDialog} from './RaceDialog';

export function RevealDestinationButton({sessionId,resetVersion,status,hasDestination,revealed,disabled,onReload,className='btn-secondary'}:{
 className?:string;
 sessionId:string;resetVersion:number;status:string;hasDestination:boolean;revealed:boolean;disabled:boolean;onReload:()=>Promise<void>;
}) {
 const [expected,setExpected]=useState<number|null>(null),[busy,setBusy]=useState(false),[error,setError]=useState<string|null>(null);
 const pending=useRef(false);
 const [confirmation,setConfirmation]=useState('');
 const close=()=>{if(!pending.current)setExpected(null);};
 const reveal=async()=>{
  if(pending.current||expected===null||disabled||status!=='active'||revealed||confirmation!=='reveal')return;
  pending.current=true;setBusy(true);setError(null);
  try{await revealFinalDestination(sessionId,expected,confirmation);await onReload();setExpected(null);}
  catch(error){setError(error instanceof ApiError?error.message:'Could not reveal the destination. Please refresh and try again.');}
  finally{pending.current=false;setBusy(false);}
 };
 return <>
  <button type="button" className={className} disabled={disabled||busy||revealed||status!=='active'||!hasDestination}
   onClick={()=>{setExpected(resetVersion);setConfirmation('');setError(null);}}><MapPinned size={18} aria-hidden="true"/>{revealed?'Destination revealed':'Reveal final destination'}</button>
  {expected!==null?<RaceDialog title="Reveal the final destination?" eyebrow="HOST CONTROL" onClose={close} footer={<>
   <button type="button" className="btn-secondary" disabled={busy} onClick={close}>Keep hidden</button>
   <button type="submit" form="reveal-destination-form" className="btn-primary" disabled={busy||disabled||confirmation!=='reveal'}>{busy?'Revealing...':'Reveal to all players'}</button>
  </>}>
   <p>Tell every player: time is running out. Head to the final destination now.</p>
   <p>The destination will appear on everyone's map, including players who are not sharing GPS. It stays visible until the session is reset.</p>
   <form id="reveal-destination-form" onSubmit={event=>{event.preventDefault();void reveal();}}>
    <label htmlFor="reveal-confirmation">Type <strong>reveal</strong> to confirm</label>
    <input id="reveal-confirmation" className="field" value={confirmation} disabled={busy} autoComplete="off" autoCapitalize="none" autoCorrect="off" spellCheck={false} onChange={event=>setConfirmation(event.target.value)}/>
   </form>
   {error?<p role="alert">{error}</p>:null}
  </RaceDialog>:null}
 </>;
}
