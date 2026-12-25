"""Gönüllülük etkinlikleri."""
from flask import Blueprint, request
from sqlalchemy import select

from backend.extensions import db
from backend.models import Event
from backend.utils.responses import success_response
from backend.utils.serializers import event_data

events_bp = Blueprint("events", __name__, url_prefix="/api/events")


@events_bp.get("")
def list_events():
    query = select(Event).order_by(Event.event_date, Event.id)
    status = request.args.get("status", "").strip()
    if status:
        query = query.where(Event.status == status)
    events = db.session.scalars(query)
    return success_response({"events": [event_data(event) for event in events]})


@events_bp.get("/<int:event_id>")
def get_event(event_id):
    return success_response({"event": event_data(db.get_or_404(Event, event_id))})
