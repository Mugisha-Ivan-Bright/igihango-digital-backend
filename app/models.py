import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Float, DateTime, Boolean,
    Enum, ForeignKey, Text
)
from sqlalchemy.orm import relationship
from .database import Base


# ─── Enums ────────────────────────────────────────────────────────────────────

class UserRole(str, enum.Enum):
    MAYOR = "MAYOR"
    EXEC_SEC = "EXEC_SEC"


class ImihigoCategory(str, enum.Enum):
    HEALTH = "HEALTH"
    EDUCATION = "EDUCATION"
    INFRASTRUCTURE = "INFRASTRUCTURE"
    AGRICULTURE = "AGRICULTURE"
    ENVIRONMENT = "ENVIRONMENT"
    SOCIAL = "SOCIAL"


class ImihigoStatus(str, enum.Enum):
    ON_TRACK = "ON_TRACK"
    DELAYED = "DELAYED"
    COMPLETED = "COMPLETED"
    RED_FLAG = "RED_FLAG"


class TaskStatus(str, enum.Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    VERIFIED = "VERIFIED"


class TaskPriority(str, enum.Enum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class FileType(str, enum.Enum):
    PHOTO = "PHOTO"
    VIDEO = "VIDEO"
    DOCUMENT = "DOCUMENT"


class MessageType(str, enum.Enum):
    TEXT = "TEXT"
    VOICE = "VOICE"


# ─── Models ───────────────────────────────────────────────────────────────────

class Sector(Base):
    __tablename__ = "sectors"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    district = Column(String(100), nullable=False)
    province = Column(String(100), nullable=False)
    population = Column(Integer, default=0)
    area_km2 = Column(Float, default=0.0)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    users = relationship("User", back_populates="sector", foreign_keys="User.sector_id")
    imihigo = relationship("Imihigo", back_populates="sector")
    tasks = relationship("Task", back_populates="sector")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    national_id = Column(String(50), unique=True, nullable=False, index=True)
    full_name = Column(String(150), nullable=False)
    role = Column(Enum(UserRole), nullable=False)
    sector_id = Column(Integer, ForeignKey("sectors.id"), nullable=True)  # null for Mayor
    password_hash = Column(String(255), nullable=False)
    biometric_token = Column(String(500), nullable=True)  # stored on device, token here
    avatar_url = Column(String(500), nullable=True)
    phone = Column(String(20), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    sector = relationship("Sector", back_populates="users", foreign_keys=[sector_id])
    assigned_tasks = relationship("Task", back_populates="assigned_user", foreign_keys="Task.assigned_to")
    sent_messages = relationship("Message", back_populates="sender", foreign_keys="Message.sender_id")
    received_messages = relationship("Message", back_populates="receiver", foreign_keys="Message.receiver_id")
    notifications = relationship("Notification", back_populates="user")
    uploaded_evidence = relationship("Evidence", back_populates="uploader", foreign_keys="Evidence.uploaded_by")


class Imihigo(Base):
    __tablename__ = "imihigo"

    id = Column(Integer, primary_key=True, index=True)
    sector_id = Column(Integer, ForeignKey("sectors.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    category = Column(Enum(ImihigoCategory), nullable=False)
    target_value = Column(Float, nullable=False)
    current_value = Column(Float, default=0.0)
    unit = Column(String(50), default="%")
    deadline = Column(DateTime, nullable=False)
    status = Column(Enum(ImihigoStatus), default=ImihigoStatus.ON_TRACK)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    sector = relationship("Sector", back_populates="imihigo")
    tasks = relationship("Task", back_populates="imihigo")

    @property
    def progress(self) -> float:
        if self.target_value == 0:
            return 0.0
        return min(round(self.current_value / self.target_value, 4), 1.0)


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    imihigo_id = Column(Integer, ForeignKey("imihigo.id"), nullable=True)
    sector_id = Column(Integer, ForeignKey("sectors.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    assigned_to = Column(Integer, ForeignKey("users.id"), nullable=True)
    status = Column(Enum(TaskStatus), default=TaskStatus.PENDING)
    priority = Column(Enum(TaskPriority), default=TaskPriority.MEDIUM)
    due_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    sector = relationship("Sector", back_populates="tasks")
    imihigo = relationship("Imihigo", back_populates="tasks")
    assigned_user = relationship("User", back_populates="assigned_tasks", foreign_keys=[assigned_to])
    evidence = relationship("Evidence", back_populates="task")


class Evidence(Base):
    __tablename__ = "evidence"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id"), nullable=False)
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    file_url = Column(String(500), nullable=False)
    file_type = Column(Enum(FileType), nullable=False)
    verified_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    verified_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    task = relationship("Task", back_populates="evidence")
    uploader = relationship("User", back_populates="uploaded_evidence", foreign_keys=[uploaded_by])


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    receiver_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    content = Column(Text, nullable=True)           # text content (null for voice)
    voice_url = Column(String(500), nullable=True)  # file path for voice notes
    duration_secs = Column(Integer, nullable=True)  # voice note duration
    message_type = Column(Enum(MessageType), default=MessageType.TEXT)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    sender = relationship("User", back_populates="sent_messages", foreign_keys=[sender_id])
    receiver = relationship("User", back_populates="received_messages", foreign_keys=[receiver_id])


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    notif_type = Column(String(50), default="INFO")  # INFO, WARNING, SUCCESS, SYSTEM
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="notifications")
