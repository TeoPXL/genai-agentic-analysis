from flask import Flask
from config import Config
from routes.event_routes import event_bp

app = Flask(__name__)
app.config.from_object(Config)

app.register_blueprint(event_bp, url_prefix='/api/v1/events')

if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)
