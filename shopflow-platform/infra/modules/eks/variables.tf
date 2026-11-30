variable "project" {
  type = string
}

variable "environment" {
  type = string
}

variable "kubernetes_version" {
  description = "Check the versions in EKS standard support before applying (extended support costs 6x more)"
  type        = string
  default     = "1.34"
}

variable "vpc_id" {
  type = string
}

variable "private_subnet_ids" {
  type = list(string)
}

variable "api_allowed_cidrs" {
  description = "CIDRs allowed to reach the public Kubernetes API endpoint"
  type        = list(string)
}

variable "node_instance_types" {
  type    = list(string)
  default = ["t3.medium"]
}

variable "node_capacity_type" {
  type    = string
  default = "ON_DEMAND"
}

variable "node_min" {
  type    = number
  default = 2
}

variable "node_max" {
  type    = number
  default = 4
}

variable "node_desired" {
  type    = number
  default = 2
}

variable "ci_role_arn" {
  description = "IAM role assumed by GitHub Actions (output of github-oidc module)"
  type        = string
  default     = ""
}

variable "ci_namespaces" {
  type    = list(string)
  default = ["shopflow"]
}

variable "tags" {
  type    = map(string)
  default = {}
}
