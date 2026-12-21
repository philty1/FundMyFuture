"""add scholarship integrity constraints

Revision ID: ee5afe93ccbe
Revises: 0bbe43254a8d
Create Date: 2026-12-21 15:29:21.029133

"""

from typing import Sequence, Union

from alembic import op


revision: str = "ee5afe93ccbe"
down_revision: Union[str, Sequence[str], None] = "0bbe43254a8d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "check_scholarship_title_not_empty",
        "scholarships",
        "length(trim(title)) > 0",
    )

    op.create_check_constraint(
        "check_scholarship_country_not_empty",
        "scholarships",
        "length(trim(country)) > 0",
    )

    op.create_check_constraint(
        "check_scholarship_level_not_empty",
        "scholarships",
        "length(trim(level)) > 0",
    )

    op.create_check_constraint(
        "check_scholarship_funding_non_negative",
        "scholarships",
        "funding_amount IS NULL OR funding_amount >= 0",
    )

    op.create_check_constraint(
        "check_scholarship_funding_currency_pair",
        "scholarships",
        "(funding_amount IS NULL AND currency IS NULL) OR "
        "(funding_amount IS NOT NULL AND currency IS NOT NULL)",
    )

    op.create_check_constraint(
        "check_scholarship_currency_format",
        "scholarships",
        "currency IS NULL OR "
        "(length(currency) = 3 AND currency = upper(currency))",
    )


def downgrade() -> None:
    op.drop_constraint(
        "check_scholarship_currency_format",
        "scholarships",
        type_="check",
    )

    op.drop_constraint(
        "check_scholarship_funding_currency_pair",
        "scholarships",
        type_="check",
    )

    op.drop_constraint(
        "check_scholarship_funding_non_negative",
        "scholarships",
        type_="check",
    )

    op.drop_constraint(
        "check_scholarship_level_not_empty",
        "scholarships",
        type_="check",
    )

    op.drop_constraint(
        "check_scholarship_country_not_empty",
        "scholarships",
        type_="check",
    )

    op.drop_constraint(
        "check_scholarship_title_not_empty",
        "scholarships",
        type_="check",
    )
