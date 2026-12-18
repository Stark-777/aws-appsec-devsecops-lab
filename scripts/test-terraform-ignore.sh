#!/usr/bin/env bash
set -eu
root=infrastructure/terraform
for name in terraform.tfstate terraform.tfstate.backup .terraform/terraform.tfstate .terraform/providers/file saved.tfplan saved.plan saved.plan.json plan.json tfplan.binary terraform.tfvars dev.auto.tfvars dev.auto.tfvars.json secret.tfbackend crash.42.log .terraformrc terraform.rc .terraform.d/credentials.tfrc.json override.tf .aws/credentials; do
  git check-ignore -q --no-index "$root/$name" || { echo "Unprotected $name"; exit 1; }
done
for name in .terraform.lock.hcl main.tf tests/storage.tftest.hcl; do
  code=0
  git check-ignore -q --no-index "$root/$name" || code=$?
  test "$code" = 1 || exit 1
done
echo 'Terraform ignore checks passed'
