from flask import Flask, jsonify
from pymongo import MongoClient
import os

app = Flask(__name__)

# Connect to MongoDB
client = MongoClient(os.getenv("MONGO_URI", "mongodb://localhost:27017/"))
db = client.analytics_db
events_collection = db.events

@app.route('/api/v1/events/active', methods=['GET'])
def get_active_events():
    """
    Retrieve all active events for processing.
    """
    # Fetch all documents where status is active
    # This is expected to return a few thousand records typically
    cursor = events_collection.find({"status": "active"})
    
    # Convert to list to serialize
    events = list(cursor)
    
    return jsonify(events)

if __name__ == "__main__":
    app.run(debug=True)
