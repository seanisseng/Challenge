import {expect,test} from '@playwright/test';
import {installBoardFixture} from './board.fixture';

test('host can increase and reduce the live board without resetting the game',async({page})=>{
 const fixture=await installBoardFixture(page);let requests=0;
 await page.route('**/api/admin/sessions/design-session/board/size',async route=>{
  requests++;const body=route.request().postDataJSON();
  expect(body.expected_limit).toBe(fixture.state.session.active_task_limit);
  expect(body.expected_reset_version).toBe(0);
  const limit=body.active_task_limit as number;
  if(limit>fixture.state.board.length)fixture.state.board.push(...fixture.state.queue.splice(0,limit-fixture.state.board.length));
  else fixture.state.queue.unshift(...fixture.state.board.splice(limit));
  fixture.state.session.active_task_limit=limit;
  await route.fulfill({json:{ok:true}});fixture.push();
 });
 await page.goto('/admin');await page.getByRole('button',{name:'Board',exact:true}).click();
 await page.getByRole('button',{name:'Change board size',exact:true}).click();
 const dialog=page.getByRole('dialog',{name:'Change board size',exact:true});
 await dialog.getByLabel('Live challenge limit').fill('8');
 await dialog.getByLabel('Live challenge limit').press('Enter');
 await expect(dialog).not.toBeVisible();await expect(page.getByTestId('challenge-ticket')).toHaveCount(8);
 await expect(page.getByText('8 / 8 slots',{exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'Hide Board',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Change board size',exact:true}).click();
 await dialog.getByLabel('Live challenge limit').fill('4');
 await expect(dialog).toContainText('front of the queue');
 await dialog.getByRole('button',{name:'Apply board size',exact:true}).click();
 await expect(page.getByTestId('challenge-ticket')).toHaveCount(4);expect(requests).toBe(2);
 expect(fixture.state.session.status).toBe('active');expect(fixture.state.submissions).toHaveLength(1);
});

test('board size cancellation, validation and errors preserve the board',async({page})=>{
 await installBoardFixture(page);let requests=0;
 await page.route('**/api/admin/sessions/design-session/board/size',route=>{
  requests++;return route.fulfill({status:409,json:{detail:'The board size changed. Refresh and try again.'}});
 });
 await page.goto('/admin');await page.getByRole('button',{name:'Board',exact:true}).click();
 await page.getByRole('button',{name:'Change board size',exact:true}).click();
 const dialog=page.getByRole('dialog',{name:'Change board size',exact:true});
 await dialog.getByRole('button',{name:'Cancel',exact:true}).click();expect(requests).toBe(0);
 await page.getByRole('button',{name:'Change board size',exact:true}).click();
 await dialog.getByLabel('Live challenge limit').fill('25');
 await expect(dialog.getByRole('button',{name:'Apply board size',exact:true})).toBeDisabled();
 await dialog.getByLabel('Live challenge limit').fill('8');
 await dialog.getByRole('button',{name:'Apply board size',exact:true}).click();
 await expect(dialog.getByRole('alert')).toHaveText('The board size changed. Refresh and try again.');
 await expect(page.getByTestId('challenge-ticket')).toHaveCount(6);expect(requests).toBe(1);
});
