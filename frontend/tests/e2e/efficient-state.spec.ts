import {expect,test} from '@playwright/test';
import {installBoardFixture} from './board.fixture';

test('conditional polling accepts revision tags and skips unchanged responses',async({page})=>{
 await page.clock.install();
 await page.goto('/');
 await page.routeWebSocket(/\/ws\?probe/,ws=>{
  ws.send(JSON.stringify({kind:'admin',board:[{id:'kept-card'}]}));
  ws.onMessage(message=>{if(message==='ping')ws.send(JSON.stringify({kind:'pong'}));});
 });
 await page.evaluate(async()=>{
  const load=(path:string)=>import(path);
  const reactModule=await load('/node_modules/.vite/deps/react.js');
  const React=reactModule.default??reactModule;
  const domModule=await load('/node_modules/.vite/deps/react-dom_client.js');
  const {createRoot}=domModule.default??domModule;
  const {useLiveSocket}=await load('/src/lib/useLive.ts');
  const {pollAdminState}=await load('/src/lib/api.ts');
  const context=window as any;context.probe={tags:[],snapshots:[],phase:'full'};
  const original=window.fetch;
  window.fetch=async(input,init)=>{
   if(!String(input).includes('/api/admin/sessions/probe/state'))return original(input,init);
   const since=new URL(String(input),location.origin).searchParams.get('since');
   context.probe.tags.push(since);
   if(since==='1:1:1'&&context.probe.phase==='full')return new Response(null,{status:304});
   const payload=context.probe.phase==='map'?{kind:'admin_update',session_id:'probe',changes:{session:{id:'probe'},map:{stage_index:1}},_etag:'1:2:1'}:
    {kind:'admin',board:[{id:'kept-card'}],_etag:'1:1:1'};
   return new Response(JSON.stringify(payload),{headers:{'Content-Type':'application/json'}});
  };
  function Probe(){
   const [,render]=React.useState(0);
   useLiveSocket(`${location.protocol==='https:'?'wss':'ws'}://${location.host}/ws?probe`,(snapshot:any)=>{
    context.probe.snapshots.push(snapshot);render((n:number)=>n+1);
   },undefined,(signal:AbortSignal,since?:string)=>pollAdminState('probe',signal,since));
   return React.createElement('output',{id:'state-probe'},JSON.stringify(context.probe));
  }
  const element=document.createElement('div');document.body.append(element);createRoot(element).render(React.createElement(Probe));
 });
 await expect(page.locator('#state-probe')).toContainText('kept-card');
 await page.clock.runFor(70_000);
 await expect.poll(()=>page.evaluate(()=>(window as any).probe.tags.length)).toBeGreaterThan(0);
 await page.clock.runFor(70_000);
 await expect.poll(()=>page.evaluate(()=>(window as any).probe.tags.includes('1:1:1'))).toBe(true);
 expect(await page.evaluate(()=>(window as any).probe.snapshots.some((s:any)=>s===undefined))).toBe(false);
 await page.evaluate(()=>{(window as any).probe.phase='map';});
 await page.clock.runFor(70_000);
 await expect.poll(()=>page.evaluate(()=>(window as any).probe.snapshots.some((s:any)=>s.kind==='admin_update'))).toBe(true);
});

test('older reviewed submissions load on demand without replacing pending proofs',async({page})=>{
 const fixture=await installBoardFixture(page);
 fixture.state.history_more=true;
 let historyRequests=0;
 await page.route('**/api/admin/sessions/design-session/submissions/history*',route=>{
  historyRequests++;
  return route.fulfill({json:{items:[{...fixture.state.submissions[0],id:'older-proof',status:'rejected',
   review_note:'Earlier decision',submitted_at:'2026-11-01T12:00:00Z'}],more:false,next:null}});
 });
 await page.goto('/admin');
 await expect(page.getByRole('button',{name:'Load older submissions'})).toBeVisible();
 expect(historyRequests).toBe(0);
 await page.getByRole('button',{name:'Load older submissions'}).click();
 await expect(page.getByText('Earlier decision',{exact:true})).toBeVisible();
 expect(historyRequests).toBe(1);
 await expect(page.getByRole('button',{name:'Load older submissions'})).toHaveCount(0);
 await expect(page.getByRole('heading',{name:'Strava-geddon',exact:true})).toBeVisible();
});
