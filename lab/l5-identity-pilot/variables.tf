variable "tenant_id" {
  type = string
}

variable "pilot_member_object_ids" {
  description = "Object ids of the pilot users. Each must have registered a passkey in Entra before the access policy is enforced."
  type        = set(string)
}

variable "break_glass_group_object_ids" {
  description = "Groups holding break-glass accounts, excluded from the access policy."
  type        = list(string)
}

variable "access_policy_state" {
  description = "enabledForReportingButNotEnforced records what the policy would do and blocks nobody. Switch to enabled only when every pilot member has a passkey."
  type        = string
  default     = "enabledForReportingButNotEnforced"

  validation {
    condition     = contains(["enabledForReportingButNotEnforced", "enabled", "disabled"], var.access_policy_state)
    error_message = "access_policy_state must be enabledForReportingButNotEnforced, enabled or disabled."
  }
}

variable "approver_object_id" {
  description = "The user who approves activation of the elevation group."
  type        = string
}

variable "eligible_user_object_ids" {
  description = "Pilot users made eligible for the elevation group."
  type        = set(string)
  default     = []
}
