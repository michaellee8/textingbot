"""Person management API endpoints.

Provides person creation, listing, and lookup by slug.
All endpoints are protected by JWT authentication.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from textingbot.api.deps import get_current_user, get_db
from textingbot.config import settings
from textingbot.db.queries import read_query
from textingbot.services.person_service import create_person

router = APIRouter(prefix="/persons", tags=["persons"])


class CreatePersonRequest(BaseModel):
    """Request body for creating a new person."""

    first_name: str
    app_name: str
    username: str
    display_name: str | None = None


class PersonResponse(BaseModel):
    """Response for a created or retrieved person."""

    slug: str
    display_name: str | None
    app_name: str | None = None


class PersonListItem(BaseModel):
    """Item in the person list response."""

    slug: str
    display_name: str | None


@router.post("", response_model=PersonResponse, status_code=status.HTTP_201_CREATED)
async def create_person_endpoint(
    body: CreatePersonRequest,
    db=Depends(get_db),
    _current_user: str = Depends(get_current_user),
):
    """Create a new person with dossier directory.

    Generates a unique slug from the first name, creates DB entries
    (persons, name mapping, contact management), and initializes
    the memory filesystem dossier.
    """
    result = create_person(
        conn=db,
        first_name=body.first_name,
        app_name=body.app_name,
        username=body.username,
        display_name=body.display_name,
        memory_root=settings.memory_root,
    )
    return PersonResponse(**result)


@router.get("/{slug}", response_model=PersonResponse)
async def get_person(
    slug: str,
    db=Depends(get_db),
    _current_user: str = Depends(get_current_user),
):
    """Get a person by their slug with current name mappings."""
    rows = read_query(
        db,
        "SELECT slug, display_name FROM persons WHERE slug = ?",
        (slug,),
    )

    if not rows:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Person '{slug}' not found",
        )

    person = rows[0]
    return PersonResponse(slug=person[0], display_name=person[1])


@router.get("", response_model=list[PersonListItem])
async def list_persons(
    db=Depends(get_db),
    _current_user: str = Depends(get_current_user),
):
    """List all persons with their slugs and display names."""
    rows = read_query(db, "SELECT slug, display_name FROM persons ORDER BY slug")
    return [PersonListItem(slug=row[0], display_name=row[1]) for row in rows]
