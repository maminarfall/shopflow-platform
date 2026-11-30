#!/usr/bin/env bash
# Tears down the whole dev environment to stop AWS costs.
# DESTRUCTIVE: deletes the EKS cluster, VPC, queues and the receipts bucket of dev.
# The Terraform state bucket (infra/bootstrap) is kept on purpose.
set -euo pipefail

read -r -p "This deletes ALL dev resources. Type 'destroy-dev' to continue: " CONFIRM
[[ "$CONFIRM" == "destroy-dev" ]] || { echo "Aborted."; exit 1; }

# 1. Remove Kubernetes objects that created AWS resources outside Terraform
#    (the ALB is created by the LB controller - Terraform does not know it).
helm uninstall shopflow-api -n shopflow || true
echo "Waiting 60s for the ALB to be deleted..."
sleep 60
helm uninstall monitoring -n monitoring || true
helm uninstall aws-load-balancer-controller -n kube-system || true

# 2. Destroy infrastructure in reverse dependency order (Terragrunt handles it)
cd "$(dirname "$0")/../infra/live/dev"
terragrunt run-all destroy --terragrunt-non-interactive

echo "Dev destroyed. Check the console for leftovers: Load Balancers, EBS volumes, ENIs."
