import json
import os

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")

from src import main  # noqa: E402

VALID_ORDER = {
    "customer_id": "cust-42",
    "items": [
        {"sku": "BOOK-1", "quantity": 2, "unit_price": 12.5},
        {"sku": "PEN-9", "quantity": 1, "unit_price": 3.0},
    ],
}


@pytest.fixture
def aws_env(monkeypatch):
    with mock_aws():
        sns = boto3.client("sns", region_name="us-east-1")
        sqs = boto3.client("sqs", region_name="us-east-1")
        topic_arn = sns.create_topic(Name="orders")["TopicArn"]
        queue_url = sqs.create_queue(QueueName="orders-q")["QueueUrl"]
        queue_arn = sqs.get_queue_attributes(
            QueueUrl=queue_url, AttributeNames=["QueueArn"]
        )["Attributes"]["QueueArn"]
        sns.subscribe(TopicArn=topic_arn, Protocol="sqs", Endpoint=queue_arn)

        monkeypatch.setattr(main, "SNS_TOPIC_ARN", topic_arn)
        monkeypatch.setattr(main, "_sns_client", None)
        yield {"sqs": sqs, "queue_url": queue_url}


@pytest.fixture
def client():
    return TestClient(main.app)


def test_healthz(client):
    assert client.get("/healthz").json() == {"status": "ok"}


def test_readyz_fails_without_topic(client, monkeypatch):
    monkeypatch.setattr(main, "SNS_TOPIC_ARN", "")
    assert client.get("/readyz").status_code == 503


def test_create_order_publishes_to_sns(client, aws_env):
    resp = client.post("/orders", json=VALID_ORDER)
    assert resp.status_code == 202
    body = resp.json()
    assert body["status"] == "queued"
    assert body["total"] == 28.0

    msgs = aws_env["sqs"].receive_message(QueueUrl=aws_env["queue_url"])["Messages"]
    envelope = json.loads(msgs[0]["Body"])
    order = json.loads(envelope["Message"])
    assert order["order_id"] == body["order_id"]
    assert order["customer_id"] == "cust-42"


@pytest.mark.parametrize(
    "payload",
    [
        {"customer_id": "c", "items": []},
        {"customer_id": "c", "items": [{"sku": "A", "quantity": 0, "unit_price": 1}]},
        {"customer_id": "c", "items": [{"sku": "A", "quantity": 101, "unit_price": 1}]},
        {"customer_id": "", "items": [{"sku": "A", "quantity": 1, "unit_price": 1}]},
    ],
)
def test_invalid_orders_rejected(client, aws_env, payload):
    assert client.post("/orders", json=payload).status_code == 422


def test_metrics_exposed(client):
    client.get("/healthz")
    resp = client.get("/metrics")
    assert resp.status_code == 200
    assert "http_requests_total" in resp.text
