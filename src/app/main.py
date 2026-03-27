import os
import json
import datetime
from flask import Flask, jsonify, request

app = Flask(__name__)

ENV = os.environ.get("ENV", "dev")
BUCKET_NAME = os.environ.get("BUCKET_NAME", "unknown")


@app.route("/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "infra-platform-app",
        "environment": ENV,
        "timestamp": datetime.datetime.utcnow().isoformat(),
    })


@app.route("/data", methods=["GET"])
def get_data():
    return jsonify({
        "items": [
            {"id": "1", "name": "Sample Item 1", "created": "2024-01-15T10:00:00Z"},
            {"id": "2", "name": "Sample Item 2", "created": "2024-01-15T11:00:00Z"},
        ],
        "count": 2,
        "bucket": BUCKET_NAME,
    })


@app.route("/data", methods=["POST"])
def create_data():
    body = request.get_json(silent=True) or {}
    item = {
        "id": str(int(datetime.datetime.utcnow().timestamp())),
        "name": body.get("name", "Unnamed"),
        "created": datetime.datetime.utcnow().isoformat(),
    }
    return jsonify({"message": "created", "item": item}), 201


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=(ENV == "dev"))
