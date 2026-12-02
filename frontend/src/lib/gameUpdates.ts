import type {AdminState,TeamState} from './types';

export interface TeamGameUpdate {
 kind:'team_update';session_id:string;team_id:string;
 changes:Pick<TeamState,'session'> & Partial<Pick<TeamState,'board'|'progress'|'clues'|'clue_awards'|'my_submissions'|'map'|'history_more'>>;
}
export interface AdminGameUpdate {
 kind:'admin_update';session_id:string;
 changes:Pick<AdminState,'session'> & Partial<Pick<AdminState,'board'|'queue'|'progress'|'submissions'|'map'|'history_more'>>;
}
export function mergeTeamGameUpdate(state:TeamState,event:TeamGameUpdate):TeamState {
 if((event.changes.session?.reset_version??0)<(state.session.reset_version??0))return state;
 return event.session_id===state.session.id&&event.team_id===state.team.id?{...state,...event.changes}:state;
}
export function mergeAdminGameUpdate(state:AdminState,event:AdminGameUpdate):AdminState {
 if((event.changes.session?.reset_version??0)<(state.session.reset_version??0))return state;
 return event.session_id===state.session.id?{...state,...event.changes}:state;
}
