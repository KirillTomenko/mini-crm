from typing import Optional
from pydantic import BaseModel, Field


# ---------- clients -----------------------------------------------------

class ClientCreate(BaseModel):
    name: str
    company: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: str = Field(default="active", pattern="^(active|archived)$")
    notes: Optional[str] = None


class ClientUpdate(BaseModel):
    name: Optional[str] = None
    company: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    status: Optional[str] = Field(default=None, pattern="^(active|archived)$")
    notes: Optional[str] = None


# ---------- deals --------------------------------------------------------

class DealCreate(BaseModel):
    client_id: Optional[int] = None
    title: str
    amount: float = 0
    status: str = Field(default="open", pattern="^(open|won|lost)$")
    close_date: Optional[str] = None
    notes: Optional[str] = None


class DealUpdate(BaseModel):
    client_id: Optional[int] = None
    title: Optional[str] = None
    amount: Optional[float] = None
    status: Optional[str] = Field(default=None, pattern="^(open|won|lost)$")
    close_date: Optional[str] = None
    notes: Optional[str] = None


# ---------- tasks --------------------------------------------------------

class TaskCreate(BaseModel):
    client_id: Optional[int] = None
    deal_id: Optional[int] = None
    title: str
    due_date: Optional[str] = None
    done: bool = False


class TaskUpdate(BaseModel):
    done: bool


# ---------- Google settings ----------------------------------------------

class GoogleSettings(BaseModel):
    oauth_client_secret_path: Optional[str] = None
    drive_folder_id: Optional[str] = None
