from flask import Blueprint, jsonify
from services.event_service import EventService

event_bp = Blueprint('events', __name__)
service = EventService()

@event_bp.route('/active', methods=['GET'])
def get_active():
    events = service.get_active_events()
    # Convert ObjectId to str for JSON serialization (simplified)
    for event in events:
        if '_id' in event:
            event['_id'] = str(event['_id'])
    return jsonify(events)
