# prod — exercice du sprint 6

Ne pas copier-coller `dev/` sans réfléchir. Créez `prod/` en appliquant ces différences,
puis justifiez chacune dans `docs/architecture.md` :

| Paramètre | dev | prod |
| --- | --- | --- |
| `vpc_cidr` | 10.10.0.0/16 | 10.20.0.0/16 (pas de chevauchement → peering possible) |
| `single_nat_gateway` | true | false (1 NAT par AZ) |
| `node_capacity_type` | SPOT | ON_DEMAND |
| `node_min` / `node_max` | 2 / 3 | 3 / 6 |
| `api_allowed_cidrs` | large | IP du bureau + runners uniquement |
| `allowed_refs` (OIDC) | main | `environment:prod` (approbation GitHub obligatoire) |
| Bucket receipts | `force_destroy` | protégé (`force_destroy = false`) |

Le déploiement prod n'est autorisé qu'après une approbation dans GitHub Environments.
