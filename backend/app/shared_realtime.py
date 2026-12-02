"""Private, server-only Supabase Broadcast relay between API instances.

No browser receives a service key or subscribes to this channel. Per-device
privacy remains enforced by Hub before messages reach player sockets.
"""
import asyncio
import contextlib
import logging
from uuid import uuid4

import httpx
from supabase import acreate_client
from app.config import get_settings

log=logging.getLogger(__name__)
TOPIC='challenge:backend-events'


class SharedRealtime:
    def __init__(self,handler):
        self.handler=handler
        self.origin=str(uuid4())
        self.queue=asyncio.Queue(maxsize=256)
        self.task=None
        self.worker=None
        self.client=None
        self.http=None

    async def start(self):
        settings=get_settings()
        if not settings.supabase_url or not settings.service_key:return
        self.http=httpx.AsyncClient(timeout=5)
        self.worker=asyncio.create_task(self.deliver())

    def watch(self):
        if self.http and not self.task:
            self.task=asyncio.create_task(self.listen())

    def receive(self,message):
        event=message.get('payload',{})
        if event.get('origin')==self.origin:return
        if event.get('kind') not in ('room','game','map','close'):return
        if not isinstance(event.get('session_id'),str):return
        if self.queue.full():
            # Coalesce an overflow to a full reconciliation of local rooms.
            while not self.queue.empty():self.queue.get_nowait()
            self.queue.put_nowait({'kind':'reconcile'})
        else:self.queue.put_nowait(event)

    async def deliver(self):
        while True:
            event=await self.queue.get()
            try:await self.handler(event)
            except Exception:log.warning('Shared realtime event deferred; periodic reconciliation remains enabled')

    async def listen(self):
        settings=get_settings()
        while True:
            changed=asyncio.Event()
            try:
                self.client=await acreate_client(settings.supabase_url,settings.service_key)
                def status(state,error):
                    value=str(getattr(state,'value',state)).lower()
                    if value in ('channel_error','timed_out','closed'):changed.set()
                    elif value=='subscribed':
                        if not self.queue.full():self.queue.put_nowait({'kind':'reconcile'})
                channel=self.client.channel(TOPIC,params={'config':{'private':True}})
                channel.on_broadcast('change',self.receive)
                await channel.subscribe(status)
                # SDK reconnects sockets; on a channel error create a fresh
                # subscription and request a snapshot to cover missed events.
                await changed.wait()
            except asyncio.CancelledError:raise
            except Exception:log.warning('Shared realtime reconnecting')
            finally:
                if self.client:
                    await self.client.realtime.close()
                    await self.client.postgrest.aclose()
                    self.client=None
            await asyncio.sleep(5)

    async def publish(self,event):
        if not self.http:return
        settings=get_settings()
        try:
            result=await self.http.post(settings.supabase_url+'/realtime/v1/api/broadcast',
                headers={'apikey':settings.service_key,'Authorization':'Bearer '+settings.service_key},
                json={'messages':[{'topic':TOPIC,'event':'change','private':True,
                                   'payload':{**event,'origin':self.origin}}]})
            result.raise_for_status()
        except Exception:log.warning('Shared realtime publish deferred; periodic reconciliation remains enabled')

    async def close(self):
        for task in (self.task,self.worker):
            if task:task.cancel()
        for task in (self.task,self.worker):
            if task:
                with contextlib.suppress(asyncio.CancelledError):await task
        if self.http:await self.http.aclose()
        self.http=self.task=self.worker=None
