"""Etkinlikler API uç noktaları."""
from flask import Blueprint, request

from backend.models.event import Event
from backend.utils.responses import success_response

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


def _serialize_event(ev):
    return {
        "id": ev.id,
        "title": ev.title,
        "description": ev.description or "",
        "location": ev.location or "",
        "event_date": ev.event_date.isoformat() if getattr(ev, "event_date", None) else None,
        "status": getattr(ev, "status", "upcoming"),
    }


@events_bp.get("")
def list_events():
    status_filter = (request.args.get("status") or "").strip()
    query = Event.query
    if status_filter and hasattr(Event, "status"):
        query = query.filter(Event.status == status_filter)
    events = query.order_by(Event.event_date.asc()).all()
    return success_response(data={"events": [_serialize_event(e) for e in events]})
