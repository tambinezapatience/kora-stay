from pydantic import BaseModel, Field


class LoginIn(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=1024)


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    is_staff: bool
    mfa_enabled: bool


class LoginOut(BaseModel):
    authenticated: bool
    mfa_required: bool = False
    mfa_setup_required: bool = False
    user: UserOut | None = None


class PasswordChangeIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=1024)
    new_password: str = Field(min_length=12, max_length=1024)


class MFASetupOut(BaseModel):
    provisioning_uri: str


class MFACodeIn(BaseModel):
    code: str = Field(min_length=6, max_length=6, pattern=r"^\d{6}$")
