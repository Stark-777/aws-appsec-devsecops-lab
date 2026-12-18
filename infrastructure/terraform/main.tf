terraform {
  required_version = "= 1.17.3"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "= 6.75.0"
    }
  }
}

variable "environment" {
  type    = string
  default = "lab"
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{0,11}$", var.environment))
    error_message = "Use 1–12 lowercase letters, digits or hyphens starting with a letter."
  }
}

variable "region" {
  type    = string
  default = "us-west-2"
}

locals {
  name = "securedocs-${var.environment}"
  tags = { Project = "SecureDocs", Environment = var.environment }
}

provider "aws" {
  region = var.region
  default_tags {
    tags = local.tags
  }
}
