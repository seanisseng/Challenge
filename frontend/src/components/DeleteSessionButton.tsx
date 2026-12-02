import { useRef, useState } from "react";
import { Trash2 } from "lucide-react";
import { ApiError, deleteSession } from "../lib/api";
import { RaceDialog } from "./RaceDialog";

export function DeleteSessionButton({ session, onDeleted, compact = false }: {
  session: { id: string; name: string };
  onDeleted: (id: string,mediaPending?:boolean) => void;
  compact?: boolean;
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirmation,setConfirmation]=useState('');
  const pending = useRef(false);
  const close = () => { if (!pending.current) setOpen(false); };
  const confirm = async () => {
    if (pending.current||confirmation!=='delete') return;
    pending.current = true;
    setBusy(true);
    setError(null);
    try {
      const result=await deleteSession(session.id,confirmation);
      setOpen(false);
      onDeleted(session.id,Boolean(result.media_cleanup_pending));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete this session. Please try again.");
    } finally {
      pending.current = false;
      setBusy(false);
    }
  };
  return <>
    <button type="button" className={compact ? "btn-danger m-3 shrink-0" : "header-end-game"}
      aria-label={compact ? `Delete session ${session.name}` : "Delete session"}
      onClick={() => { setError(null); setConfirmation(''); setOpen(true); }}>
      <Trash2 size={15} aria-hidden="true" />Delete session
    </button>
    {open ? <RaceDialog title={`Delete ${session.name}?`} onClose={close} footer={<>
      <button type="button" className="btn-secondary" disabled={busy} onClick={close}>Keep session</button>
      <button type="submit" form={`delete-session-${session.id}`} className="btn-danger" disabled={busy||confirmation!=='delete'}>{busy ? "Deleting..." : "Delete permanently"}</button>
    </>}>
      <p>This permanently deletes this session, its teams, challenges, clues, submissions and progress. Connected players will be disconnected.</p>
      <p>Uploaded images and videos belonging to this session will also be removed from Storage. Failed media cleanup retries automatically.</p>
      <p>This cannot be undone.</p>
      <form id={`delete-session-${session.id}`} onSubmit={event=>{event.preventDefault();void confirm();}}>
        <label htmlFor={`delete-confirmation-${session.id}`}>Type <strong>delete</strong> to confirm</label>
        <input id={`delete-confirmation-${session.id}`} className="field" value={confirmation} disabled={busy} autoComplete="off" autoCapitalize="none" autoCorrect="off" spellCheck={false} onChange={event=>setConfirmation(event.target.value)}/>
      </form>
      {error ? <p role="alert">{error}</p> : null}
    </RaceDialog> : null}
  </>;
}
