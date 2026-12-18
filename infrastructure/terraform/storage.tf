resource "aws_s3_bucket" "documents" {
  #checkov:skip=CKV_AWS_18:Synthetic lab only. See ADR-014, review 2027-01-15.
  #checkov:skip=CKV2_AWS_62:Synthetic lab only. See ADR-014, review 2027-01-15.
  #checkov:skip=CKV_AWS_144:Synthetic lab only. See ADR-014, review 2027-01-15.
  #checkov:skip=CKV_AWS_145:Synthetic lab only. See ADR-014, review 2027-01-15.
  #checkov:skip=CKV_AWS_21:Synthetic lab only. See ADR-014, review 2027-01-15.
  bucket_prefix = "${local.name}-"
  force_destroy = false
}

resource "aws_s3_bucket_public_access_block" "documents" {
  bucket                  = aws_s3_bucket.documents.id
  block_public_acls       = true
  ignore_public_acls      = true
  block_public_policy     = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_ownership_controls" "documents" {
  bucket = aws_s3_bucket.documents.id
  rule {
    object_ownership = "BucketOwnerEnforced"
  }
}

resource "aws_s3_bucket_server_side_encryption_configuration" "documents" {
  bucket = aws_s3_bucket.documents.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

resource "aws_s3_bucket_policy" "tls" {
  bucket     = aws_s3_bucket.documents.id
  depends_on = [aws_s3_bucket_public_access_block.documents]
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.documents.arn, "${aws_s3_bucket.documents.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    }]
  })
}

resource "aws_s3_bucket_lifecycle_configuration" "documents" {
  bucket = aws_s3_bucket.documents.id
  rule {
    id     = "abort-incomplete"
    status = "Enabled"
    filter {}
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}

resource "aws_dynamodb_table" "metadata" {
  #checkov:skip=CKV_AWS_28:Synthetic lab only. See ADR-014, review 2027-01-15.
  #checkov:skip=CKV_AWS_119:Synthetic lab only. See ADR-014, review 2027-01-15.
  name         = "${local.name}-metadata"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "ownerId"
  range_key    = "documentId"
  attribute {
    name = "ownerId"
    type = "S"
  }
  attribute {
    name = "documentId"
    type = "S"
  }
  on_demand_throughput {
    max_read_request_units  = 5
    max_write_request_units = 5
  }
  server_side_encryption {
    enabled = true
  }
}
