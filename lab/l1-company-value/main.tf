# L1: the `company` value (ARCHITECTURE.md §25.3, §17.2).
#
# Two ways to derive a user's company from the domain the account is
# synchronised from, built side by side so they can be compared:
#
#   by-dn       a dynamic group rule on the account's distinguished name.
#               Nothing new is synchronised.
#   by-stamp    a dynamic group rule on an attribute that the synchronisation
#               writes from the source domain (see README for the sync rule).
#
# This creates six dynamic groups in the tenant and nothing else. It changes
# no user and no existing group.

terraform {
  required_version = ">= 1.6"
  required_providers {
    azuread = {
      source  = "hashicorp/azuread"
      version = "~> 3.0"
    }
  }
}

provider "azuread" {
  tenant_id = var.tenant_id
}

locals {
  # Regular expressions are anchored at the end: the rule language has no
  # "ends with" operator, so -match with a trailing $ does that job.
  # A dot in a name is written as [.] so that it matches only a dot, without
  # putting a backslash inside the rule's quoted string.
  suffix = { for k, dn in var.domain_dn : k => replace(dn, ".", "[.]") }
  shared = replace(var.shared_services_ou_dn, ".", "[.]")

  # The shared-services unit sits inside company A's domain. Its rule comes
  # first: an account in that unit is `shared`, not `a` (§25.3).
  rule_by_dn = {
    shared = "(user.onPremisesDistinguishedName -match \".*,${local.shared}$\")"
    a      = "(user.onPremisesDistinguishedName -match \".*,${local.suffix.a}$\") -and (user.onPremisesDistinguishedName -notMatch \".*,${local.shared}$\")"
    b      = "(user.onPremisesDistinguishedName -match \".*,${local.suffix.b}$\")"
  }

  rule_by_stamp = { for k in ["a", "b", "shared"] :
    k => "(user.${var.stamp_attribute} -eq \"${k}\")"
  }
}

resource "azuread_group" "by_dn" {
  for_each         = local.rule_by_dn
  display_name     = "lab-l1-company-${each.key}-by-dn"
  description      = "L1 lab: company ${each.key}, derived from the distinguished name. Grants nothing."
  security_enabled = true
  types            = ["DynamicMembership"]

  dynamic_membership {
    enabled = true
    rule    = each.value
  }
}

resource "azuread_group" "by_stamp" {
  for_each         = local.rule_by_stamp
  display_name     = "lab-l1-company-${each.key}-by-stamp"
  description      = "L1 lab: company ${each.key}, from the attribute stamped at synchronisation. Grants nothing."
  security_enabled = true
  types            = ["DynamicMembership"]

  dynamic_membership {
    enabled = true
    rule    = each.value
  }
}
