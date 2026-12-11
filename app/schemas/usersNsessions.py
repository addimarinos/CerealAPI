from enum import Enum

from pydantic import BaseModel, ConfigDict, model_validator

class Role(str, Enum):
    ADMIN = "admin"
    USER = "user"


class UserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id: int
    username: str
    role: Role
    is_active: bool

class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
        
    username: str
    password: str

    @model_validator(mode="after")
    def validate_values(self) -> "UserCreate":
        if not (1 < len(self.username) <= 50):
            raise ValueError(
                f"username {self.username} is invalid"
                "username length must be between 2 and 50"
            )
        if not (16 <= len(self.password) <= 64):
            raise ValueError(
                "Password length must be at least 16 and maximum 64"
            )

        return self

class UserLogin(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str
    password: str

    @model_validator(mode="after")
    def validate_input(self) -> "UserLogin":
        if not (1 < len(self.username) <= 50):
            raise ValueError(
                f"username {self.username} is invalid"
                "username length must be between 2 and 50"
            )

        return self