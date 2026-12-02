import {useRef, useState} from 'react';
import {RotateCcw} from 'lucide-react';
import {ApiError, resetSession} from '../lib/api';
import {RaceDialog} from './RaceDialog';

export function ResetSessionButton({session, onReset}: {
  session: {id: string; name: string; reset_version?: number};
  onReset: (id: string) => void;
}) {
  const [version, setVersion] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pending = useRef(false);
  const close = () => {if (!pending.current) setVersion(null);};
  const confirm = async () => {
    if (pending.current || version === null) return;
    pending.current = true; setBusy(true); setError(null);
    try {
      await resetSession(session.id, version);
      setVersion(null);
      onReset(session.id);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : 'Could not reset this session. Please try again.');
    } finally {
      pending.current = false; setBusy(false);
    }
  };
  return <>
    <button type="button" className="header-end-game" onClick={() => {
      setError(null); setVersion(session.reset_version ?? 0);
    }}><RotateCcw size={15} aria-hidden="true"/>Reset session</button>
    {version !== null ? <RaceDialog title={`Reset ${session.name}?`} onClose={close} footer={<>
      <button type="button" className="btn-secondary" disabled={busy} onClick={close}>Keep playing</button>
      <button type="button" className="btn-danger" disabled={busy} onClick={() => void confirm()}>{busy ? 'Resetting...' : 'Reset game progress'}</button>
    </>}>
      <p>This clears all submissions, reviews, claims and unlocked clues, and returns everyone to the lobby.</p>
      <p>Removed challenges return. The full challenge pool is restored from the current catalog and reshuffled. Session-only challenge edits are cleared.</p>
      <p>Your room code, teams, player access and map settings stay the same. The shrink timer and current locations are cleared.</p>
      <p>This cannot be undone.</p>
      {error ? <p role="alert">{error}</p> : null}
    </RaceDialog> : null}
  </>;
}
