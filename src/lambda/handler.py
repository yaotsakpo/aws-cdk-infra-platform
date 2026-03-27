import json
import os
import datetime


BUCKET_NAME = os.environ.get("BUCKET_NAME", "unknown")
ENV = os.environ.get("ENV", "dev")


def lambda_handler(event, context):
    http_method = event.get("httpMethod", "GET")
    path = event.get("path", "/")

    if path == "/health":
        return _response(200, {
            "status": "healthy",
            "service": "infra-platform-lambda",
            "environment": ENV,
            "timestamp": datetime.datetime.utcnow().isoformat(),
        })

    if path == "/data" and http_method == "GET":
        return _response(200, {
            "items": [
                {"id": "1", "name": "Sample Item 1", "source": "lambda"},
                {"id": "2", "name": "Sample Item 2", "source": "lambda"},
            ],
            "count": 2,
            "bucket": BUCKET_NAME,
        })

    if path == "/data" and http_method == "POST":
        body = json.loads(event.get("body", "{}") or "{}")
        item = {
            "id": str(int(datetime.datetime.utcnow().timestamp())),
            "name": body.get("name", "Unnamed"),
            "created": datetime.datetime.utcnow().isoformat(),
            "source": "lambda",
        }
        return _response(201, {"message": "created", "item": item})

    if path.startswith("/data/"):
        item_id = path.split("/")[-1]
        return _response(200, {
            "id": item_id,
            "name": f"Item {item_id}",
            "source": "lambda",
        })

    return _response(404, {"error": "Not found"})


def _response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
        },
        "body": json.dumps(body),
    }
