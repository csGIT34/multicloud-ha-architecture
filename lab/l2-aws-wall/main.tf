# L2: the AWS wall (ARCHITECTURE.md §25.3, §17.2).
#
# Two branches in a SANDBOX organisation, one per company. A service control
# policy on each branch denies every IAM Identity Center session whose
# `company` session tag is not that branch's company or `shared`.
#
# Run this from the sandbox organisation's management account. Never from the
# production organisation: it creates organisational units and attaches
# policies to them.

terraform {
  required_version = ">= 1.6"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  # The region that holds the sandbox IAM Identity Center instance.
  region = var.identity_center_region
}

locals {
  companies = toset(["a", "b"])

  # Identity Center creates its roles under this path in every account.
  # The policy applies to those roles only: pipeline and service roles are
  # governed by other guardrails (§23), not by this one.
  identity_center_role_arn = "arn:aws:iam::*:role/aws-reserved/sso.amazonaws.com/*"
}

data "aws_ssoadmin_instances" "this" {}

locals {
  instance_arn = one(data.aws_ssoadmin_instances.this.arns)
}

# --- Branches ---------------------------------------------------------------

resource "aws_organizations_organizational_unit" "company" {
  for_each  = local.companies
  name      = "lab-company-${each.key}"
  parent_id = var.parent_id
}

# --- The wall ---------------------------------------------------------------

resource "aws_organizations_policy" "wall" {
  for_each    = local.companies
  name        = "lab-wall-company-${each.key}"
  description = "Deny Identity Center sessions whose company tag is not ${each.key} or shared"
  type        = "SERVICE_CONTROL_POLICY"

  content = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "DenySessionsOfTheOtherCompany"
        Effect   = "Deny"
        Action   = "*"
        Resource = "*"
        Condition = {
          ArnLike = {
            "aws:PrincipalArn" = local.identity_center_role_arn
          }
          # A negated operator is true when the key is absent, so a session
          # that carries no `company` tag at all is denied as well.
          StringNotEquals = {
            "aws:PrincipalTag/company" = [each.key, "shared"]
          }
        }
      }
    ]
  })
}

resource "aws_organizations_policy_attachment" "wall" {
  for_each  = local.companies
  policy_id = aws_organizations_policy.wall[each.key].id
  target_id = aws_organizations_organizational_unit.company[each.key].id
}

# --- Something to sign in to -------------------------------------------------

resource "aws_ssoadmin_permission_set" "reader" {
  name             = "lab-wall-reader"
  description      = "Read-only access, used by the L2 wall test"
  instance_arn     = local.instance_arn
  session_duration = "PT1H"
}

resource "aws_ssoadmin_managed_policy_attachment" "reader" {
  instance_arn       = local.instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.reader.arn
  managed_policy_arn = "arn:aws:iam::aws:policy/ReadOnlyAccess"
}

locals {
  # The assignments the pipeline would make.
  correct = {
    "a-users-in-a" = { group = var.group_ids["a"], account = var.account_ids["a"] }
    "b-users-in-b" = { group = var.group_ids["b"], account = var.account_ids["b"] }
    "shared-in-a"  = { group = var.group_ids["shared"], account = var.account_ids["a"] }
    "shared-in-b"  = { group = var.group_ids["shared"], account = var.account_ids["b"] }
  }

  # The mistake the wall exists for: company B's people assigned to company
  # A's account. The pipeline would refuse it; here it is made on purpose.
  wrong = var.make_wrong_assignment ? {
    "b-users-in-a" = { group = var.group_ids["b"], account = var.account_ids["a"] }
  } : {}
}

resource "aws_ssoadmin_account_assignment" "this" {
  for_each = merge(local.correct, local.wrong)

  instance_arn       = local.instance_arn
  permission_set_arn = aws_ssoadmin_permission_set.reader.arn
  principal_type     = "GROUP"
  principal_id       = each.value.group
  target_type        = "AWS_ACCOUNT"
  target_id          = each.value.account

  depends_on = [aws_ssoadmin_managed_policy_attachment.reader]
}
