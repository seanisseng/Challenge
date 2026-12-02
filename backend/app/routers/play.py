"""Player-facing endpoints. Identity comes from the X-Team-Token header."""

from __future__ import annotations

import asyncio
import mimetypes
from pathlib import Path
from uuid import UUID
from tempfile import TemporaryDirectory
from app.video import copy_limited,prepare_video
from typing import Any, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile,Request,Response,Query

from app import repo, snapshots
from app.config import get_settings
from app.deps import current_member
from app.models import JoinRequest
from app.realtime import hub

router = APIRouter(prefix="/api", tags=["play"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/gif", "image/heic", "image/heif", "video/mp4", "video/webm", "video/quicktime"}
# Leave room for message and multipart headers under Vercel's 4.5 MB limit.
MAX_SUBMISSION_BYTES = 4 * 1024 * 1024


@router.post("/join")
def join(payload: JoinRequest,view:Literal['full','board']='full') -> dict[str, Any]:
    """Join or rejoin shared team access using only the team code."""
    joined = repo.join_team(payload.code)
    token = str(joined["member_token"])

    member = repo.member_by_token(token)
    if member is None:
        raise HTTPException(status_code=500, detail="joined but could not load team")

    return {"token": token, "state": snapshots.team_board_payload(member) if view=='board' else snapshots.team_payload(member)}


def state_member(request:Request,efficient:bool=False):
    return None if efficient else current_member(request.headers.get('X-Team-Token'))


@router.get("/state",response_model=None)
def state(request:Request,response:Response,member=Depends(state_member),view:Literal['full','board']='full',
          efficient:bool=False,since:str|None=Query(default=None,max_length=300)):
    """The full snapshot this device needs to render the game."""
    response.headers['Cache-Control']='private, no-store'
    if efficient:
        data=repo.read_game_snapshot(token=request.headers.get('X-Team-Token'),since=since,
            device=request.headers.get('X-Location-Device'),lease=request.headers.get('X-Location-Lease'))
        if data.get('unchanged'):return Response(status_code=304,headers={'Cache-Control':'private, no-store'})
        return snapshots.optimized_payload(data)
    if view=='board':return snapshots.team_board_payload(member)
    repo.touch_member(member["id"])
    until=repo.location_access_until(member['team']['id'],request.headers.get('X-Location-Device'),request.headers.get('X-Location-Lease'))
    return snapshots.team_payload(member,location_until=until)


@router.post("/submissions")
async def submit_proof(
    request: Request,
    background: BackgroundTasks,
    challenge_id: str = Form(...),
    files: list[UploadFile] | None = File(None),
    file: UploadFile | None = File(None),
    text: str = Form('',max_length=4000),
    member: dict[str, Any] = Depends(current_member),
) -> dict[str, Any]:
    """Validate the complete draft, then upload its media and create one proof."""
    settings=get_settings()
    uploads=[*(files or []),*([file] if file else [])]
    message=text.strip()
    if not uploads and not message:
        raise HTTPException(status_code=400,detail='Add an image, a video, or a message before submitting.')
    if len(uploads)>10:
        raise HTTPException(status_code=400,detail='Attach at most 10 files per submission.')
    session_id=member['session']['id'];team_id=member['team']['id']
    await asyncio.to_thread(repo.require_submission_open,session_id,team_id,challenge_id)
    paths=[];attachments=[];registering=False
    with TemporaryDirectory(prefix='challenge-proof-') as directory:
        root=Path(directory);prepared=[];total=0
        for index,item in enumerate(uploads):
            name=(item.filename or 'attachment').replace('\\','/').split('/')[-1][:255]
            content_type=(item.content_type or '').lower()
            if not content_type or content_type=='application/octet-stream':content_type=mimetypes.guess_type(name)[0] or ''
            if content_type not in ALLOWED_TYPES:raise HTTPException(status_code=415,detail='Attach supported images or MP4, WebM, or MOV videos.')
            video=content_type.startswith('video/')
            source=root/f'{index}.source'
            remaining=MAX_SUBMISSION_BYTES-total
            limit=remaining if video else min(remaining,settings.max_upload_bytes)
            try:
                size=await asyncio.to_thread(copy_limited,item.file,source,limit)
            except HTTPException as error:
                if error.status_code==413:
                    raise HTTPException(413,'Attachments must total 4 MiB or less. Resize images or trim/compress videos before submitting.') from error
                raise
            total+=size
            prepared.append((name,source,content_type,video))
        # Validate/prepare every file before anything is uploaded to Storage.
        processed=[]
        for index,(name,source,content_type,video) in enumerate(prepared):
            if await request.is_disconnected():raise HTTPException(499,'Upload cancelled.')
            duration=None
            if video:
                output=root/f'{index}.mp4'
                duration=await asyncio.to_thread(prepare_video,source,output,content_type)
                source=output;content_type='video/mp4';name=name.rsplit('.',1)[0]+'.mp4'
            processed.append((name,source,content_type,duration))
        try:
            for name,source,content_type,duration in processed:
                if await request.is_disconnected():raise HTTPException(499,'Upload cancelled.')
                with source.open('rb') as stream:
                    path=await asyncio.to_thread(repo.upload_proof,session_id,team_id,name,stream,content_type)
                paths.append(path)
                attachment={'path':path,'name':name,'content_type':content_type,'size':source.stat().st_size}
                if duration is not None:attachment['duration_seconds']=duration
                attachments.append(attachment)
            registering=True
            if await request.is_disconnected():raise HTTPException(499,'Upload cancelled.')
            submission_id=await asyncio.to_thread(repo.submit_evidence,team_id,member['id'],challenge_id,attachments,message)
        except Exception as error:
            # An uncertain database response may already have committed. Keep
            # its media rather than deleting files referenced by a valid proof.
            if paths and (not registering or isinstance(error,HTTPException) and error.status_code<500):
                await asyncio.to_thread(repo.remove_proof_files,paths)
            raise
    background.add_task(hub.broadcast_game,session_id)
    return {'ok':True,'submission_id':submission_id,'photo_path':paths[0] if paths else None}


@router.get("/clues")
def clues(member: dict[str, Any] = Depends(current_member)) -> list[dict[str, Any]]:
    """Only this team's unlocked clues."""
    return repo.team_clues(member["team"]["id"])


@router.get('/submissions/history')
def submission_history(response:Response,before:UUID|None=None,member=Depends(current_member)):
    response.headers['Cache-Control']='private, no-store'
    data=repo.submission_history(member['session']['id'],member['team']['id'],str(before) if before else None)
    data['items']=[{k:v for k,v in row.items() if k not in ('session_id','team_id','teams','team_members','challenges')} for row in data['items']]
    return data


@router.patch("/team")
def rename_team(member: dict[str, Any] = Depends(current_member)) -> None:
    # Keep a clear rejection for old clients with the former rename menu.
    raise HTTPException(status_code=403, detail='Players cannot change team names.')
