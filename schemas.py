from datetime import datetime
from enum import Enum
from typing import List, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
    model_validator,
)


# ==================================================
# 1. ENUMS
# ==================================================

class TicketCategory(str, Enum):
    Technical = "Technical"
    Billing = "Billing"
    General = "General"


class TicketPriority(str, Enum):
    Low = "Low"
    Medium = "Medium"
    High = "High"


class TicketStatus(str, Enum):
    Open = "Open"
    InProgress = "In Progress"
    Resolved = "Resolved"
    Closed = "Closed"


# ==================================================
# 2. USER REGISTRATION SCHEMA
# ==================================================

class UserRegister(BaseModel):

    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )

    email: EmailStr

    password: str = Field(
        ...,
        min_length=8,
        max_length=72,
    )

    model_config = ConfigDict(extra="forbid")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Name cannot be empty")

        return value


# ==================================================
# 3. USER LOGIN SCHEMA
# ==================================================

class UserLogin(BaseModel):

    email: EmailStr
    password: str

    model_config = ConfigDict(extra="forbid")


# ==================================================
# 4. USER RESPONSE SCHEMA
# ==================================================

class UserResponse(BaseModel):

    id: int
    name: str
    email: EmailStr
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


# ==================================================
# 5. TICKET CREATE SCHEMA
# ==================================================

class TicketCreate(BaseModel):

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )

    description: str = Field(
        ...,
        min_length=1,
    )

    category: TicketCategory
    priority: TicketPriority

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description")
    @classmethod
    def validate_text(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value


# ==================================================
# 6. TICKET PUT SCHEMA
# ==================================================

class TicketUpdate(BaseModel):

    title: str = Field(
        ...,
        min_length=1,
        max_length=200,
    )

    description: str = Field(
        ...,
        min_length=1,
    )

    category: TicketCategory
    priority: TicketPriority

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description")
    @classmethod
    def validate_text(cls, value):

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value


# ==================================================
# 7. TICKET PATCH SCHEMA
# ==================================================

class TicketPatch(BaseModel):

    title: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=200,
    )

    description: Optional[str] = Field(
        default=None,
        min_length=1,
    )

    category: Optional[TicketCategory] = None
    priority: Optional[TicketPriority] = None

    model_config = ConfigDict(extra="forbid")

    @field_validator("title", "description")
    @classmethod
    def validate_text(cls, value):

        if value is None:
            return value

        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty")

        return value

    @model_validator(mode="after")
    def validate_patch(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        if any(
            getattr(self, field) is None
            for field in self.model_fields_set
        ):
            raise ValueError("PATCH fields cannot be null")

        return self


# ==================================================
# 8. TICKET RESPONSE SCHEMA
# ==================================================

class TicketResponse(BaseModel):

    id: int
    title: str
    description: str
    category: TicketCategory
    priority: TicketPriority
    status: TicketStatus
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ==================================================
# 9. ADMINISTRATOR PATCH SCHEMA
# ==================================================

class AdminTicketPatch(BaseModel):

    status: Optional[TicketStatus] = None
    priority: Optional[TicketPriority] = None

    model_config = ConfigDict(extra="forbid")

    @model_validator(mode="after")
    def validate_patch(self):

        if not self.model_fields_set:
            raise ValueError("At least one field must be provided")

        if any(
            getattr(self, field) is None
            for field in self.model_fields_set
        ):
            raise ValueError("PATCH fields cannot be null")

        return self


# ==================================================
# 10. USER DASHBOARD RESPONSE
# ==================================================

class UserDashboardResponse(BaseModel):

    user_id: int
    user_name: str

    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int

    recent_tickets: List[TicketResponse]


# ==================================================
# 11. ADMIN DASHBOARD RESPONSE
# ==================================================

class AdminDashboardResponse(BaseModel):

    total_users: int
    total_tickets: int
    open_tickets: int
    in_progress_tickets: int
    resolved_tickets: int
    closed_tickets: int


# ==================================================
# 12. ADMIN TICKET RESPONSE
# ==================================================

class AdminTicketResponse(TicketResponse):

    user: UserResponse