
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.database import Base, get_db
from app import models
from app.security import hash_password, create_access_token

@pytest.fixture
def client():
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
    )

    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    admin = models.User(
        email="admin@test.com",
        hashed_password=hash_password("AdminPass123"),
        role="admin",
    )

    db = TestingSessionLocal()
    db.add(admin)
    db.commit()
    db.refresh(admin)

    admin_token = create_access_token(
        data={"sub": str(admin.id)}
    )

    db.close()

    with TestClient(
        app,
        headers={"Authorization": f"Bearer {admin_token}"},
    ) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()

def get_regular_user_headers(client):
    user_data = {
        "email": "regular@test.com",
        "password": "UserPass123",
    }

    register_response = client.post(
        "/auth/register",
        json=user_data,
    )
    assert register_response.status_code == 201

    login_response = client.post(
    "/auth/login",
    data={
        "username": user_data["email"],
        "password": user_data["password"],
    },
)
    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}

def create_test_scholarship(client):
    response = client.post(
        "/scholarships/",
        json={
            "title": "Global Excellence Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "funding_amount": 25000,
            "currency": "CAD",
        },
    )

    assert response.status_code == 201

    return response.json()["scholarship"]["id"]

def test_health_check(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}

def test_regular_user_cannot_create_scholarship(client):
    headers = get_regular_user_headers(client)

    scholarship_data = {
        "title": "Test Scholarship",
        "description": "A scholarship for testing.",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
    }

    response = client.post(
        "/scholarships/",
        json=scholarship_data,
        headers=headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator access required."

def test_regular_user_cannot_update_scholarship(client):
    scholarship_data = {
        "title": "Test Scholarship",
        "description": "A scholarship for testing.",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
    }

    create_response = client.post(
        "/scholarships/",
        json=scholarship_data,
    )
    assert create_response.status_code == 201

    scholarship_id = create_response.json()["scholarship"]["id"]

    headers = get_regular_user_headers(client)

    response = client.put(
        f"/scholarships/{scholarship_id}",
        json=scholarship_data,
        headers=headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator access required."

def test_regular_user_cannot_delete_scholarship(client):
    scholarship_data = {
        "title": "Test Scholarship",
        "description": "A scholarship for testing.",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
    }

    create_response = client.post(
        "/scholarships/",
        json=scholarship_data,
    )
    assert create_response.status_code == 201

    scholarship_id = create_response.json()["scholarship"]["id"]

    headers = get_regular_user_headers(client)

    response = client.delete(
        f"/scholarships/{scholarship_id}",
        headers=headers,
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "Administrator access required."

def test_unauthenticated_users_cannot_modify_scholarships(client):
    scholarship_data = {
        "title": "Test Scholarship",
        "description": "A scholarship for testing.",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
    }

    create_response = client.post(
        "/scholarships/",
        json=scholarship_data,
    )
    assert create_response.status_code == 201

    scholarship_id = create_response.json()["scholarship"]["id"]

    unauthenticated_headers = {"Authorization": ""}

    create_attempt = client.post(
        "/scholarships/",
        json=scholarship_data,
        headers=unauthenticated_headers,
    )

    update_attempt = client.put(
        f"/scholarships/{scholarship_id}",
        json=scholarship_data,
        headers=unauthenticated_headers,
    )

    delete_attempt = client.delete(
        f"/scholarships/{scholarship_id}",
        headers=unauthenticated_headers,
    )

    assert create_attempt.status_code == 401
    assert update_attempt.status_code == 401
    assert delete_attempt.status_code == 401

def test_scholarship_crud(client):
    scholarship_data = {
        "title": "Global Excellence Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
        "description": "A fully funded scholarship for international students.",
        "funding_amount": 25000.00,
        "currency": "CAD",
        "application_deadline": "2027-03-31",
        "application_url": "https://example.com/apply",
    }

    create_response = client.post(
        "/scholarships",
        json=scholarship_data,
    )
    assert create_response.status_code == 201

    list_response = client.get("/scholarships")
    assert list_response.status_code == 200

    scholarships = list_response.json()["items"]
    assert len(scholarships) == 1

    scholarship = scholarships[0]

    assert scholarship["title"] == scholarship_data["title"]
    assert scholarship["description"] == scholarship_data["description"]
    assert float(scholarship["funding_amount"]) == 25000.00
    assert scholarship["currency"] == "CAD"
    assert scholarship["application_deadline"] == "2027-03-31"
    assert scholarship["application_url"] == scholarship_data["application_url"]

    scholarship_id = scholarship["id"]

    get_response = client.get(f"/scholarships/{scholarship_id}")
    assert get_response.status_code == 200
    assert get_response.json()["title"] == scholarship_data["title"]
    assert float(get_response.json()["funding_amount"]) == 25000.00
    

    updated_data = {
        **scholarship_data,
        "status": "closed",
        "funding_amount": 30000.00,
    }

    update_response = client.put(
        f"/scholarships/{scholarship_id}",
        json=updated_data,
    )
    assert update_response.status_code == 200

    verify_response = client.get(f"/scholarships/{scholarship_id}")
    assert verify_response.status_code == 200
    assert verify_response.json()["status"] == "closed"
    assert float(verify_response.json()["funding_amount"]) == 30000.00

    delete_response = client.delete(
        f"/scholarships/{scholarship_id}"
    )
    assert delete_response.status_code == 200

    missing_response = client.get(f"/scholarships/{scholarship_id}")
    assert missing_response.status_code == 404


def test_invalid_scholarship_status(client):
    scholarship_data = {
        "title": "Test Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "invalid",
    }

    response = client.post(
        "/scholarships",
        json=scholarship_data,
    )

    assert response.status_code == 422


def test_currency_is_normalized(client):
    scholarship_data = {
        "title": "Currency Test Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
        "funding_amount": 15000,
        "currency": "cad",
    }

    response = client.post("/scholarships", json=scholarship_data)

    assert response.status_code == 201
    assert response.json()["scholarship"]["currency"] == "CAD"


def test_funding_amount_requires_currency(client):
    scholarship_data = {
        "title": "Missing Currency Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
        "funding_amount": 15000,
    }

    response = client.post("/scholarships", json=scholarship_data)

    assert response.status_code == 422


def test_currency_requires_funding_amount(client):
    scholarship_data = {
        "title": "Missing Amount Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "open",
        "currency": "CAD",
    }

    response = client.post("/scholarships", json=scholarship_data)

    assert response.status_code == 422


def test_title_cannot_be_empty(client):
    response = client.post(
        "/scholarships",
        json={
            "title": "   ",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
        },
    )

    assert response.status_code == 422


def test_required_text_is_trimmed(client):
    response = client.post(
        "/scholarships",
        json={
            "title": "  Global Excellence Scholarship  ",
            "country": "  Canada  ",
            "level": "  Masters  ",
            "status": "open",
        },
    )

    assert response.status_code == 201

    scholarship = response.json()["scholarship"]

    assert scholarship["title"] == "Global Excellence Scholarship"
    assert scholarship["country"] == "Canada"
    assert scholarship["level"] == "Masters"


def test_empty_description_becomes_none(client):
    response = client.post(
        "/scholarships",
        json={
            "title": "Description Test",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "description": "   ",
        },
    )

    assert response.status_code == 201
    assert response.json()["scholarship"]["description"] is None


def test_scholarship_pagination_limit(client):
    for i in range(15):
        client.post(
            "/scholarships/",
            json={
                "title": f"Scholarship {i + 1}",
                "country": "Ghana",
                "level": "Masters",
                "status": "open",
            },
        )

    response = client.get("/scholarships/?limit=5")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 5


def test_scholarship_pagination_skip(client):
    for i in range(15):
        client.post(
            "/scholarships/",
            json={
                "title": f"Scholarship {i + 1}",
                "country": "Ghana",
                "level": "Masters",
                "status": "open",
            },
        )

    response = client.get("/scholarships/?skip=10&limit=5")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 5


def test_scholarship_pagination_default_limit(client):
    for i in range(12):
        client.post(
            "/scholarships/",
            json={
                "title": f"Scholarship {i + 1}",
                "country": "Ghana",
                "level": "Masters",
                "status": "open",
            },
        )

    response = client.get("/scholarships/")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 10


def test_scholarship_pagination_invalid_parameters(client):
    negative_skip = client.get("/scholarships/?skip=-1")
    zero_limit = client.get("/scholarships/?limit=0")
    excessive_limit = client.get("/scholarships/?limit=101")

    assert negative_skip.status_code == 422
    assert zero_limit.status_code == 422
    assert excessive_limit.status_code == 422


def test_scholarship_search_by_title(client):
    scholarships = [
        {
            "title": "Global Engineering Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
        },
        {
            "title": "African Leadership Scholarship",
            "country": "Ghana",
            "level": "Bachelors",
            "status": "open",
        },
        {
            "title": "Engineering Excellence Award",
            "country": "USA",
            "level": "Masters",
            "status": "open",
        },
    ]

    for scholarship in scholarships:
        client.post("/scholarships/", json=scholarship)

    response = client.get("/scholarships/?search=engineering")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 2

    titles = [item["title"] for item in response.json()["items"]]

    assert "Global Engineering Scholarship" in titles
    assert "Engineering Excellence Award" in titles


def test_scholarship_search_is_case_insensitive(client):
    client.post(
        "/scholarships/",
        json={
            "title": "Global Engineering Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
        },
    )

    response = client.get("/scholarships/?search=ENGINEERING")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1


def test_scholarship_search_combined_with_pagination(client):
    for i in range(8):
        client.post(
            "/scholarships/",
            json={
                "title": f"Engineering Scholarship {i + 1}",
                "country": "Ghana",
                "level": "Masters",
                "status": "open",
            },
        )

    response = client.get(
        "/scholarships/?search=engineering&skip=2&limit=3"
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 3

def test_scholarship_filter_by_country(client):
    client.post("/scholarships/", json={
        "title": "Ghana Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "open"
    })

    client.post("/scholarships/", json={
        "title": "Canada Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "open"
    })

    response = client.get("/scholarships/?country=Ghana")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["country"] == "Ghana"

def test_scholarship_filter_by_level(client):
    client.post("/scholarships/", json={
        "title": "Masters Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "open"
    })

    client.post("/scholarships/", json={
        "title": "Undergraduate Scholarship",
        "country": "Ghana",
        "level": "Undergraduate",
        "status": "open"
    })

    response = client.get("/scholarships/?level=Masters")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["level"] == "Masters"

def test_scholarship_filter_by_status(client):
    client.post("/scholarships/", json={
        "title": "Open Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "open"
    })

    client.post("/scholarships/", json={
        "title": "Closed Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "closed"
    })

    response = client.get("/scholarships/?status=open")

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["status"] == "open"

def test_scholarship_combined_filters(client):
    client.post("/scholarships/", json={
        "title": "Ghana Masters Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "open"
    })

    client.post("/scholarships/", json={
        "title": "Ghana Undergraduate Scholarship",
        "country": "Ghana",
        "level": "Undergraduate",
        "status": "open"
    })

    client.post("/scholarships/", json={
        "title": "Canada Masters Scholarship",
        "country": "Canada",
        "level": "Masters",
        "status": "open"
    })

    response = client.get(
        "/scholarships/?country=Ghana&level=Masters&status=open"
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["title"] == "Ghana Masters Scholarship"

def test_scholarship_filter_rejects_invalid_status(client):
    response = client.get("/scholarships/?status=pending")

    assert response.status_code == 422

def test_scholarship_sort_by_newest(client):
    client.post("/scholarships/", json={
        "title": "Older Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "open"
    })

    client.post("/scholarships/", json={
        "title": "Newer Scholarship",
        "country": "Ghana",
        "level": "Masters",
        "status": "open"
    })

    response = client.get("/scholarships/?sort_by=newest")

    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Newer Scholarship"

def test_scholarship_sort_by_deadline(client):
    client.post("/scholarships/", json={
        "title": "Later Deadline",
        "country": "Ghana",
        "level": "Masters",
        "status": "open",
        "application_deadline": "2027-12-31"
    })

    client.post("/scholarships/", json={
        "title": "Earlier Deadline",
        "country": "Ghana",
        "level": "Masters",
        "status": "open",
        "application_deadline": "2027-06-30"
    })

    response = client.get("/scholarships/?sort_by=deadline")

    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Earlier Deadline"

def test_scholarship_sort_by_funding(client):
    client.post("/scholarships/", json={
        "title": "Lower Funding",
        "country": "Ghana",
        "level": "Masters",
        "status": "open",
        "funding_amount": 2000,
        "currency": "GHS"
    })

    client.post("/scholarships/", json={
        "title": "Higher Funding",
        "country": "Ghana",
        "level": "Masters",
        "status": "open",
        "funding_amount": 10000,
        "currency": "GHS"
    })

    response = client.get("/scholarships/?sort_by=funding")

    assert response.status_code == 200
    assert response.json()["items"][0]["title"] == "Higher Funding"

def test_scholarship_sort_rejects_invalid_option(client):
    response = client.get("/scholarships/?sort_by=alphabetical")

    assert response.status_code == 422

def test_scholarship_pagination_metadata(client):
    for i in range(12):
        client.post(
            "/scholarships/",
            json={
                "title": f"Scholarship {i + 1}",
                "country": "Ghana",
                "level": "Masters",
                "status": "open",
            },
        )

    response = client.get("/scholarships/?skip=0&limit=5")

    assert response.status_code == 200

    data = response.json()

    assert data["total"] == 12
    assert data["skip"] == 0
    assert data["limit"] == 5
    assert data["page"] == 1
    assert data["total_pages"] == 3
    assert data["has_next"] is True
    assert data["has_previous"] is False

    second_response = client.get("/scholarships/?skip=5&limit=5")

    assert second_response.status_code == 200

    second_data = second_response.json()

    assert second_data["total"] == 12
    assert second_data["skip"] == 5
    assert second_data["limit"] == 5
    assert second_data["page"] == 2
    assert second_data["total_pages"] == 3
    assert second_data["has_next"] is True
    assert second_data["has_previous"] is True

    third_response = client.get("/scholarships/?skip=10&limit=5")

    assert third_response.status_code == 200

    third_data = third_response.json()

    assert third_data["total"] == 12
    assert third_data["skip"] == 10
    assert third_data["limit"] == 5
    assert third_data["page"] == 3
    assert third_data["total_pages"] == 3
    assert third_data["has_next"] is False
    assert third_data["has_previous"] is True

def test_user_registration(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "student@example.com",
            "password": "SecurePass123",
        },
    )

    assert response.status_code == 201
    assert response.json()["email"] == "student@example.com"
    assert response.json()["role"] == "user"
    assert "hashed_password" not in response.json()


def test_duplicate_user_registration(client):
    user_data = {
        "email": "student@example.com",
        "password": "SecurePass123",
    }

    first_response = client.post("/auth/register", json=user_data)
    second_response = client.post("/auth/register", json=user_data)

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_password_hashing():
    from app.security import hash_password, verify_password

    password = "SecurePass123"
    hashed = hash_password(password)

    assert hashed != password
    assert verify_password(password, hashed)
    assert not verify_password("WrongPassword123", hashed)

def test_login_and_authenticated_profile(client):
    user_data = {
        "email": "student@example.com",
        "password": "SecurePass123",
    }

    client.post("/auth/register", json=user_data)

    login_response = client.post(
        "/auth/login",
        data={
            "username": user_data["email"],
            "password": user_data["password"],
        },
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    profile_response = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert profile_response.status_code == 200
    assert profile_response.json()["email"] == user_data["email"]
    assert "hashed_password" not in profile_response.json()


def test_profile_rejects_invalid_token(client):
    response = client.get(
        "/auth/me",
        headers={"Authorization": "Bearer invalid-token"},
    )

    assert response.status_code == 401


def test_create_student_profile(client):
    headers = get_regular_user_headers(client)

    profile_data = {
        "full_name": "John Doe",
        "phone_number": "+233123456789",
        "country": "Ghana",
        "institution": "University of Ghana",
        "education_level": "Masters",
        "field_of_study": "Computer Science",
        "graduation_year": 2028,
        "bio": "Aspiring software engineer.",
    }

    response = client.post(
        "/profiles/",
        json=profile_data,
        headers=headers,
    )

    assert response.status_code == 201

    data = response.json()

    assert data["full_name"] == profile_data["full_name"]
    assert data["country"] == profile_data["country"]
    assert data["institution"] == profile_data["institution"]
    assert data["user_id"] is not None


def test_student_can_view_own_profile(client):
    headers = get_regular_user_headers(client)

    client.post(
        "/profiles/",
        json={"full_name": "John Doe"},
        headers=headers,
    )

    response = client.get(
        "/profiles/me",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "John Doe"


def test_student_can_update_own_profile(client):
    headers = get_regular_user_headers(client)

    client.post(
        "/profiles/",
        json={"full_name": "John Doe"},
        headers=headers,
    )

    response = client.patch(
        "/profiles/me",
        json={
            "institution": "University of Ghana",
            "education_level": "Masters",
        },
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "John Doe"
    assert response.json()["institution"] == "University of Ghana"
    assert response.json()["education_level"] == "Masters"


def test_student_cannot_create_duplicate_profile(client):
    headers = get_regular_user_headers(client)

    first_response = client.post(
        "/profiles/",
        json={"full_name": "John Doe"},
        headers=headers,
    )

    second_response = client.post(
        "/profiles/",
        json={"full_name": "Jane Doe"},
        headers=headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_student_profile_not_found(client):
    headers = get_regular_user_headers(client)

    response = client.get(
        "/profiles/me",
        headers=headers,
    )

    assert response.status_code == 404


def test_unauthenticated_user_cannot_access_profiles(client):
    headers = {"Authorization": ""}

    create_response = client.post(
        "/profiles/",
        json={"full_name": "John Doe"},
        headers=headers,
    )

    get_response = client.get(
        "/profiles/me",
        headers=headers,
    )

    update_response = client.patch(
        "/profiles/me",
        json={"full_name": "Jane Doe"},
        headers=headers,
    )

    assert create_response.status_code == 401
    assert get_response.status_code == 401
    assert update_response.status_code == 401

def test_student_can_save_scholarship(client):
    headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    response = client.post(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    assert response.status_code == 201
    assert response.json()["scholarship"]["id"] == scholarship_id
    assert response.json()["scholarship"]["title"] == "Global Excellence Scholarship"


def test_student_can_view_saved_scholarships(client):
    headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    client.post(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    response = client.get(
        "/saved-scholarships/",
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1
    assert response.json()["items"][0]["scholarship"]["id"] == scholarship_id


def test_student_cannot_save_same_scholarship_twice(client):
    headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    first_response = client.post(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    second_response = client.post(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_student_can_remove_saved_scholarship(client):
    headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    client.post(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    response = client.delete(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    assert response.status_code == 204

    list_response = client.get(
        "/saved-scholarships/",
        headers=headers,
    )

    assert list_response.status_code == 200
    assert list_response.json()["total"] == 0


def test_student_cannot_save_nonexistent_scholarship(client):
    headers = get_regular_user_headers(client)

    response = client.post(
        "/saved-scholarships/9999",
        headers=headers,
    )

    assert response.status_code == 404


def test_student_cannot_remove_unsaved_scholarship(client):
    headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    response = client.delete(
        f"/saved-scholarships/{scholarship_id}",
        headers=headers,
    )

    assert response.status_code == 404


def test_student_cannot_view_another_students_saved_scholarships(client):
    first_user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    client.post(
        f"/saved-scholarships/{scholarship_id}",
        headers=first_user_headers,
    )

    second_user_data = {
        "email": "second@test.com",
        "password": "UserPass123",
    }

    client.post("/auth/register", json=second_user_data)

    login_response = client.post(
        "/auth/login",
        data={
            "username": second_user_data["email"],
            "password": second_user_data["password"],
        },
    )

    second_user_headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    response = client.get(
        "/saved-scholarships/",
        headers=second_user_headers,
    )

    assert response.status_code == 200
    assert response.json()["total"] == 0
    assert response.json()["items"] == []


def test_unauthenticated_user_cannot_access_saved_scholarships(client):
    headers = {"Authorization": ""}

    create_response = client.post(
        "/saved-scholarships/1",
        headers=headers,
    )

    list_response = client.get(
        "/saved-scholarships/",
        headers=headers,
    )

    delete_response = client.delete(
        "/saved-scholarships/1",
        headers=headers,
    )

    assert create_response.status_code == 401
    assert list_response.status_code == 401
    assert delete_response.status_code == 401


def test_internal_scholarship_can_be_created_without_application_url(client):

    response = client.post(
        "/scholarships/",
        json={
            "title": "Internal Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "application_method": "internal",
        },
    )

    assert response.status_code == 201
    assert response.json()["scholarship"]["application_method"] == "internal"
    assert response.json()["scholarship"]["application_url"] is None


def test_external_scholarship_can_be_created_with_application_url(client):

    response = client.post(
        "/scholarships/",
        json={
            "title": "External Scholarship",
            "country": "United States",
            "level": "Masters",
            "status": "open",
            "application_method": "external",
            "application_url": "https://example.com/apply",
        },
    )

    assert response.status_code == 201
    assert response.json()["scholarship"]["application_method"] == "external"
    assert response.json()["scholarship"]["application_url"] == "https://example.com/apply"


def test_external_scholarship_requires_application_url(client):

    response = client.post(
        "/scholarships/",
        json={
            "title": "External Scholarship",
            "country": "United States",
            "level": "Masters",
            "status": "open",
            "application_method": "external",
        },
    )

    assert response.status_code == 422


def test_invalid_application_method_is_rejected(client):

    response = client.post(
        "/scholarships/",
        json={
            "title": "Invalid Method Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "application_method": "redirect",
        },
    )

    assert response.status_code == 422


def test_scholarship_can_be_updated_to_external_with_url(client):
    scholarship_id = create_test_scholarship(client)

    response = client.put(
        f"/scholarships/{scholarship_id}",
        json={
            "title": "Updated External Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "application_method": "external",
            "application_url": "https://example.com/apply",
        },
    )

    assert response.status_code == 200
    assert response.json()["scholarship"]["application_method"] == "external"
    assert response.json()["scholarship"]["application_url"] == "https://example.com/apply"


def test_student_can_submit_application(client):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )

    assert response.status_code == 201
    assert response.json()["scholarship_id"] == scholarship_id
    assert response.json()["status"] == "submitted"


def test_student_cannot_apply_twice(client):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    first_response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )
    second_response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_student_cannot_apply_to_external_scholarship(client):
    user_headers = get_regular_user_headers(client)

    scholarship_response = client.post(
        "/scholarships/",
        json={
            "title": "External Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "funding_amount": 25000,
            "currency": "CAD",
            "application_method": "external",
            "application_url": "https://example.com/apply",
        },
    )
    assert scholarship_response.status_code == 201

    scholarship_id = scholarship_response.json()["scholarship"]["id"]

    response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )

    assert response.status_code == 400


def test_student_can_view_own_applications(client):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )

    response = client.get(
        "/applications/me",
        headers=user_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["scholarship_id"] == scholarship_id

    application = response.json()[0]

    assert application["scholarship"]["title"] == "Global Excellence Scholarship"
    assert application["scholarship"]["country"] == "Canada"
    assert application["scholarship"]["level"] == "Masters"


def test_student_can_withdraw_application(client):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    application_response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )
    application_id = application_response.json()["id"]

    response = client.patch(
        f"/applications/{application_id}/withdraw",
        headers=user_headers,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "withdrawn"


def test_admin_can_update_application_status(client):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    application_response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )
    application_id = application_response.json()["id"]

    response = client.patch(
        f"/applications/admin/{application_id}/status",
        json={"status": "accepted"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_student_cannot_withdraw_another_students_application(client):
    first_user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    application_response = client.post(
        f"/applications/{scholarship_id}",
        headers=first_user_headers,
    )
    assert application_response.status_code == 201

    application_id = application_response.json()["id"]

    second_user_data = {
        "email": "seconduser@test.com",
        "password": "UserPass123",
    }

    register_response = client.post(
        "/auth/register",
        json=second_user_data,
    )
    assert register_response.status_code == 201

    login_response = client.post(
        "/auth/login",
        data={
            "username": second_user_data["email"],
            "password": second_user_data["password"],
        },
    )
    assert login_response.status_code == 200

    second_user_headers = {
        "Authorization": (
            f"Bearer {login_response.json()['access_token']}"
        )
    }

    response = client.patch(
        f"/applications/{application_id}/withdraw",
        headers=second_user_headers,
    )

    assert response.status_code == 404


def test_student_cannot_access_all_applications(client):
    user_headers = get_regular_user_headers(client)

    response = client.get(
        "/applications/admin/all",
        headers=user_headers,
    )

    assert response.status_code == 403


def test_student_cannot_apply_after_deadline(client):
    user_headers = get_regular_user_headers(client)

    scholarship_response = client.post(
        "/scholarships/",
        json={
            "title": "Expired Scholarship",
            "country": "Canada",
            "level": "Masters",
            "status": "open",
            "application_deadline": "2020-01-01",
        },
    )

    assert scholarship_response.status_code == 201

    scholarship_id = scholarship_response.json()["scholarship"]["id"]

    response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "The application deadline has passed."


def test_student_cannot_update_application_status(client):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    application_response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )
    assert application_response.status_code == 201

    application_id = application_response.json()["id"]

    response = client.patch(
        f"/applications/admin/{application_id}/status",
        headers=user_headers,
        json={"status": "accepted"},
    )

    assert response.status_code == 403


def test_student_can_only_view_own_applications(client):
    first_user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    first_application = client.post(
        f"/applications/{scholarship_id}",
        headers=first_user_headers,
    )
    assert first_application.status_code == 201

    second_user_data = {
        "email": "seconduser@test.com",
        "password": "UserPass123",
    }

    client.post("/auth/register", json=second_user_data)

    login_response = client.post(
        "/auth/login",
        data={
            "username": second_user_data["email"],
            "password": second_user_data["password"],
        },
    )

    second_user_headers = {
        "Authorization": f"Bearer {login_response.json()['access_token']}"
    }

    second_application = client.post(
        f"/applications/{scholarship_id}",
        headers=second_user_headers,
    )
    assert second_application.status_code == 201

    response = client.get(
        "/applications/me",
        headers=first_user_headers,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["id"] == first_application.json()["id"]


@pytest.mark.parametrize("invalid_status", ["submitted", "withdrawn"])
def test_admin_cannot_set_invalid_review_status(client, invalid_status):
    user_headers = get_regular_user_headers(client)
    scholarship_id = create_test_scholarship(client)

    application_response = client.post(
        f"/applications/{scholarship_id}",
        headers=user_headers,
    )
    assert application_response.status_code == 201

    application_id = application_response.json()["id"]

    response = client.patch(
        f"/applications/admin/{application_id}/status",
        json={"status": invalid_status},
    )

    assert response.status_code == 400
