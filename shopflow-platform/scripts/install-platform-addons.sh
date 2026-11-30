#!/usr/bin/env bash
# Installs cluster add-ons after `terragrunt run-all apply` (sprint 3 and 5).
# Usage: ./scripts/install-platform-addons.sh <cluster_name> <lb_controller_role_arn>
set -euo pipefail

CLUSTER_NAME="${1:?cluster name required}"
LB_ROLE_ARN="${2:?lb controller role arn required (terragrunt output lb_controller_role_arn)}"
REGION="${AWS_REGION:-us-east-1}"

echo "==> kubeconfig for ${CLUSTER_NAME}"
aws eks update-kubeconfig --name "$CLUSTER_NAME" --region "$REGION"

VPC_ID=$(aws eks describe-cluster --name "$CLUSTER_NAME" --region "$REGION" \
  --query 'cluster.resourcesVpcConfig.vpcId' --output text)

echo "==> Helm repositories"
helm repo add eks https://aws.github.io/eks-charts
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add metrics-server https://kubernetes-sigs.github.io/metrics-server/
helm repo update

echo "==> metrics-server (needed by the HPA)"
helm upgrade --install metrics-server metrics-server/metrics-server \
  --namespace kube-system --wait

echo "==> AWS Load Balancer Controller (Ingress -> ALB)"
helm upgrade --install aws-load-balancer-controller eks/aws-load-balancer-controller \
  --namespace kube-system \
  --set clusterName="$CLUSTER_NAME" \
  --set region="$REGION" \
  --set vpcId="$VPC_ID" \
  --set serviceAccount.create=true \
  --set serviceAccount.name=aws-load-balancer-controller \
  --set serviceAccount.annotations."eks\.amazonaws\.com/role-arn"="$LB_ROLE_ARN" \
  --wait

echo "==> kube-prometheus-stack (Prometheus, Grafana, Alertmanager)"
helm upgrade --install monitoring prometheus-community/kube-prometheus-stack \
  --namespace monitoring --create-namespace \
  -f "$(dirname "$0")/../monitoring/kube-prometheus-values.yaml" \
  --wait --timeout 10m

echo "==> Application namespace"
kubectl create namespace shopflow --dry-run=client -o yaml | kubectl apply -f -

echo "Done. Grafana password:"
echo "  kubectl -n monitoring get secret monitoring-grafana -o jsonpath='{.data.admin-password}' | base64 -d"
