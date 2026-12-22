
from datetime import date
from decimal import Decimal
from enum import Enum

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    HttpUrl,
    field_validator,
    model_validator,
)


class ScholarshipStatus(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    UPCOMING = "upcoming"


class ScholarshipCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    country: str = Field(min_length=1, max_length=100)
    level: str = Field(min_length=1, max_length=100)
    status: ScholarshipStatus

    description: str | None = Field(default=None, max_length=10000)
    funding_amount: Decimal | None = Field(default=None, ge=0)
    currency: str | None = Field(default=None, min_length=3, max_length=3)
    application_deadline: date | None = None
    application_url: HttpUrl | None = None

    @field_validator("title", "country", "level", mode="before")
    @classmethod
    def normalize_required_text(cls, value):
        if isinstance(value, str):
            value = value.strip()

            if not value:
                raise ValueError("This field cannot be empty.")

        return value

    @field_validator("currency", mode="before")
    @classmethod
    def normalize_currency(cls, value):
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("description", mode="before")
    @classmethod
    def normalize_description(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value

    @model_validator(mode="after")
    def validate_funding_details(self):
        if (self.funding_amount is None) != (self.currency is None):
            raise ValueError(
                "Funding amount and currency must either both be provided or both be omitted."
            )

        return self


class ScholarshipResponse(BaseModel):
    id: int
    title: str
    country: str
    level: str
    status: ScholarshipStatus

    description: str | None = None
    funding_amount: Decimal | None = None
    currency: str | None = None
    application_deadline: date | None = None
    application_url: HttpUrl | None = None

    model_config = ConfigDict(from_attributes=True)


class ScholarshipCreatedResponse(BaseModel):
    message: str
    scholarship: ScholarshipResponse

class ScholarshipPaginatedResponse(BaseModel):
    items: list[ScholarshipResponse]
    total: int
    skip: int
    limit: int
    page: int
    total_pages: int
    has_next: bool
    has_previous: bool

class ErrorResponse(BaseModel):
    detail: str

class UserCreate(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower()

class UserResponse(BaseModel):
    id: int
    email: str
    role: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)

class UserLogin(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value):
        return value.strip().lower()


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"