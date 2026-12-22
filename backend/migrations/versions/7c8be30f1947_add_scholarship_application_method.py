"""add scholarship application method

Revision ID: 7c8be30f1947
Revises: 80c4f63d1956
Create Date: 2026-12-22 17:00:33.080723

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '7c8be30f1947'
down_revision: Union[str, Sequence[str], None] = '80c4f63d1956'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None



def upgrade() -> None:
    op.add_column(
        "scholarships",
        sa.Column(
            "application_method",
            sa.String(length=20),
            server_default="internal",
            nullable=False,
        ),
    )

    op.create_check_constraint(
        "check_scholarship_application_method",
        "scholarships",
        "application_method IN ('internal', 'external')",
    )

    op.create_check_constraint(
        "check_scholarship_external_url",
        "scholarships",
        "application_method = 'internal' OR "
        "(application_url IS NOT NULL AND length(trim(application_url)) > 0)",
    )


def downgrade() -> None:
    op.drop_constraint(
        "check_scholarship_external_url",
        "scholarships",
        type_="check",
    )

    op.drop_constraint(
        "check_scholarship_application_method",
        "scholarships",
        type_="check",
    )

    op.drop_column("scholarships", "application_method")

