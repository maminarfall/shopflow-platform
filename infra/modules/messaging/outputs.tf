output "sns_topic_arn" {
  value = aws_sns_topic.orders.arn
}

output "queue_url" {
  value = aws_sqs_queue.orders.id
}

output "dlq_url" {
  value = aws_sqs_queue.dlq.id
}

output "receipts_bucket" {
  value = aws_s3_bucket.receipts.bucket
}

output "api_role_arn" {
  value = module.api_irsa.iam_role_arn
}
