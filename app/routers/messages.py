import os
import uuid
import json
from typing import List, Dict
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect, UploadFile, File, Form
from sqlalchemy.orm import Session
from .. import models, schemas
from ..auth import get_current_user, decode_token
from ..database import get_db, SessionLocal
from ..config import settings
import aiofiles

router = APIRouter(prefix="/messages", tags=["Messages"])

# ─── In-memory WebSocket connection manager ───────────────────────────────────

class ConnectionManager:
    def __init__(self):
        # Maps user_id -> WebSocket
        self.active_connections: Dict[int, WebSocket] = {}

    async def connect(self, user_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket

    def disconnect(self, user_id: int):
        self.active_connections.pop(user_id, None)

    async def send_to_user(self, user_id: int, data: dict):
        ws = self.active_connections.get(user_id)
        if ws:
            try:
                await ws.send_json(data)
            except Exception:
                self.disconnect(user_id)


manager = ConnectionManager()


# ─── WebSocket endpoint ───────────────────────────────────────────────────────

@router.websocket("/ws/{token}")
async def websocket_endpoint(websocket: WebSocket, token: str):
    """
    Connect with: ws://host:8000/messages/ws/<jwt_token>
    Client sends JSON: { "receiver_id": int, "content": "text", "message_type": "TEXT" }
    """
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
    except Exception:
        await websocket.close(code=1008)
        return

    await manager.connect(user_id, websocket)
    db = SessionLocal()

    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            receiver_id = data.get("receiver_id")
            content = data.get("content", "")
            msg_type = data.get("message_type", "TEXT")

            msg = models.Message(
                sender_id=user_id,
                receiver_id=receiver_id,
                content=content,
                message_type=models.MessageType(msg_type),
            )
            db.add(msg)
            db.commit()
            db.refresh(msg)

            sender = db.query(models.User).filter(models.User.id == user_id).first()

            payload_out = {
                "id": msg.id,
                "sender_id": msg.sender_id,
                "sender_name": sender.full_name if sender else "",
                "sender_role": sender.role.value if sender else "",
                "receiver_id": msg.receiver_id,
                "content": msg.content,
                "voice_url": msg.voice_url,
                "duration_secs": msg.duration_secs,
                "message_type": msg.message_type.value,
                "is_read": msg.is_read,
                "created_at": msg.created_at.isoformat(),
            }

            # Deliver to receiver if online
            await manager.send_to_user(receiver_id, payload_out)
            # Echo back to sender
            await manager.send_to_user(user_id, payload_out)

    except WebSocketDisconnect:
        manager.disconnect(user_id)
    finally:
        db.close()


# ─── REST endpoints ───────────────────────────────────────────────────────────

@router.get("/conversations", response_model=List[schemas.ConversationOut])
def list_conversations(
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Mayor: shows all Exec Secretaries they've communicated with.
    Exec Sec: shows only the Mayor.
    """
    if current_user.role == models.UserRole.MAYOR:
        # All exec secs
        partners = db.query(models.User).filter(
            models.User.role == models.UserRole.EXEC_SEC,
            models.User.is_active == True,
        ).all()
    else:
        # Only the Mayor
        partners = db.query(models.User).filter(
            models.User.role == models.UserRole.MAYOR,
            models.User.is_active == True,
        ).all()

    result = []
    for partner in partners:
        last_msg = (
            db.query(models.Message)
            .filter(
                (
                    (models.Message.sender_id == current_user.id) &
                    (models.Message.receiver_id == partner.id)
                ) |
                (
                    (models.Message.sender_id == partner.id) &
                    (models.Message.receiver_id == current_user.id)
                )
            )
            .order_by(models.Message.created_at.desc())
            .first()
        )

        unread = db.query(models.Message).filter(
            models.Message.sender_id == partner.id,
            models.Message.receiver_id == current_user.id,
            models.Message.is_read == False,
        ).count()

        result.append(schemas.ConversationOut(
            partner=schemas.UserOut(
                id=partner.id,
                national_id=partner.national_id,
                full_name=partner.full_name,
                role=partner.role,
                sector_id=partner.sector_id,
                sector_name=partner.sector.name if partner.sector else None,
                phone=partner.phone,
                avatar_url=partner.avatar_url,
                is_active=partner.is_active,
            ),
            last_message=_build_message_out(last_msg, db) if last_msg else None,
            unread_count=unread,
        ))

    return result


@router.get("/{partner_id}", response_model=List[schemas.MessageOut])
def get_thread(
    partner_id: int,
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    messages = (
        db.query(models.Message)
        .filter(
            (
                (models.Message.sender_id == current_user.id) &
                (models.Message.receiver_id == partner_id)
            ) |
            (
                (models.Message.sender_id == partner_id) &
                (models.Message.receiver_id == current_user.id)
            )
        )
        .order_by(models.Message.created_at.asc())
        .all()
    )

    # Mark as read
    for m in messages:
        if m.receiver_id == current_user.id and not m.is_read:
            m.is_read = True
    db.commit()

    return [_build_message_out(m, db) for m in messages]


@router.post("/voice", response_model=schemas.MessageOut, status_code=201)
async def send_voice_note(
    receiver_id: int = Form(...),
    duration_secs: int = Form(0),
    file: UploadFile = File(...),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a voice note and save as a message."""
    ext = file.filename.split(".")[-1] if file.filename else "m4a"
    filename = f"{uuid.uuid4().hex}.{ext}"
    save_dir = os.path.join(settings.UPLOAD_DIR, "voice")
    os.makedirs(save_dir, exist_ok=True)
    file_path = os.path.join(save_dir, filename)

    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    msg = models.Message(
        sender_id=current_user.id,
        receiver_id=receiver_id,
        voice_url=f"/uploads/voice/{filename}",
        duration_secs=duration_secs,
        message_type=models.MessageType.VOICE,
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)

    msg_out = _build_message_out(msg, db)

    # Notify receiver via WebSocket if online
    await manager.send_to_user(receiver_id, {
        **msg_out.model_dump(),
        "created_at": msg_out.created_at.isoformat(),
        "sender_role": msg_out.sender_role.value,
        "message_type": msg_out.message_type.value,
    })

    return msg_out


def _build_message_out(m: models.Message, db: Session) -> schemas.MessageOut:
    sender = db.query(models.User).filter(models.User.id == m.sender_id).first()
    return schemas.MessageOut(
        id=m.id,
        sender_id=m.sender_id,
        sender_name=sender.full_name if sender else "Unknown",
        sender_role=sender.role if sender else models.UserRole.EXEC_SEC,
        receiver_id=m.receiver_id,
        content=m.content,
        voice_url=m.voice_url,
        duration_secs=m.duration_secs,
        message_type=m.message_type,
        is_read=m.is_read,
        created_at=m.created_at,
    )
