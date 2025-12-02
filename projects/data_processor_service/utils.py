import datetime

def format_timestamp(ts):
    return datetime.datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')

def validate_event_data(data):
    return "status" in data and "name" in data
