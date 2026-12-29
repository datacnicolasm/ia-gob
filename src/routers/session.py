"""Rutas de simulación de vista de usuario para la demo."""

from __future__ import annotations

from fastapi import APIRouter, Form, HTTPException, Request
from fastapi.responses import RedirectResponse

from src.audit import record_event
from src.auth import get_user_context
from src.config import SIMULATION_COOKIE_NAME
from src.queries.users import get_user

router = APIRouter()


@router.post("/session/simulate")
def simulate_user(request: Request, simulated_email: str = Form(...)):
    """Cambia la vista efectiva si el actor puede simular usuarios."""
    user = get_user_context(request)
    if not user.can_simulate:
        raise HTTPException(status_code=403, detail="No puedes simular otra vista de usuario.")
    target = simulated_email.strip().lower()
    response = RedirectResponse(url="/", status_code=303)
    if not target or target == user.actor_email:
        response.delete_cookie(SIMULATION_COOKIE_NAME)
        record_event(
            actor_email=user.actor_email,
            effective_email=user.actor_email,
            action="simulate",
            detail="Se restauró la vista del usuario autenticado.",
        )
        return response
    if get_user(target) is None:
        raise HTTPException(status_code=400, detail="El usuario a simular no existe.")
    response.set_cookie(SIMULATION_COOKIE_NAME, target, httponly=True, samesite="lax")
    record_event(
        actor_email=user.actor_email,
        effective_email=target,
        action="simulate",
        detail=f"Vista simulada de {target}.",
    )
    return response
