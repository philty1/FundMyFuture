from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import SavedScholarship, Scholarship
from app.schemas import (
    SavedScholarshipResponse,
    SavedScholarshipListResponse,
)
from app.security import get_current_user


router = APIRouter(
    prefix="/saved-scholarships",
    tags=["Saved Scholarships"],
)


@router.post(
    "/{scholarship_id}",
    response_model=SavedScholarshipResponse,
    status_code=status.HTTP_201_CREATED,
)
def save_scholarship(
    scholarship_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    scholarship = (
        db.query(Scholarship)
        .filter(Scholarship.id == scholarship_id)
        .first()
    )

    if scholarship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scholarship not found.",
        )

    existing_save = (
        db.query(SavedScholarship)
        .filter(
            SavedScholarship.user_id == current_user.id,
            SavedScholarship.scholarship_id == scholarship_id,
        )
        .first()
    )

    if existing_save:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Scholarship already saved.",
        )

    saved_scholarship = SavedScholarship(
        user_id=current_user.id,
        scholarship_id=scholarship_id,
    )

    db.add(saved_scholarship)
    db.commit()
    db.refresh(saved_scholarship)

    return saved_scholarship


@router.get(
    "/",
    response_model=SavedScholarshipListResponse,
)
def get_saved_scholarships(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    query = (
        db.query(SavedScholarship)
        .filter(SavedScholarship.user_id == current_user.id)
    )

    total = query.count()

    saved_scholarships = (
        query.order_by(SavedScholarship.created_at.desc())
        .all()
    )

    return {
        "items": saved_scholarships,
        "total": total,
    }


@router.delete(
    "/{scholarship_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_saved_scholarship(
    scholarship_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    saved_scholarship = (
        db.query(SavedScholarship)
        .filter(
            SavedScholarship.user_id == current_user.id,
            SavedScholarship.scholarship_id == scholarship_id,
        )
        .first()
    )

    if saved_scholarship is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Saved scholarship not found.",
        )

    db.delete(saved_scholarship)
    db.commit()