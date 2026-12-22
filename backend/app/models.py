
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
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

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
