from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field


class BranchBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    address: str = Field(..., min_length=1, max_length=500)
    phone: Optional[str] = Field(None, max_length=20)


class BranchCreate(BranchBase):
    pass


class BranchUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=100)
    address: Optional[str] = Field(None, min_length=1, max_length=500)
    phone: Optional[str] = Field(None, max_length=20)
    is_active: Optional[bool] = None
    is_main: Optional[bool] = None


class BranchResponse(BranchBase):
    id: int
    is_active: bool
    is_main: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserBranchAssignment(BaseModel):
    user_id: int = Field(..., gt=0)
    branch_ids: List[int] = Field(..., min_items=1)


class UserWithBranchesResponse(BaseModel):
    user: dict  # UserResponse
    branches: List[BranchResponse]


class BranchUsersPaginated(BaseModel):
    users: List[dict]  # List of UserResponse as dict
    branch: BranchResponse
    pagination: dict