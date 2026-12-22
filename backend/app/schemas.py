
from datetime import date, datetime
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


class ScholarshipApplicationMethod(str, Enum):
    INTERNAL = "internal"
    EXTERNAL = "external"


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
    application_method: ScholarshipApplicationMethod = (
        ScholarshipApplicationMethod.INTERNAL
    )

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

    @model_validator(mode="after")
    def validate_application_method(self):
        if (
            self.application_method == ScholarshipApplicationMethod.EXTERNAL
            and self.application_url is None
        ):
            raise ValueError(
                "External scholarships must have an application URL."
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
    application_method: ScholarshipApplicationMethod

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


class StudentProfileCreate(BaseModel):
    full_name: str | None = Field(default=None, max_length=150)
    phone_number: str | None = Field(default=None, max_length=30)
    country: str | None = Field(default=None, max_length=100)
    institution: str | None = Field(default=None, max_length=255)
    education_level: str | None = Field(default=None, max_length=100)
    field_of_study: str | None = Field(default=None, max_length=150)
    graduation_year: int | None = Field(default=None, ge=1900, le=2100)
    bio: str | None = Field(default=None, max_length=2000)
    profile_image_url: HttpUrl | None = None

    @field_validator(
        "full_name",
        "phone_number",
        "country",
        "institution",
        "education_level",
        "field_of_study",
        "bio",
        mode="before",
    )
    @classmethod
    def normalize_optional_text(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None
        return value


class StudentProfileUpdate(StudentProfileCreate):
    pass


class StudentProfileResponse(BaseModel):
    id: int
    user_id: int
    full_name: str | None = None
    phone_number: str | None = None
    country: str | None = None
    institution: str | None = None
    education_level: str | None = None
    field_of_study: str | None = None
    graduation_year: int | None = None
    bio: str | None = None
    profile_image_url: HttpUrl | None = None

    model_config = ConfigDict(from_attributes=True)


class SavedScholarshipResponse(BaseModel):
    id: int
    scholarship: ScholarshipResponse
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class SavedScholarshipListResponse(BaseModel):
    items: list[SavedScholarshipResponse]
    total: int


class ScholarshipApplicationStatus(str, Enum):
    SUBMITTED = "submitted"
    UNDER_REVIEW = "under_review"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class ApplicationScholarshipResponse(BaseModel):
    id: int
    title: str
    country: str
    level: str
    funding_amount: Decimal | None = None
    currency: str | None = None
    application_deadline: date | None = None

    model_config = ConfigDict(from_attributes=True)


class ScholarshipApplicationResponse(BaseModel):
    id: int
    user_id: int
    scholarship_id: int
    scholarship: ApplicationScholarshipResponse
    status: ScholarshipApplicationStatus
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ScholarshipApplicationStatusUpdate(BaseModel):
    status: ScholarshipApplicationStatus
