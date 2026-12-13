# L5: the identity pilot (ARCHITECTURE.md §11.4, §17.2).
#
# What Terraform builds here:
#   - a pilot group, for the staged rollout and for the access policy
#   - a Conditional Access policy for that group on the Azure management and
#     AKS applications, requiring phishing-resistant sign-in. It is created in
#     REPORT-ONLY mode unless you say otherwise
#   - one elevation group, created role-assignable, with a one-hour activation
#     that needs approval (pilot test 2)
#
# What it does not do: it does not switch anyone's sign-in from Okta to Entra.
# That is the identity team's step (staged rollout), and nothing here does it.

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
  # First-party application ids, the same in every tenant.
  azure_management_app = "797f4846-ba00-4fd7-ba43-dac1f8f63013" # Windows Azure Service Management API
  aks_server_app       = "6dae42f8-4368-4678-94ff-3960e28e3630" # Azure Kubernetes Service AAD Server

  # Built-in authentication strength: phishing-resistant MFA.
  phishing_resistant = "/policies/authenticationStrengthPolicies/00000000-0000-0000-0000-000000000004"
}

# --- The pilot group ----------------------------------------------------------
#
# Staged rollout accepts at most ten groups per feature, and no nested or
# dynamic groups. So: one plain security group with direct members.

resource "azuread_group" "pilot" {
  display_name     = "lab-l5-entra-pilot"
  description      = "Identity pilot (L5). Members sign in at Entra directly once the identity team enables staged rollout for this group."
  security_enabled = true
  members          = var.pilot_member_object_ids
}

# --- Phishing-resistant sign-in for the pilot, on the cluster and Azure -------

resource "azuread_conditional_access_policy" "pilot" {
  display_name = "lab-l5: pilot group needs phishing-resistant sign-in for Azure and AKS"
  state        = var.access_policy_state

  conditions {
    client_app_types = ["all"]

    applications {
      included_applications = [local.azure_management_app, local.aks_server_app]
    }

    users {
      included_groups = [azuread_group.pilot.object_id]
      # Break-glass accounts are never in scope of a policy that could lock
      # them out.
      excluded_groups = var.break_glass_group_object_ids
    }
  }

  grant_controls {
    operator                          = "OR"
    authentication_strength_policy_id = local.phishing_resistant
  }
}

# --- One elevation group, for pilot test 2 --------------------------------------
#
# Role-assignable cannot be added after a group is created (§25.3), so it is
# set here. Only a Global Administrator, a Privileged Role Administrator or
# the group's owner can then change its membership.

resource "azuread_group" "elevation" {
  display_name       = "lab-l5-a-aks-admin"
  description        = "Identity pilot (L5): elevation group. Membership only by activation, for one hour, with approval."
  security_enabled   = true
  assignable_to_role = true
}

resource "azuread_group_role_management_policy" "elevation" {
  group_id = azuread_group.elevation.object_id
  role_id  = "member"

  activation_rules {
    maximum_duration      = "PT1H"
    require_approval      = true
    require_justification = true

    approval_stage {
      primary_approver {
        object_id = var.approver_object_id
        type      = "singleUser"
      }
    }
  }

  eligible_assignment_rules {
    expiration_required = true
    expire_after        = "P90D"
  }
}

resource "azuread_privileged_access_group_eligibility_schedule" "elevation" {
  for_each        = var.eligible_user_object_ids
  group_id        = azuread_group.elevation.object_id
  principal_id    = each.value
  assignment_type = "member"
  duration        = "P30D"
  justification   = "Identity pilot L5, test 2"

  depends_on = [azuread_group_role_management_policy.elevation]
}
