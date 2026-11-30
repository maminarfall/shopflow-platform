variable "project" {
  type = string
}

variable "environment" {
  type = string
}

variable "lambda_source_dir" {
  description = "Absolute path to the worker/ folder"
  type        = string
}

variable "lambda_timeout" {
  type    = number
  default = 30
}

variable "oidc_provider_arn" {
  description = "EKS OIDC provider ARN (output of eks module)"
  type        = string
}

variable "app_namespace" {
  type    = string
  default = "shopflow"
}

variable "alarm_sns_arns" {
  description = "Where alarms are sent (e.g. an SNS topic with an email subscription)"
  type        = list(string)
  default     = []
}

variable "tags" {
  type    = map(string)
  default = {}
}
