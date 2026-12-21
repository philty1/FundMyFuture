"""add scholarship status constraint

Revision ID: cf0c60acbd2b
Revises: c6b12771f4c0
Create Date: 2026-12-21 12:00:51.832855

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cf0c60acbd2b'
down_revision: Union[str, Sequence[str], None] = 'c6b12771f4c0'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_check_constraint(
        "check_scholarship_status",
        "scholarships",
        "status IN ('open', 'closed', 'upcoming')",
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint(
        "check_scholarship_status",
        "scholarships",
        type_="check",
    )