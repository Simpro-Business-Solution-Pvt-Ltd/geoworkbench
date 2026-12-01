"""Shared authentication dependencies for the GeoWorkbench API.

These are the common enforcement boundary for protected route families.
Every protected router applies ``current_user`` at the router level so no
route can be reached without a valid session unless it is explicitly part of
the public authentication surface (login, Entra, mobile sign-in, health).
"""

from fastapi import Depends, Header, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.domains.auth import service


def bearer_token(authorization: str | None) -> str:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    return authorization.split(" ", 1)[1].strip()


def current_user(
    authorization: str | None = Header(default=None),
    db: Session = Depends(get_db),
):
    """Require a valid bearer session and return the authenticated user."""
    try:
        user, _ = service.get_session(db, bearer_token(authorization))
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    return user


def admin_user(user=Depends(current_user)):
    """Require the authenticated user to hold the system admin role."""
    try:
        service.require_admin(user)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    return user
