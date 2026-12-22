
from datetime import date
from decimal import Decimal

from sqlalchemy import (
    String,
    CheckConstraint,
    Text,
    Numeric,
    Date,
    Boolean,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Scholarship(Base):
    __tablename__ = "scholarships"

    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'closed', 'upcoming')",
            name="check_scholarship_status",
        ),
        CheckConstraint(
            "length(trim(title)) > 0",
            name="check_scholarship_title_not_empty",
        ),
        CheckConstraint(
            "length(trim(country)) > 0",
            name="check_scholarship_country_not_empty",
        ),
        CheckConstraint(
            "length(trim(level)) > 0",
            name="check_scholarship_level_not_empty",
        ),
        CheckConstraint(
            "funding_amount IS NULL OR funding_amount >= 0",
            name="check_scholarship_funding_non_negative",
        ),
        CheckConstraint(
            "(funding_amount IS NULL AND currency IS NULL) OR "
            "(funding_amount IS NOT NULL AND currency IS NOT NULL)",
            name="check_scholarship_funding_currency_pair",
        ),
        CheckConstraint(
            "currency IS NULL OR "
            "(length(currency) = 3 AND currency = upper(currency))",
            name="check_scholarship_currency_format",
        ),
        CheckConstraint(
            "application_method IN ('internal', 'external')",
            name="check_scholarship_application_method",
        ),
        CheckConstraint(
            "application_method = 'internal' OR "
            "(application_url IS NOT NULL AND length(trim(application_url)) > 0)",
            name="check_scholarship_external_url",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    country: Mapped[str] = mapped_column(String(100), nullable=False)
    level: Mapped[str] = mapped_column(String(100), nullable=False)
    status: Mapped[str] = mapped_column(String(50), nullable=False)

    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    funding_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2), nullable=True
    )
    currency: Mapped[str | None] = mapped_column(String(3), nullable=True)
    application_deadline: Mapped[date | None] = mapped_column(
        Date, nullable=True
    )
    application_url: Mapped[str | None] = mapped_column(
        String(2048), nullable=True
    )

    application_method: Mapped[str] = mapped_column(
        String(20),
        default="internal",
        server_default="internal",
        nullable=False,
    )

    saved_by_users: Mapped[list["SavedScholarship"]] = relationship(
        back_populates="scholarship",
        cascade="all, delete-orphan",
    )

    applications: Mapped[list["ScholarshipApplication"]] = relationship(
        back_populates="scholarship",
        cascade="all, delete-orphan",
    )


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(20),
        default="user",
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )
    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    profile: Mapped["StudentProfile"] = relationship(
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    saved_scholarships: Mapped[list["SavedScholarship"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )

    applications: Mapped[list["ScholarshipApplication"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )


class StudentProfile(Base):
    __tablename__ = "student_profiles"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    full_name: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )
    phone_number: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )
    country: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    institution: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    education_level: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )
    field_of_study: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )
    graduation_year: Mapped[int | None] = mapped_column(
        nullable=True,
    )
    bio: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    profile_image_url: Mapped[str | None] = mapped_column(
        String(2048),
        nullable=True,
    )

    user: Mapped["User"] = relationship(back_populates="profile")


class SavedScholarship(Base):
    __tablename__ = "saved_scholarships"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "scholarship_id",
            name="uq_saved_scholarship_user",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    scholarship_id: Mapped[int] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"),
        nullable=False,
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="saved_scholarships",
    )
    scholarship: Mapped["Scholarship"] = relationship(
        back_populates="saved_by_users",
    )


class ScholarshipApplication(Base):
    __tablename__ = "scholarship_applications"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "scholarship_id",
            name="uq_application_user_scholarship",
        ),
        CheckConstraint(
            "status IN ('submitted', 'under_review', 'accepted', 'rejected', 'withdrawn')",
            name="check_application_status",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    scholarship_id: Mapped[int] = mapped_column(
        ForeignKey("scholarships.id", ondelete="CASCADE"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="submitted",
        nullable=False,
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(
        back_populates="applications",
    )
    scholarship: Mapped["Scholarship"] = relationship(
        back_populates="applications",
    )
