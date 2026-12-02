"""Admin endpoints. Everything except /login requires the admin token."""

from __future__ import annotations

import secrets
import asyncio
from urllib.parse import urlencode
from typing import Any
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile,Response,Query

from app import repo, snapshots
from app.config import get_settings
from app.deps import require_admin
from app.models import (
    AdminLoginRequest,
    AdminLoginResponse,
    BoardSizeRequest,
    ChallengeCreateRequest,
    ReviewRequest,
    ReorderQueueRequest,
    SessionCreateRequest,
    SessionResetRequest,
    SessionDeleteRequest,
)
from app.realtime import hub
from app.map_runtime import map_runtime

public_router = APIRouter(prefix="/api/admin", tags=["admin"])
router = APIRouter(
    prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)]
)


# --------------------------------------------------------------------------- #
# login
# --------------------------------------------------------------------------- #
@public_router.post("/login", response_model=AdminLoginResponse)
def login(payload: AdminLoginRequest) -> AdminLoginResponse:
    settings = get_settings()
    if not settings.admin_pin:
        raise HTTPException(
            status_code=503,
            detail="admin PIN is not configured; set ADMIN_PIN in backend/.env",
        )
    if not secrets.compare_digest(payload.pin, settings.admin_pin):
        raise HTTPException(status_code=401, detail="incorrect PIN")
    return AdminLoginResponse(token=settings.admin_token)


# --------------------------------------------------------------------------- #
# sessions
# --------------------------------------------------------------------------- #
@router.get("/sessions")
def list_sessions() -> list[dict[str, Any]]:
    return repo.list_sessions()


@router.post("/sessions")
def create_session(payload: SessionCreateRequest) -> dict[str, Any]:
    created = repo.create_session(
        payload.name, payload.team_count, payload.active_task_limit
    )
    session_id = created["session_id"]
    return {
        "session": repo.get_session(session_id),
        "teams": repo.list_teams(session_id),
    }


@router.get("/sessions/{session_id}/state",response_model=None)
def session_state(session_id: str,response:Response,efficient:bool=False,since:str|None=Query(default=None,max_length=300)):
    response.headers['Cache-Control']='private, no-store'
    if efficient:
        data=repo.read_game_snapshot(session_id=session_id,since=since)
        if data.get('unchanged'):return Response(status_code=304,headers={'Cache-Control':'private, no-store'})
        return snapshots.optimized_payload(data)
    return snapshots.admin_payload(session_id)


@router.delete("/sessions/{session_id}")
def delete_session(session_id: str, payload: SessionDeleteRequest, background: BackgroundTasks) -> dict[str, Any]:
    pending=repo.delete_session(session_id)
    background.add_task(hub.close_room, session_id)
    background.add_task(map_runtime.cancel, session_id)
    return {"ok": True,**({'media_cleanup_pending':True} if pending else {})}


@router.get('/sessions/{session_id}/submissions/history')
def submission_history(session_id:UUID,response:Response,before:UUID|None=None):
    response.headers['Cache-Control']='private, no-store'
    return repo.submission_history(str(session_id),before=str(before) if before else None)


@router.post("/sessions/{session_id}/reset")
def reset_session(session_id: str, payload: SessionResetRequest, background: BackgroundTasks) -> dict[str, Any]:
    repo.reset_session(session_id, payload.expected_version)
    background.add_task(map_runtime.cancel, session_id)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/start")
def start_session(session_id: str, background: BackgroundTasks) -> dict[str, Any]:
    repo.set_board_visibility(session_id, True)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/end")
def end_session(session_id: str, background: BackgroundTasks) -> dict[str, Any]:
    repo.get_session(session_id)
    repo.set_session_status(session_id, "ended")
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


# --------------------------------------------------------------------------- #
# content
# --------------------------------------------------------------------------- #
@router.post("/sessions/{session_id}/board/size")
def set_board_size(session_id: str, payload: BoardSizeRequest, background: BackgroundTasks) -> dict[str, Any]:
    repo.set_board_size(session_id, payload.active_task_limit, payload.expected_limit, payload.expected_reset_version)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/board/reveal")
def reveal_board(session_id: str, background: BackgroundTasks) -> dict[str, Any]:
    repo.set_board_visibility(session_id, True)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/board/hide")
def hide_board(session_id: str, background: BackgroundTasks) -> dict[str, Any]:
    repo.set_board_visibility(session_id, False)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/challenges/{challenge_id}/defer")
