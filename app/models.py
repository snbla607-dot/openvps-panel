from datetime import datetime, timezone
from typing import Optional
from sqlmodel import SQLModel, Field

def now():
    return datetime.now(timezone.utc)

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(index=True, unique=True)
    password_hash: str
    role: str = "customer"
    is_active: bool = True
    created_at: datetime = Field(default_factory=now)

class Node(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    address: str
    agent_port: int = 9090
    token_hash: str
    token: str
    virtualization: str = "both"
    enabled: bool = True
    created_at: datetime = Field(default_factory=now)

class Plan(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    kind: str = "free"   # free | paid
    virtualization: str = "both" # lxc | kvm | both
    vcpu: int = 1
    memory_mb: int = 1024
    disk_gb: int = 10
    price_monthly: float = 0
    enabled: bool = True

class VPS(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    owner_id: int = Field(index=True)
    node_id: int
    plan_id: int
    name: str
    hostname: str
    virtualization: str
    guest_id: str
    status: str = "provisioning"
    created_at: datetime = Field(default_factory=now)
    expires_at: Optional[datetime] = None

class Order(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int
    plan_id: int
    status: str = "pending"
    created_at: datetime = Field(default_factory=now)

class Audit(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    actor_id: int
    action: str
    detail: str = ""
    created_at: datetime = Field(default_factory=now)


class Setting(SQLModel, table=True):
    key: str = Field(primary_key=True)
    value: str = ""
    updated_at: datetime = Field(default_factory=now)
