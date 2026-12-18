mock_provider "aws" {
  override_during = plan
  mock_resource "aws_s3_bucket" {
    defaults = { arn = "arn:aws:s3:::fixture" }
  }
  mock_resource "aws_dynamodb_table" {
    defaults = { arn = "arn:aws:dynamodb:us-west-2:000000000000:table/fixture" }
  }
  mock_resource "aws_cloudwatch_log_group" {
    defaults = { arn = "arn:aws:logs:us-west-2:000000000000:log-group:fixture" }
  }
}

run "private_storage" {
  command = plan
  assert {
    condition = alltrue([
      aws_s3_bucket_public_access_block.documents.block_public_acls,
      aws_s3_bucket_public_access_block.documents.ignore_public_acls,
      aws_s3_bucket_public_access_block.documents.block_public_policy,
      aws_s3_bucket_public_access_block.documents.restrict_public_buckets,
      !aws_s3_bucket.documents.force_destroy,
      one(aws_s3_bucket_ownership_controls.documents.rule).object_ownership == "BucketOwnerEnforced",
      one(one(aws_s3_bucket_server_side_encryption_configuration.documents.rule).apply_server_side_encryption_by_default).sse_algorithm == "AES256"
    ])
    error_message = "Unsafe bucket settings"
  }
  assert {
    condition = jsondecode(aws_s3_bucket_policy.tls.policy).Statement == [{
      Sid       = "DenyInsecureTransport", Effect = "Deny", Principal = "*", Action = "s3:*",
      Resource  = ["arn:aws:s3:::fixture", "arn:aws:s3:::fixture/*"],
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
    error_message = "Insecure transport must be denied."
  }
  assert {
    condition = alltrue([
      aws_dynamodb_table.metadata.hash_key == "ownerId",
      aws_dynamodb_table.metadata.range_key == "documentId",
      aws_dynamodb_table.metadata.billing_mode == "PAY_PER_REQUEST",
      one(aws_dynamodb_table.metadata.server_side_encryption).enabled,
      one(aws_dynamodb_table.metadata.on_demand_throughput).max_read_request_units == 5,
      one(aws_dynamodb_table.metadata.on_demand_throughput).max_write_request_units == 5,
      aws_cloudwatch_log_group.api.retention_in_days == 7
    ])
    error_message = "Metadata isolation, throughput, encryption or log retention changed."
  }
}

run "runtime_permissions" {
  command = plan
  assert {
    condition = jsondecode(aws_iam_role.runtime.assume_role_policy).Statement == [{
      Action = "sts:AssumeRole", Effect = "Allow", Principal = { Service = "lambda.amazonaws.com" }
    }]
    error_message = "Only Lambda may assume the role."
  }
  assert {
    condition = jsondecode(aws_iam_role_policy.documents.policy).Statement == [
      { Effect = "Allow", Action = ["s3:GetObject", "s3:PutObject", "s3:DeleteObject"], Resource = "arn:aws:s3:::fixture/documents/*" },
      { Effect = "Allow", Action = ["dynamodb:GetItem", "dynamodb:Query", "dynamodb:PutItem", "dynamodb:DeleteItem"], Resource = "arn:aws:dynamodb:us-west-2:000000000000:table/fixture" },
      { Effect = "Allow", Action = ["logs:CreateLogStream", "logs:PutLogEvents"], Resource = "arn:aws:logs:us-west-2:000000000000:log-group:fixture:log-stream:*" }
    ]
    error_message = "Unexpected action, resource or statement."
  }
}
