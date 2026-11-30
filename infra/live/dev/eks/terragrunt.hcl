include "root" {
  path = find_in_parent_folders("root.hcl")
}

locals {
  env = read_terragrunt_config(find_in_parent_folders("env.hcl")).locals
}

terraform {
  source = "${get_repo_root()}/infra/modules/eks"
}

dependency "network" {
  config_path = "../network"
  mock_outputs = {
    vpc_id             = "vpc-00000000"
    private_subnet_ids = ["subnet-00000001", "subnet-00000002"]
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan"]
}

dependency "github_oidc" {
  config_path = "../github-oidc"
  mock_outputs = {
    role_arn = "arn:aws:iam::123456789012:role/mock"
  }
  mock_outputs_allowed_terraform_commands = ["validate", "plan"]
}

inputs = {
  vpc_id              = dependency.network.outputs.vpc_id
  private_subnet_ids  = dependency.network.outputs.private_subnet_ids
  api_allowed_cidrs   = local.env.api_allowed_cidrs
  kubernetes_version  = "1.34" # verify it is in EKS *standard* support
  node_instance_types = ["t3.medium", "t3a.medium"]
  node_capacity_type  = "SPOT" # dev only
  node_min            = 2
  node_max            = 3
  node_desired        = 2
  ci_role_arn         = dependency.github_oidc.outputs.role_arn
  ci_namespaces       = ["shopflow"]
}
