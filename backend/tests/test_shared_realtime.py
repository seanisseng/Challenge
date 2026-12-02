import asyncio
import pytest
from app import realtime


class Bus:
    def __init__(self):self.events=[]
    async def publish(self,event):self.events.append(event)
    def watch(self):pass


@pytest.mark.asyncio
async def test_mutation_publishes_even_without_local_players():
    hub=realtime.Hub(); hub.bus=Bus()
    await hub.broadcast_game('room')
    assert hub.bus.events==[{'kind':'game','session_id':'room'}]


@pytest.mark.asyncio
async def test_remote_event_refreshes_local_room_without_republishing(monkeypatch):
    hub=realtime.Hub(); hub.bus=Bus(); refreshed=[]
    async def refresh(session_id):refreshed.append(session_id)
    monkeypatch.setattr(hub,'_broadcast_room',refresh)
    await hub.remote_event({'kind':'room','session_id':'room'})
    assert refreshed==['room'] and hub.bus.events==[]


@pytest.mark.asyncio
async def test_relay_discards_own_events():
    from app.shared_realtime import SharedRealtime
    received=[]
    async def handler(event):received.append(event)
    bus=SharedRealtime(handler)
    bus.receive({'payload':{'origin':bus.origin,'kind':'room','session_id':'s'}})
    assert bus.queue.empty()
    bus.receive({'payload':{'origin':'other','kind':'room','session_id':'s'}})
    assert (await bus.queue.get())['session_id']=='s'


@pytest.mark.asyncio
async def test_two_instances_deliver_to_remote_players_without_an_echo(monkeypatch):
    from app import snapshots
    a,b=realtime.Hub(),realtime.Hub()
    class Bridge:
        async def publish(self,event):await b.remote_event(event)
    class Socket:
        def __init__(self):self.sent=[]
        async def send_json(self,data):self.sent.append(data)
    a.bus=Bridge();b.bus=Bus();socket=Socket()
    await b.register(realtime.Subscriber(ws=socket,session_id='s',kind='team',member={'team':{'id':'t'}}))
    monkeypatch.setattr(snapshots,'game_data',lambda _: {})
    monkeypatch.setattr(snapshots,'team_game_update',lambda team,data: {'kind':'team_update','team_id':team})
    await a.broadcast_game('s')
    assert socket.sent==[{'kind':'team_update','team_id':'t'}]
    assert b.bus.events==[]


@pytest.mark.asyncio
async def test_queue_overflow_requests_reconciliation_instead_of_growing_memory():
    from app.shared_realtime import SharedRealtime
    bus=SharedRealtime(None)
    for _ in range(257):bus.receive({'payload':{'origin':'remote','kind':'room','session_id':'s'}})
    assert bus.queue.qsize()==1 and await bus.queue.get()=={'kind':'reconcile'}


@pytest.mark.asyncio
async def test_unchanged_room_reconciliation_skips_fanout(monkeypatch):
    from app import snapshots
    hub=realtime.Hub()
    class Socket:
        async def send_json(self,_):raise AssertionError('unchanged data must not be resent')
    await hub.register(realtime.Subscriber(ws=Socket(),session_id='s',kind='admin'))
    hub._room_tags['s']='revision'
    reads=[]
    def read(sid,since=None):reads.append((sid,since));return {'unchanged':True,'_etag':'revision'}
    monkeypatch.setattr(snapshots,'room_data',read)
    await hub._broadcast_room('s')
    assert reads==[('s','revision')]


@pytest.mark.asyncio
async def test_reset_clears_a_previous_games_socket_tracking_grant(monkeypatch):
    from app import snapshots
    import time
    hub=realtime.Hub()
    class Socket:
        def __init__(self):self.sent=[]
        async def send_json(self,data):self.sent.append(data)
    socket=Socket()
    sub=realtime.Subscriber(ws=socket,session_id='s',kind='team',member={'team':{'id':'t'}},location_until=time.time()+120)
    await hub.register(sub)
    monkeypatch.setattr(snapshots,'room_data',lambda _: {'core':{'session':{'id':'s','reset_version':1}}})
    monkeypatch.setattr(snapshots,'team_payload',lambda member,room,location_until:{'can_track':location_until>time.time()})
    await hub._broadcast_room('s')
    assert sub.location_until==0 and socket.sent==[{'can_track':False}]
