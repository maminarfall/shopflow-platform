"""ShopFlow order worker (AWS Lambda, triggered by SQS).

For each SQS record: unwrap the SNS envelope, validate the order,
write a receipt to S3. Uses partial batch responses so that only the
failed messages are retried (and land in the DLQ after maxReceiveCount).
"""

import json
import logging
import os

import boto3

log = logging.getLogger()
log.setLevel(os.getenv("LOG_LEVEL", "INFO"))

RECEIPTS_BUCKET = os.environ.get("RECEIPTS_BUCKET", "")
_s3 = None


def s3():
    global _s3
    if _s3 is None:
        _s3 = boto3.client("s3")
    return _s3


def process_order(order: dict) -> str:
    required = ("order_id", "customer_id", "items", "total")
    missing = [k for k in required if k not in order]
    if missing:
        raise ValueError(f"missing fields: {missing}")

    key = f"receipts/{order['customer_id']}/{order['order_id']}.json"
    receipt = {**order, "status": "processed"}
    s3().put_object(
        Bucket=RECEIPTS_BUCKET,
        Key=key,
        Body=json.dumps(receipt).encode(),
        ContentType="application/json",
        ServerSideEncryption="AES256",
    )
    return key


def handler(event, context):
    failures = []
    for record in event.get("Records", []):
        msg_id = record["messageId"]
        try:
            body = json.loads(record["body"])
            # SNS -> SQS without raw delivery wraps the payload in "Message"
            order = json.loads(body["Message"]) if "Message" in body else body
            key = process_order(order)
            log.info(json.dumps({"event": "order_processed", "key": key}))
        except Exception as exc:  # noqa: BLE001 - report every failure to SQS
            log.error(json.dumps({"event": "order_failed", "id": msg_id, "error": str(exc)}))
            failures.append({"itemIdentifier": msg_id})
    return {"batchItemFailures": failures}
