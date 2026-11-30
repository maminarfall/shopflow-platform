# ShopFlow Platform — Order processing on AWS EKS

Production-style platform for an order API: **Terraform + Terragrunt** for multi-environment
infrastructure, **EKS + Helm** for the API, **SNS → SQS → Lambda** for asynchronous processing,
**GitHub Actions with OIDC** for keyless CI/CD, **Prometheus + Grafana** for SLO-based alerting.

> Built by Ndeye Fall as a portfolio project. Replace this line with your architecture diagram
> (`docs/architecture.png`) and screenshots of the pipeline and the Grafana dashboard.

## Architecture

```
Client ──> Route 53 / ALB ──> EKS (shopflow-api pods, 2+ AZs) ──publish──> SNS
                                        │                                  │
                                   Prometheus/Grafana                     SQS ──(3 failures)──> DLQ
                                                                           │
                                                                    Lambda worker ──> S3 receipts
GitHub ──push──> Actions: test → Trivy → ECR (tag = SHA) → helm upgrade --atomic → smoke test
```

## Repository layout

| Path | Content |
| --- | --- |
| `app/` | FastAPI orders API, Dockerfile (multi-stage, non-root), unit tests |
| `worker/` | Lambda consuming SQS, partial batch failures, unit tests |
| `helm/shopflow-api/` | Chart: Deployment, Service, Ingress (ALB), HPA, PDB, ServiceMonitor |
| `infra/bootstrap/` | One-time S3 bucket for Terraform state |
| `infra/modules/` | Reusable modules: network, eks, ecr, messaging, github-oidc |
| `infra/live/<env>/` | Terragrunt configuration per environment |
| `monitoring/` | kube-prometheus-stack values, PrometheusRule alerts |
| `scripts/` | Add-on install, end-to-end smoke test, teardown |
| `docs/` | Runbook |

## Prerequisites

AWS account with admin rights for the bootstrap, AWS CLI v2, Terraform ≥ 1.10,
Terragrunt ≥ 0.77, kubectl, Helm 3, Docker, Python 3.12.

## Quick start (dev)

```bash
# 0. Tests locally
pip install -r app/requirements-dev.txt
(cd app && pytest -q) && (cd worker && pytest -q)

# 1. State bucket (once per account)
cd infra/bootstrap
terraform init
terraform apply -var="bucket_name=shopflow-tfstate-$(aws sts get-caller-identity --query Account --output text)"

# 2. Edit infra/live/dev/env.hcl (github_repo, api_allowed_cidrs), then:
cd ../live/dev
terragrunt run-all plan
terragrunt run-all apply

# 3. Cluster add-ons (LB controller, metrics-server, monitoring)
LB_ROLE=$(cd eks && terragrunt output -raw lb_controller_role_arn)
../../../scripts/install-platform-addons.sh shopflow-dev "$LB_ROLE"

# 4. GitHub: Settings > Environments > dev > variables
#    AWS_CI_ROLE_ARN, EKS_CLUSTER_NAME, API_ROLE_ARN, SNS_TOPIC_ARN  (from terragrunt output)
#    Push to main -> the pipeline deploys.

# 5. End-to-end test
ALB=$(kubectl -n shopflow get ingress shopflow-api -o jsonpath='{.status.loadBalancer.ingress[0].hostname}')
BUCKET=$(cd messaging && terragrunt output -raw receipts_bucket)
../../../scripts/smoke-test.sh "$ALB" "$BUCKET"
```

## Cost and teardown

Dev costs roughly **$5–7 per day** while running (EKS control plane, 1 NAT gateway,
2 Spot t3.medium nodes, ALB). Destroy it at the end of every session:

```bash
./scripts/destroy-dev.sh
```

## Security choices

- No AWS access keys anywhere: GitHub OIDC for CI, IRSA for pods, IAM role for Lambda.
- Least-privilege policies (`sns:Publish` on one topic, `s3:PutObject` on one prefix).
- Immutable ECR tags (commit SHA), scan on push + Trivy gate in CI.
- Pods run as non-root with a read-only root filesystem and all capabilities dropped.
- Encrypted state, queues, topic and buckets; public access blocked on S3.

## Runbook

See [docs/runbook.md](docs/runbook.md).
