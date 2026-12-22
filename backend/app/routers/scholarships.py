
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Scholarship
from app.schemas import (
    ScholarshipCreate,
    ScholarshipResponse,
    ScholarshipCreatedResponse,
    ScholarshipStatus,
    ScholarshipPaginatedResponse,
    ErrorResponse,
)
from app.security import get_current_admin


router = APIRouter(
    prefix="/scholarships",
    tags=["Scholarships"],
)


@router.get("/", response_model=ScholarshipPaginatedResponse)
def get_scholarships(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=10, ge=1, le=100),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    country: str | None = Query(default=None, min_length=1, max_length=100),
    level: str | None = Query(default=None, min_length=1, max_length=100),
    status_filter: ScholarshipStatus | None = Query(
        default=None,
        alias="status",
    ),
    sort_by: str = Query(
        default="newest",
        pattern="^(newest|deadline|funding)$",
    ),
    db: Session = Depends(get_db),
):
    query = db.query(Scholarship)

    if search:
        query = query.filter(
            Scholarship.title.ilike(f"%{search.strip()}%")
        )

    if country:
        query = query.filter(
            Scholarship.country.ilike(country.strip())
        )

    if level:
        query = query.filter(
            Scholarship.level.ilike(level.strip())
        )

    if status_filter:
        query = query.filter(
            Scholarship.status == status_filter.value
        )

    if sort_by == "newest":
        query = query.order_by(Scholarship.id.desc())

    elif sort_by == "deadline":
        query = query.order_by(
            Scholarship.application_deadline.asc().nullslast(),
            Scholarship.id.desc(),
        )

    elif sort_by == "funding":
        query = query.order_by(
            Scholarship.funding_amount.desc().nullslast(),
            Scholarship.id.desc(),
        )

    total = query.count()

    scholarships = (
        query
        .offset(skip)
        .limit(limit)
        .all()
    )

    total_pages = (total + limit - 1) // limit

    return {
        "items": scholarships,
        "total": total,
        "skip": skip,
        "limit": limit,
        "page": (skip // limit) + 1,
        "total_pages": total_pages,
        "has_next": skip + limit < total,
        "has_previous": skip > 0,
    }


@router.post(
    "/",
    response_model=ScholarshipCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_scholarship(
    scholarship: ScholarshipCreate,
    db: Session = Depends(get_db),
    current_admin=Depends(get_current_admin),
):
    scholarship_data = scholarship.model_dump()

    scholarship_data["application_url"] = (
        str(scholarship_data["application_url"])
        if scholarship_data["application_url"] is not None
        else None
    )

    db_scholarship = Scholarship(**scholarship_data)

    db.add(db_scholarship)
    db.commit()
    db.refresh(db_scholarship)

    return {
        "message": "Scholarship created successfully",
        "scholarship": db_scholarship,
    }


@router.get(
    "/{scholarship_id}",
    response_model=ScholarshipResponse,
    responses={
        404: {
            "model": ErrorResponse,
            "description": "Scholarship not found.",
        }
    },
)
def get_scholarship(
    scholarship_id: int,
    db: Session = Depends(get_db),
):
    scholarship = (
        db.query(Scholarship)
        .filter(Scholarship.id == scholarship_id)
        .first()
    )

    if scholarship is None:
        raise HTTPException(
            status_code=404,
            detail="Scholarship not found",
        )

    return scholarship


@router.put(
    "/{scholarship_id}",
    response_model=ScholarshipCreatedResponse,
)
def update_scholarship(
    scholarship_id: int,
    scholarship_data: ScholarshipCreate,
    db: Session = Depends(get_db),
    current_admin=Depends(get_current_admin),
):
    scholarship = (
        db.query(Scholarship)
        .filter(Scholarship.id == scholarship_id)
        .first()
    )

    if scholarship is None:
        raise HTTPException(
            status_code=404,
            detail="Scholarship not found",
        )

    scholarship_values = scholarship_data.model_dump()

    scholarship_values["application_url"] = (
        str(scholarship_values["application_url"])
        if scholarship_values["application_url"] is not None
        else None
    )

    for key, value in scholarship_values.items():
        setattr(scholarship, key, value)

    db.commit()
    db.refresh(scholarship)

    return {
        "message": "Scholarship updated successfully",
        "scholarship": scholarship,
    }


@router.delete("/{scholarship_id}")
def delete_scholarship(
    scholarship_id: int,
    db: Session = Depends(get_db),
    current_admin=Depends(get_current_admin),
):
    scholarship = (
        db.query(Scholarship)
        .filter(Scholarship.id == scholarship_id)
        .first()
    )

    if scholarship is None:
        raise HTTPException(
            status_code=404,
            detail="Scholarship not found",
        )

    db.delete(scholarship)
    db.commit()

    return {
        "message": "Scholarship deleted successfully",
    }
