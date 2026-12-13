variable "identity_center_region" {
  description = "Region of the sandbox organisation's IAM Identity Center instance."
  type        = string
}

variable "parent_id" {
  description = "Root or organisational unit of the SANDBOX organisation under which the two lab branches are created (r-xxxx or ou-xxxx-xxxxxxxx)."
  type        = string

  validation {
    condition     = can(regex("^(r-[0-9a-z]{4,32}|ou-[0-9a-z]{4,32}-[0-9a-z]{8,32})$", var.parent_id))
    error_message = "parent_id must be a root id (r-...) or an organisational unit id (ou-...)."
  }
}

variable "account_ids" {
  description = "One sandbox account per company. Move each into its lab branch before testing (see README)."
  type = object({
    a = string
    b = string
  })
}

variable "group_ids" {
  description = "Identity store group ids, as synchronised from the identity provider: test users of company A, of company B, and shared-services test accounts."
  type = object({
    a      = string
    b      = string
    shared = string
  })
}

variable "make_wrong_assignment" {
  description = "Assign company B's group to company A's account. This is the mistake under test."
  type        = bool
  default     = true
}
