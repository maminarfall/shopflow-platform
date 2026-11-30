#!/usr/bin/env bash
# End-to-end test: API -> SNS -> SQS -> Lambda -> S3
# Usage: ./scripts/smoke-test.sh <alb_dns_name> <receipts_bucket>
set -euo pipefail

ALB="${1:?ALB DNS name required (kubectl -n shopflow get ingress)}"
BUCKET="${2:?receipts bucket required (terragrunt output receipts_bucket)}"

echo "==> readiness"
curl -fsS "http://${ALB}/readyz"; echo

echo "==> create order"
RESP=$(curl -fsS -X POST "http://${ALB}/orders" \
  -H 'Content-Type: application/json' \
  -d '{"customer_id":"smoke-test","items":[{"sku":"TEST-1","quantity":1,"unit_price":9.99}]}')
echo "$RESP"
ORDER_ID=$(echo "$RESP" | python3 -c 'import sys, json; print(json.load(sys.stdin)["order_id"])')

echo "==> waiting for receipt s3://${BUCKET}/receipts/smoke-test/${ORDER_ID}.json"
for i in $(seq 1 12); do
  if aws s3api head-object --bucket "$BUCKET" --key "receipts/smoke-test/${ORDER_ID}.json" >/dev/null 2>&1; then
    echo "OK: receipt found after $((i * 5))s - end-to-end flow works"
    exit 0
  fi
  sleep 5
done
echo "FAIL: no receipt after 60s - check the worker logs and the DLQ (docs/runbook.md)" >&2
exit 1
