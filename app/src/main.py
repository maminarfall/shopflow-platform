"""ShopFlow Orders API.

POST /orders  -> validates an order and publishes it to SNS (async processing).
GET  /healthz -> liveness probe (process is alive).
GET  /readyz  -> readiness probe (config present, ready to receive traffic).
GET  /metrics -> Prometheus metrics (RED: rate, errors, duration).
"""

import json
import logging
import os
import time
import uuid
from datetime import datetime, timezone

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import FastAPI, HTTPException, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel, Field

logging.basicConfig(
    level=os.getenv("LOG_LEVEL", "INFO"),
    format='{"time":"%(asctime)s","level":"%(levelname)s","msg":"%(message)s"}',
)
log = logging.getLogger("shopflow-api")

APP_VERSION = os.getenv("APP_VERSION", "dev")
SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN", "")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

REQUESTS = Counter(
    "http_requests_total", "HTTP requests", ["method", "path", "status"]
)
LATENCY = Histogram(
    "http_request_duration_seconds", "HTTP request latency", ["method", "path"]
)
ORDERS_PUBLISHED = Counter("orders_published_total", "Orders published to SNS")

app = FastAPI(title="ShopFlow Orders API", version=APP_VERSION)

_sns_client = None


def get_sns():
    """Lazy SNS client: credentials come from IRSA on EKS, never from env keys."""
    global _sns_client
    if _sns_client is None:
        _sns_client = boto3.client("sns", region_name=AWS_REGION)
    return _sns_client


class OrderItem(BaseModel):
    sku: str = Field(min_length=1, max_length=64)
    quantity: int = Field(gt=0, le=100)
    unit_price: float = Field(gt=0)


class Order(BaseModel):
    customer_id: str = Field(min_length=1, max_length=64)
    items: list[OrderItem] = Field(min_length=1, max_length=50)


@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    start = time.perf_counter()
    response = await call_next(request)
    # Use the route template (e.g. /orders) to keep metric cardinality low.
    route = request.scope.get("route")
    path = route.path if route else "unmatched"
    LATENCY.labels(request.method, path).observe(time.perf_counter() - start)
    REQUESTS.labels(request.method, path, str(response.status_code)).inc()
    return response


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    if not SNS_TOPIC_ARN:
        raise HTTPException(status_code=503, detail="SNS_TOPIC_ARN not configured")
    return {"status": "ready", "version": APP_VERSION}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/orders", status_code=202)
def create_order(order: Order):
    if not SNS_TOPIC_ARN:
        raise HTTPException(status_code=503, detail="Service not configured")

    order_id = str(uuid.uuid4())
    total = round(sum(i.quantity * i.unit_price for i in order.items), 2)
    message = {
        "order_id": order_id,
        "customer_id": order.customer_id,
        "items": [i.model_dump() for i in order.items],
        "total": total,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        get_sns().publish(
            TopicArn=SNS_TOPIC_ARN,
            Message=json.dumps(message),
            MessageAttributes={
                "event_type": {"DataType": "String", "StringValue": "order.created"}
            },
        )
    except (BotoCoreError, ClientError) as exc:
        log.error("publish failed order_id=%s error=%s", order_id, exc)
        raise HTTPException(status_code=502, detail="Could not queue order") from exc

    ORDERS_PUBLISHED.inc()
    log.info("order queued order_id=%s total=%s", order_id, total)
    return {"order_id": order_id, "status": "queued", "total": total}
