"""Notification management and document workflow timeline API routes."""

from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, Body, Depends, HTTPException, Query, Request

from ml.src.api.dependencies.auth import ActorContext, enforce_beneficiary_scope, get_actor_context
from ml.src.api.schemas.requests import NotificationReadUpdateRequest
from ml.src.api.schemas.responses import (
    DocumentTimelineResponse,
    MarkAllReadResponse,
    NotificationListResponse,
    NotificationReadResponse,
    UnreadCountResponse,
)

router = APIRouter(prefix="/v1", tags=["Workflow & Notifications"])


def _scope_args(actor: ActorContext) -> dict:
    if actor.is_beneficiary:
        return {
            "recipient_role": "BENEFICIARY",
            "recipient_user_id": actor.beneficiary_ref_id,
            "beneficiary_ref_id": actor.beneficiary_ref_id,
        }
    return {
        "recipient_role": actor.role,
        "recipient_user_id": None,
        "beneficiary_ref_id": None,
    }


@router.get("/notifications", response_model=NotificationListResponse, summary="List persistent notifications for current actor")
def list_notifications(
    request: Request,
    unread_only: bool = Query(False),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: ActorContext = Depends(get_actor_context),
):
    store = request.app.state.services["store"]
    return store.list_notifications(**_scope_args(actor), unread_only=unread_only, limit=limit, offset=offset)


@router.get("/notifications/unread-count", response_model=UnreadCountResponse, summary="Count unread notifications for current actor")
def unread_notification_count(
    request: Request,
    actor: ActorContext = Depends(get_actor_context),
):
    store = request.app.state.services["store"]
    cnt = store.count_unread_notifications(**_scope_args(actor))
    return {"unread_count": cnt}


@router.patch("/notifications/{notification_id}/read", response_model=NotificationReadResponse, summary="Mark a notification as read or unread")
def mark_notification_read(
    notification_id: str,
    request: Request,
    body: Optional[NotificationReadUpdateRequest] = Body(default=None),
    actor: ActorContext = Depends(get_actor_context),
):
    svcs = request.app.state.services
    store = svcs["store"]
    workflow = svcs["workflow"]

    existing = store.get_notification(notification_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"Notification '{notification_id}' not found.")
    if not workflow.can_access_notification(actor, existing):
        raise HTTPException(status_code=403, detail="Access denied for this notification.")

    is_read = True if body is None else body.is_read
    now = datetime.now(timezone.utc).isoformat()
    updated = store.mark_notification_read(
        notification_id=notification_id,
        read_by=actor.actor_id,
        is_read=is_read,
        read_at=now if is_read else None,
    )
    return {
        "notification_id": updated["notification_id"],
        "is_read": updated["is_read"],
        "read_at": updated.get("read_at"),
        "read_by": updated.get("read_by"),
    }


@router.post("/notifications/read-all", response_model=MarkAllReadResponse, summary="Mark all unread notifications as read")
def mark_all_notifications_read(
    request: Request,
    actor: ActorContext = Depends(get_actor_context),
):
    store = request.app.state.services["store"]
    now = datetime.now(timezone.utc).isoformat()
    updated_count = store.mark_all_notifications_read(**_scope_args(actor), read_by=actor.actor_id, read_at=now)
    return {"updated_count": updated_count}


@router.get("/documents/{document_id}/timeline", response_model=DocumentTimelineResponse, summary="Retrieve chronological processing and review timeline")
def get_document_timeline(
    document_id: str,
    request: Request,
    actor: ActorContext = Depends(get_actor_context),
):
    svcs = request.app.state.services
    store = svcs["store"]
    workflow = svcs["workflow"]

    owner = store.get_document_owner(document_id)
    if owner is None:
        raise HTTPException(status_code=404, detail=f"Document '{document_id}' not found.")
    enforce_beneficiary_scope(actor, owner)

    timeline = workflow.get_document_timeline(document_id, include_internal=not actor.is_beneficiary)
    if timeline is None:
        raise HTTPException(status_code=404, detail=f"No timeline found for document '{document_id}'.")
    return timeline
