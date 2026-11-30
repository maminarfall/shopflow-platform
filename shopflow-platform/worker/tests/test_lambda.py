import json
import os
import sys

import boto3
import pytest
from moto import mock_aws

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import lambda_function as lf  # noqa: E402

ORDER = {"order_id": "o-1", "customer_id": "c-1", "items": [], "total": 10.0}


@pytest.fixture
def bucket(monkeypatch):
    with mock_aws():
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="receipts-test")
        monkeypatch.setattr(lf, "RECEIPTS_BUCKET", "receipts-test")
        monkeypatch.setattr(lf, "_s3", None)
        yield s3


def sqs_record(msg_id, payload):
    return {"messageId": msg_id, "body": json.dumps({"Message": json.dumps(payload)})}


def test_valid_order_writes_receipt(bucket):
    result = lf.handler({"Records": [sqs_record("m1", ORDER)]}, None)
    assert result == {"batchItemFailures": []}
    obj = bucket.get_object(Bucket="receipts-test", Key="receipts/c-1/o-1.json")
    assert json.loads(obj["Body"].read())["status"] == "processed"


def test_partial_batch_failure(bucket):
    bad = {"order_id": "o-2"}
    result = lf.handler(
        {"Records": [sqs_record("ok", ORDER), sqs_record("ko", bad)]}, None
    )
    assert result == {"batchItemFailures": [{"itemIdentifier": "ko"}]}
