locals {
  environment = "dev"
  region      = "us-east-1"

  # Replace with your public IP (curl ifconfig.me) + /32. GitHub-hosted runners
  # have changing IPs: see docs/runbook.md ("CI cannot reach the cluster").
  api_allowed_cidrs = ["0.0.0.0/0"] # TODO sprint 6: restrict

  github_repo = "CHANGE-ME/shopflow-platform"
}
