include "root" {
  path = find_in_parent_folders("root.hcl")
}

locals {
  env = read_terragrunt_config(find_in_parent_folders("env.hcl")).locals
}

terraform {
  source = "${get_repo_root()}/infra/modules/github-oidc"
}

inputs = {
  github_repo  = local.env.github_repo
  role_name    = "shopflow-dev-github-actions"
  allowed_refs = ["ref:refs/heads/main", "environment:dev"]
}
