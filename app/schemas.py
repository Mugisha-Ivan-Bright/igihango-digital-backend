from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel
from .models import UserRole, ImihigoCategory, ImihigoStatus, TaskStatus, TaskPriority, FileType, MessageType


# ─── Auth ─────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    national_id: str
    password: str


class BiometricRegisterRequest(BaseModel):
    biometric_token: str


class BiometricLoginRequest(BaseModel):
    national_id: str
    biometric_token: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: "UserOut"


# ─── User ─────────────────────────────────────────────────────────────────────

class UserOut(BaseModel):
    id: int
    national_id: str
    full_name: str
    role: UserRole
    sector_id: Optional[int]
    sector_name: Optional[str] = None
    phone: Optional[str]
    avatar_url: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True


TokenResponse.model_rebuild()


# ─── Sector ───────────────────────────────────────────────────────────────────

class SectorOut(BaseModel):
    id: int
    name: str
    district: str
    province: str
    population: int
    area_km2: float
    exec_secretary: Optional[UserOut] = None
    imihigo_count: int = 0
    average_progress: float = 0.0

    class Config:
        from_attributes = True


# ─── Imihigo ──────────────────────────────────────────────────────────────────

class ImihigoOut(BaseModel):
    id: int
    sector_id: int
    sector_name: Optional[str] = None
    title: str
    description: Optional[str]
    category: ImihigoCategory
    target_value: float
    current_value: float
    unit: str
    deadline: datetime
    status: ImihigoStatus
    progress: float
    created_at: datetime

    class Config:
        from_attributes = True


class ImihigoCreate(BaseModel):
    sector_id: int
    title: str
    description: Optional[str] = None
    category: ImihigoCategory
    target_value: float
    current_value: float = 0.0
    unit: str = "%"
    deadline: datetime
    status: ImihigoStatus = ImihigoStatus.ON_TRACK


class ImihigoUpdate(BaseModel):
    current_value: Optional[float] = None
    status: Optional[ImihigoStatus] = None
    title: Optional[str] = None
    description: Optional[str] = None


# ─── Task ─────────────────────────────────────────────────────────────────────

class TaskOut(BaseModel):
    id: int
    imihigo_id: Optional[int]
    sector_id: int
    title: str
    description: Optional[str]
    assigned_to: Optional[int]
    assigned_name: Optional[str] = None
    status: TaskStatus
    priority: TaskPriority
    due_date: Optional[datetime]
    evidence_count: int = 0
    created_at: datetime

    class Config:
        from_attributes = True


class TaskCreate(BaseModel):
    imihigo_id: Optional[int] = None
    sector_id: int
    title: str
    description: Optional[str] = None
    assigned_to: Optional[int] = None
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    due_date: Optional[datetime] = None


class TaskStatusUpdate(BaseModel):
    status: TaskStatus


# ─── Evidence ─────────────────────────────────────────────────────────────────

class EvidenceOut(BaseModel):
    id: int
    task_id: int
    uploaded_by: int
    uploader_name: Optional[str] = None
    title: str
    description: Optional[str]
    file_url: str
    file_type: FileType
    verified_by: Optional[int]
    verified_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Message ──────────────────────────────────────────────────────────────────

class MessageOut(BaseModel):
    id: int
    sender_id: int
    sender_name: str
    sender_role: UserRole
    receiver_id: int
    content: Optional[str]
    voice_url: Optional[str]
    duration_secs: Optional[int]
    message_type: MessageType
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    receiver_id: int
    content: Optional[str] = None
    message_type: MessageType = MessageType.TEXT


class ConversationOut(BaseModel):
    partner: UserOut
    last_message: Optional[MessageOut]
    unread_count: int


# ─── Notification ─────────────────────────────────────────────────────────────

class NotificationOut(BaseModel):
    id: int
    title: str
    body: str
    notif_type: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ─── Analytics ────────────────────────────────────────────────────────────────

class DistrictStats(BaseModel):
    total_sectors: int
    average_progress: float
    total_imihigo: int
    total_tasks: int
    completed_tasks: int
    red_flags: int
    on_track: int
    delayed: int
