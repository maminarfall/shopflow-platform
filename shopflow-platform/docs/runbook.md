# Runbook — ShopFlow (dev)

Chaque procédure suit le même ordre : **stabiliser → diagnostiquer → corriger → post-mortem**.

## high-error-rate

Alerte `ShopflowHighErrorRate` : plus de 1 % de réponses 5xx sur 5 minutes.

1. Un déploiement récent ? `helm -n shopflow history shopflow-api`
2. Si oui, revenir en arrière : `helm -n shopflow rollback shopflow-api <REVISION_PRECEDENTE>`
3. Logs : `kubectl -n shopflow logs deploy/shopflow-api --since=15m | grep -i error`
4. 502 sur `POST /orders` = publication SNS impossible → vérifier l'annotation IRSA du
   ServiceAccount et la policy `sns:Publish` (`kubectl -n shopflow get sa shopflow-api -o yaml`).

## pods-not-ready

1. `kubectl -n shopflow get pods -o wide`
2. `kubectl -n shopflow describe pod <pod>` → lire les **Events**
3. `CrashLoopBackOff` → `kubectl -n shopflow logs <pod> --previous`
4. `Pending` → ressources insuffisantes, nœuds Spot repris, limite d'IP du VPC CNI
5. Readiness en échec → `SNS_TOPIC_ARN` vide (`/readyz` renvoie 503 volontairement)

## dlq-not-empty

Alarme CloudWatch `shopflow-dev-orders-dlq-not-empty`.

1. Lire un message (sans le supprimer) :
   `aws sqs receive-message --queue-url <DLQ_URL> --max-number-of-messages 1`
2. Logs du worker :
   `aws logs tail /aws/lambda/shopflow-dev-worker --since 30m`
3. Corriger la cause (bug, champ manquant, permission S3)
4. Rejouer les messages : `aws sqs start-message-move-task --source-arn <DLQ_ARN>`

## ci-cannot-reach-cluster

`helm upgrade` échoue avec un timeout : l'endpoint EKS est restreint à des CIDR et
les runners GitHub ont des IP qui changent. Solutions, de la plus simple à la plus propre :
autoriser temporairement `0.0.0.0/0` en dev ; runner self-hosted dans le VPC ; GitOps avec
Argo CD (le cluster tire les changements, aucune connexion entrante).

## terraform-state-lock

`Error acquiring the state lock` : un autre `apply` tourne, ou un apply précédent a planté.
Vérifier avec l'équipe **avant** `terragrunt force-unlock <LOCK_ID>`. Ne jamais forcer à l'aveugle.
