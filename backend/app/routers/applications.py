
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app import models, schemas
from app.security import get_current_user, get_current_admin


router = APIRouter(
    prefix="/applications",
    tags=["Scholarship Applications"],
)


@router.post(
    "/{scholarship_id}",
    response_model=schemas.ScholarshipApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_application(
    scholarship_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    if current_user.role != "user":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only students can submit scholarship applications.",
        )

    scholarship = db.query(models.Scholarship).filter(
        models.Scholarship.id == scholarship_id
    ).first()

    if not scholarship:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scholarship not found.",
        )

    if scholarship.application_method == "external":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This scholarship requires an external application.",
        )

    if scholarship.status != "open":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This scholarship is not currently open.",
        )

    if (
        scholarship.application_deadline
        and scholarship.application_deadline < date.today()
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The application deadline has passed.",
        )

    existing_application = db.query(
        models.ScholarshipApplication
    ).filter(
        models.ScholarshipApplication.user_id == current_user.id,
        models.ScholarshipApplication.scholarship_id == scholarship_id,
    ).first()

    if existing_application:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already applied for this scholarship.",
        )

    application = models.ScholarshipApplication(
        user_id=current_user.id,
        scholarship_id=scholarship_id,
    )

    db.add(application)
    db.commit()
    db.refresh(application)

    return application


@router.get(
    "/me",
    response_model=list[schemas.ScholarshipApplicationResponse],
)
def get_my_applications(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    return (
        db.query(models.ScholarshipApplication)
        .filter(
            models.ScholarshipApplication.user_id == current_user.id
        )
        .order_by(models.ScholarshipApplication.created_at.desc())
        .all()
    )


@router.patch(
    "/{application_id}/withdraw",
    response_model=schemas.ScholarshipApplicationResponse,
)
def withdraw_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(get_current_user),
):
    application = db.query(
        models.ScholarshipApplication
    ).filter(
        models.ScholarshipApplication.id == application_id,
        models.ScholarshipApplication.user_id == current_user.id,
    ).first()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found.",
        )

    if application.status not in ("submitted", "under_review"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This application can no longer be withdrawn.",
        )

    application.status = "withdrawn"
    db.commit()
    db.refresh(application)

    return application


@router.get(
    "/admin/all",
    response_model=list[schemas.ScholarshipApplicationResponse],
)
def get_all_applications(
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(get_current_admin),
):
    return (
        db.query(models.ScholarshipApplication)
        .order_by(models.ScholarshipApplication.created_at.desc())
        .all()
    )


@router.patch(
    "/admin/{application_id}/status",
    response_model=schemas.ScholarshipApplicationResponse,
)
def update_application_status(
    application_id: int,
    status_update: schemas.ScholarshipApplicationStatusUpdate,
    db: Session = Depends(get_db),
    current_admin: models.User = Depends(get_current_admin),
):
    if status_update.status not in (
        schemas.ScholarshipApplicationStatus.UNDER_REVIEW,
        schemas.ScholarshipApplicationStatus.ACCEPTED,
        schemas.ScholarshipApplicationStatus.REJECTED,
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid status for admin review.",
        )

    application = db.query(
        models.ScholarshipApplication
    ).filter(
        models.ScholarshipApplication.id == application_id
    ).first()

    if not application:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application not found.",
        )

    application.status = status_update.status.value
    db.commit()
    db.refresh(application)

    return application
