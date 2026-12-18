# Cost management plan

**Target:** $0–5/month incremental AWS spend. This is a goal, not a hard cap. Free-tier eligibility, credits, region, settings and existing account usage vary. [AWS charges usage beyond applicable offers or credits](https://docs.aws.amazon.com/awsaccountbilling/latest/aboutv2/free-tier.html).

## Before approved deployment

1. Record region, baseline spend, available credits/free-tier eligibility and current service pricing without putting account identifiers in the repository.
2. Verify existing billing alerts. With approval for the account change, configure a $5 monthly budget with actual and forecast alerts and consider an earlier $1–2 alert. [AWS Budgets data and alerts can lag](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html); they cannot prevent charges.
3. Estimate expected and accidental-high usage for API Gateway, Lambda, Cognito, DynamoDB, S3, CloudWatch, CloudTrail and test traffic.
4. Review Terraform plan, resource inventory, tags and teardown commands. Obtain explicit approval before cloud mutation.

## Controls

- Prefer short-lived, single-region serverless resources. Avoid NAT gateways, load balancers, managed databases and always-on compute.
- Use small synthetic files, low test volumes, bounded API/Lambda settings where practical, and rate-limited ZAP.
- Set short CloudWatch retention and do not log document bodies. Cost-review CloudTrail data events before enabling them.
- Tag resources with project and teardown date. Use S3 lifecycle cleanup if it fits the test.
- Check cost after deployment and DAST; stop tests and tear down if spending trends over target.
- After teardown, verify API Gateway, Lambda, Cognito, DynamoDB, S3 objects/bucket, logs, trail artifacts and IAM roles. Check billing again later for delayed charges.

A public endpoint or unbounded scanner can create request and logging costs even with little stored data.

## TASK-009 Oregon estimate

This task uses no AWS resources. Estimated AWS spend is $0. For a future 30-day lab, the following USD estimates use public us-west-2 price files checked 2026-12-17, with no credits assumed. Storage columns use monthly averages. Request counts include retries.

| Resource and price | Expected | Accidental high usage |
| --- | --- | --- |
| [S3 Standard](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/us-west-2/index.json) $0.023/GB-month, $0.005/1k PUT, $0.0004/1k GET | 0.1 GB, 1k PUT, 5k GET = $0.0093 | 100 GB, 1M PUT, 10M GET = $11.30 |
| [DynamoDB](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonDynamoDB/current/us-west-2/index.json) $0.625/M writes, $0.125/M reads, $0.25/GB-month beyond included storage | 2k write units, 10k read units, 0.01 GB at marginal rate ≈ $0.005 | 2M write units, 10M read units, 1 GB at marginal rate = $2.75 |
| [CloudWatch Logs](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonCloudWatch/current/us-west-2/index.json) $0.50/GB ingestion and $0.03/GB-month retained | 0.01 GB ingested, 0.003 GB retained ≈ $0.0051 | 20 GB ingested, 5 GB retained = $10.15 |

Storage and log subtotal ≈ **$0.02/month expected or $24.20 high**. IAM role and inline policy carry no separate charge. Excludes applicable KMS requests, network egress, future backend versions and locks, compute, authentication, API, audit trails and taxes. Reprice those before approval. The [five read and five write unit targets per second](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/on-demand-capacity-mode-max-throughput.html) are best effort. They do not limit S3, logs or total spend.

Before deployment verify region, account eligibility, alerts, tags, budget and teardown owner. Require owner document count and byte quotas, bounded pagination, rate limits, concurrency limits, JWT verification, idempotency and partial-write/delete recovery. Stop ingress and tests on unexpected growth. No paid security service assumed.

For approved teardown stop writers, reconcile metadata and objects, empty only the identified document bucket and abort incomplete uploads. Review the destruction plan privately. Remove the bucket and its five controls (policy, ownership, encryption, lifecycle, public access block), metadata table, inline policy, runtime role and log group. Verify inventory and delayed billing. Retire state separately per ADR-013.
