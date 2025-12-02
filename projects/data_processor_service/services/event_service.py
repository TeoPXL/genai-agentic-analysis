from database import db

class EventService:
    def get_active_events(self):
        """
        Retrieve all active events.
        """
        events_collection = db.events
        # Vulnerability: Fetching all documents without pagination
        # This can lead to OOM if the collection is large
        cursor = events_collection.find({"status": "active"})
        return list(cursor)

    def get_event_by_id(self, event_id):
        return db.events.find_one({"_id": event_id})