def defer_challenge(session_id: str, challenge_id: str, background: BackgroundTasks) -> dict[str, Any]:
    repo.defer_challenge(session_id, challenge_id)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/challenges/{challenge_id}/discard")
def discard_challenge(session_id: str, challenge_id: str, background: BackgroundTasks) -> dict[str, Any]:
    repo.discard_challenge(session_id, challenge_id)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/queue/reorder")
def reorder_queue(session_id: str, payload: ReorderQueueRequest, background: BackgroundTasks) -> dict[str, Any]:
    repo.reorder_queue(session_id, [str(i) for i in payload.challenge_ids], [str(i) for i in payload.expected_ids])
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}


@router.post("/sessions/{session_id}/challenges")
def add_challenge(
    session_id: str, payload: ChallengeCreateRequest, background: BackgroundTasks
) -> dict[str, Any]:
    repo.get_session(session_id)
    challenge = repo.create_challenge(
        session_id,
        payload.title,
        payload.location_area,
        payload.completion_condition,
        payload.clue_tier,
        payload.sort_order,
    )
    # If the board has room, the new challenge should go live immediately
    # rather than waiting for the next claim to trigger a refill.
    repo.refill_board(session_id)
    background.add_task(hub.broadcast, session_id)
    return challenge


@router.post("/sessions/{session_id}/challenges/{challenge_id}/image")
async def upload_challenge_image(
    session_id: str,
    challenge_id: str,
    background: BackgroundTasks,
    file: UploadFile = File(...),
) -> dict[str, Any]:
    challenge = await asyncio.to_thread(repo.get_challenge, challenge_id)
    if challenge["session_id"] != session_id:
        raise HTTPException(status_code=404, detail="challenge not found")
    content_type = (file.content_type or "").lower()
    if content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(status_code=415, detail="reference photos must be JPEG, PNG or WebP")
    limit = min(get_settings().max_upload_bytes, 10 * 1024 * 1024)
    data = await file.read(limit + 1)
    if not data:
        raise HTTPException(status_code=400, detail="empty file")
    if len(data) > limit:
        raise HTTPException(status_code=413, detail=f"reference photo exceeds the {limit}-byte limit")
    path = await asyncio.to_thread(
        repo.upload_challenge_image, session_id, file.filename or "reference.jpg", data, content_type
    )
    await asyncio.to_thread(repo.set_challenge_image, challenge_id, path)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True, "image_url": repo.public_asset_url(path)}


@router.get("/sessions/{session_id}/clues")
def list_clues(session_id: str) -> list[dict[str, Any]]:
    repo.get_session(session_id)
    return repo.list_clues()


# --------------------------------------------------------------------------- #
# review
# --------------------------------------------------------------------------- #
@router.post("/submissions/{submission_id}/approve")
def approve(
    submission_id: str, payload: ReviewRequest, background: BackgroundTasks
) -> dict[str, Any]:
    session_id = repo.review_submission(submission_id, 'approved', payload.note)
    background.add_task(hub.broadcast_game, session_id)
    return {"ok": True}


@router.post("/submissions/{submission_id}/reject")
def reject(
    submission_id: str, payload: ReviewRequest, background: BackgroundTasks
) -> dict[str, Any]:
    session_id = repo.review_submission(submission_id, 'rejected', payload.note)
    background.add_task(hub.broadcast_game, session_id)
    return {"ok": True}


@router.get("/submissions/{submission_id}/photo")
def photo(submission_id: str) -> dict[str, Any]:
    submission = repo.submission(submission_id)
    attachments=submission.get('attachments') or ([{'path':submission['photo_path'],'name':'Submission photo','content_type':'image/jpeg','size':0}] if submission.get('photo_path') else [])
    media=[]
    for item in attachments:
        url=repo.signed_url(item['path'])
        name=(item.get('name') or 'attachment').replace('\\','/').split('/')[-1]
        download_url=(url+('&' if '?' in url else '?')+urlencode({'download':name})) if url else None
        media.append({**item,'url':url,'download_url':download_url})
    return {'url':media[0]['url'] if media else None,'attachments':media,'text':submission.get('proof_text') or ''}


# --------------------------------------------------------------------------- #
# members
# --------------------------------------------------------------------------- #
@router.delete("/members/{member_id}")
def remove_member(member_id: str, background: BackgroundTasks) -> dict[str, Any]:
    session_id = repo.member_session_id(member_id)
    if session_id is None:
        raise HTTPException(status_code=404, detail="member not found")
    repo.delete_member(member_id)
    background.add_task(hub.broadcast, session_id)
    return {"ok": True}
