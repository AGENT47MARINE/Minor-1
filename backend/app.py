import logging

from flask import Flask, jsonify
from flask_cors import CORS

from config import Config
from routes.live import live_bp


def create_app():
    app = Flask(__name__)
    # Only the local dashboard may read the camera video.
    CORS(app, origins=[r"http://localhost:\d+", r"http://127\.0\.0\.1:\d+"])
    app.register_blueprint(live_bp, url_prefix="/api")

    @app.get("/")
    def index():
        return jsonify(status="Watchr backend is running")

    return app


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    print(f"Watchr backend: http://localhost:{Config.PORT}")
    create_app().run(host=Config.HOST, port=Config.PORT, threaded=True)
