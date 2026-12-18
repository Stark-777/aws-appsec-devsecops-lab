# SecureDocs offline storage foundation

Use the [Terraform 1.17.3 release](https://releases.hashicorp.com/terraform/1.17.3/) for your OS and architecture. Verify the ZIP against SHA256SUMS before extracting terraform onto PATH. Use Git, Bash and Python 3.12. Start at repository root on a clean machine without AWS profiles, credentials, instance roles or container credentials. Package installation and provider initialization require network access. Validation uses local files and a simulated provider.

```bash
work=$(mktemp -d)
python3.12 -m venv "$work/env"
"$work/env/bin/pip" install checkov==3.4.15
export PATH="$work/env/bin:$PATH" RUNNER_TEMP="$work"
export AWS_EC2_METADATA_DISABLED=true CHECKPOINT_DISABLE=1
bash scripts/test-terraform-ignore.sh
python3 scripts/check-iac.py
cd infrastructure/terraform
terraform fmt -check -recursive
terraform init -backend=false -lockfile=readonly -input=false
terraform validate
terraform test
```

The lockfile pins hashicorp/aws 6.75.0. Review changes to provider hashes and test files before execution. Both test runs use mock_provider and plan mode. Never run a live plan or apply as part of this workflow. See [state and exceptions](../../docs/security-decisions.md#adr-013--state-and-runtime-boundaries) and [inventory and costs](../../docs/cost-management.md).

The defaults are lab and us-west-2. Prefix every server-generated S3 key with documents/. The API must use a verified subject for every ownerId and canonical UUID for documentId. Use Query with the owner's partition for lists. Require conditional writes and deletes and verify metadata before object access. The role spans owners. It cannot enforce this binding. Only a future restricted deployment principal may pass this role to the intended function.

When upgrading the provider, regenerate and review both platform checksums with `terraform providers lock -platform=linux_amd64 -platform=darwin_amd64`. The first Linux run failed validation with only the Mac unpacked provider checksum. Keep read-only initialization in CI and explicitly lock additional developer platforms before use.
