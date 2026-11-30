include "root" {
  path = find_in_parent_folders("root.hcl")
}

terraform {
  source = "${get_repo_root()}/infra/modules/network"
}

inputs = {
  vpc_cidr           = "10.10.0.0/16"
  az_count           = 2
  single_nat_gateway = true # dev: 1 NAT (~$33/month) instead of 2
}
