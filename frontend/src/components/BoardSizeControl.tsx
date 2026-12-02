import {useRef, useState} from 'react';
import {LayoutGrid} from 'lucide-react';
import {ApiError, setBoardSize} from '../lib/api';
import type {SessionInfo} from '../lib/types';
import {RaceDialog} from './RaceDialog';

export function BoardSizeControl({session, pendingChallenges, disabled, onAction}: {
  session: SessionInfo;
  pendingChallenges: number;
  disabled: boolean;
  onAction: (action: () => Promise<unknown>) => Promise<void>;
}) {
  const [expected, setExpected] = useState<{limit: number; resetVersion: number} | null>(null);
  const [draft, setDraft] = useState('');
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const pending = useRef(false);
  const limit = Number(draft);
  const valid = Number.isInteger(limit) && limit >= Math.max(1, pendingChallenges) && limit <= 24;
  const close = () => {if (!pending.current) setExpected(null);};
  const apply = async () => {
    if (pending.current || disabled || !expected || !valid || limit === expected.limit || session.status === 'ended') return;
    pending.current = true; setBusy(true); setError(null);
    try {
      await onAction(async () => {
        try {
          await setBoardSize(session.id, limit, expected.limit, expected.resetVersion);
          setExpected(null);
        } catch (err) {
          setError(err instanceof ApiError ? err.message : 'Could not change the board size. Please try again.');
          throw err;
        }
      });
    } finally {pending.current = false; setBusy(false);}
  };
  return <>
    <button type="button" className="btn-secondary" disabled={disabled || busy} onClick={() => {
      setExpected({limit: session.active_task_limit, resetVersion: session.reset_version ?? 0});
      setDraft(String(session.active_task_limit)); setError(null);
    }}><LayoutGrid size={18} aria-hidden="true"/>Change board size</button>
    {expected ? <RaceDialog title="Change board size" onClose={close} footer={<>
      <button type="button" className="btn-secondary" disabled={busy} onClick={close}>Cancel</button>
      <button type="submit" form="board-size-form" className="btn-primary" disabled={busy || disabled || !valid || limit === expected.limit}>
        {busy ? 'Updating board...' : 'Apply board size'}
      </button>
    </>}>
      <form id="board-size-form" onSubmit={event => {event.preventDefault(); void apply();}}>
        <label htmlFor="live-challenge-limit">Live challenge limit</label>
        <input id="live-challenge-limit" className="field" type="number" min={Math.max(1, pendingChallenges)} max={24} step={1}
          value={draft} disabled={busy} onChange={event => setDraft(event.target.value)} aria-describedby="board-size-help"/>
        <p id="board-size-help">Choose 1–24 challenges. Increasing the limit draws the next challenges from the queue. Reducing it returns the last open challenges to the front of the queue.</p>
        <p>Challenges awaiting review stay on the board. {pendingChallenges ? `Review those submissions before reducing below ${pendingChallenges} ${pendingChallenges === 1 ? 'challenge' : 'challenges'}.` : 'Teams keep their progress.'}</p>
        <p>If the queue runs out, the board shows as many challenges as remain available. The game keeps running.</p>
        {error ? <p role="alert">{error}</p> : null}
      </form>
    </RaceDialog> : null}
  </>;
}
