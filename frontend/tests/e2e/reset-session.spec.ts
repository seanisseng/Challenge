import {expect,test} from '@playwright/test';
import {fixtureState,installBoardFixture} from './board.fixture';
import type {WebSocketRoute} from '@playwright/test';
import type {TeamState} from '../../src/lib/types';

test('reset requires confirmation, refreshes the lobby, and keeps the room and teams',async({page})=>{
 const fixture=await installBoardFixture(page);let requests=0;
 await page.route('**/api/admin/sessions/design-session/reset',async route=>{
  requests++;expect(route.request().postDataJSON()).toEqual({expected_version:0,confirmation:'reset'});
  fixture.state.session.status='lobby';fixture.state.session.board_visible=false;
  fixture.state.submissions=[];
  await new Promise(resolve=>setTimeout(resolve,150));
  await route.fulfill({json:{ok:true}});fixture.push();
 });
 await page.goto('/admin');
 await page.getByRole('button',{name:'Reset session',exact:true}).click();
 const dialog=page.getByRole('dialog',{name:'Reset Game 2?',exact:true});
 await expect(dialog).toContainText('Removed challenges return');
 await expect(dialog.getByRole('button',{name:'Reset game progress',exact:true})).toBeDisabled();
 await dialog.getByLabel('Type reset to confirm').fill('reveal');
 await dialog.getByLabel('Type reset to confirm').press('Enter');expect(requests).toBe(0);
 await dialog.getByRole('button',{name:'Keep playing',exact:true}).click();
 expect(requests).toBe(0);
 await page.getByRole('button',{name:'Reset session',exact:true}).click();
 await expect(dialog.getByLabel('Type reset to confirm')).toHaveValue('');
 await dialog.getByLabel('Type reset to confirm').fill('reset');
 await dialog.getByRole('button',{name:'Reset game progress',exact:true}).dblclick();
 await expect(dialog).not.toBeVisible();
 await expect(page.getByText('Session reset. The full challenge pool is ready in the lobby.',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Reveal Board',exact:true})).toBeVisible();
 expect(requests).toBe(1);
 expect(await page.evaluate(()=>localStorage.getItem('challenge.admin-session'))).toBe('design-session');
 await page.getByRole('button',{name:'Team codes',exact:true}).click();
 await expect(page.getByText('RACE01',{exact:true})).toBeVisible();
});

test('reset error keeps the confirmation open and allows retry',async({page})=>{
 await installBoardFixture(page);let requests=0;
 await page.route('**/api/admin/sessions/design-session/reset',async route=>{
  requests++;await route.fulfill(requests===1?{status:503,json:{detail:'Could not reset. Try again.'}}:{json:{ok:true}});
 });
 await page.goto('/admin');await page.getByRole('button',{name:'Reset session',exact:true}).click();
 const dialog=page.getByRole('dialog',{name:'Reset Game 2?',exact:true});
 await dialog.getByLabel('Type reset to confirm').fill('reset');
 await dialog.getByRole('button',{name:'Reset game progress',exact:true}).click();
 await expect(dialog.getByRole('alert')).toHaveText('Could not reset. Try again.');
 await dialog.getByRole('button',{name:'Reset game progress',exact:true}).click();
 await expect(dialog).not.toBeVisible();expect(requests).toBe(2);
});

test('connected players return to the lobby and can earn the same clue again',async({page})=>{
 const host=fixtureState();let socket:WebSocketRoute|undefined;
 const state:TeamState={kind:'team',session:host.session,team:{id:'team-0',name:'Team 1',join_code:'RACE01'},
  me:{id:'member-1',name:'Player'},board:host.board,progress:host.progress,
  clues:[],my_submissions:[],clue_awards:[]};
 const clue={id:'same-clue',tier:'tier1' as const,title:'Find the landmark',body:'A clue for this round',media_url:null,unlocked_at:'2026-12-02T10:00:00Z'};
 await page.addInitScript(()=>localStorage.setItem('challenge.team-token','local-reset-player'));
 await page.route(/\/api\//,route=>route.fulfill({json:state}));
 await page.routeWebSocket(/\/ws\?/,ws=>{socket=ws;ws.send(JSON.stringify(state));});
 await page.goto('/');
 await expect(page.getByRole('button',{name:`Tier 1 ${host.board[0].title} Anywhere`,exact:true})).toBeVisible();
 state.clues=[clue];socket!.send(JSON.stringify(state));
 const reward=page.getByRole('dialog',{name:'Clue unlocked!',exact:true});
 await expect(reward).toBeVisible();
 state.session={...state.session,status:'lobby',board_visible:false,reset_version:1};
 state.clues=[];state.board=[];socket!.send(JSON.stringify(state));
 await expect(reward).not.toBeVisible();
 await expect(page.getByRole('heading',{name:'Your next move awaits.',exact:true})).toBeVisible();
 expect(await page.evaluate(()=>localStorage.getItem('challenge.team-token'))).toBe('local-reset-player');
 state.session={...state.session,status:'active',board_visible:true,board_reveal_version:2};
 state.board=host.board.map(card=>({...card,id:'new-'+card.id}));
 socket!.send(JSON.stringify(state));
 await expect(page.getByRole('button',{name:`Tier 1 ${host.board[0].title} Anywhere`,exact:true})).toBeVisible();
 state.clues=[clue];socket!.send(JSON.stringify(state));
 await expect(reward).toBeVisible();
 await expect(reward).toContainText('Find the landmark');
});
