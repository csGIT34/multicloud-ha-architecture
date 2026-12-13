variable "tenant_id" {
  description = "The Entra tenant. The groups grant nothing, so the production tenant is acceptable if the identity team agrees; a test tenant with its own synchronisation is cleaner."
  type        = string
}

variable "domain_dn" {
  description = "Distinguished name of each company's child domain, for example DC=a,DC=corp,DC=example."
  type = object({
    a = string
    b = string
  })
}

variable "shared_services_ou_dn" {
  description = "Distinguished name of the one organisational unit that holds shared-services administrative accounts. It is inside company A's domain."
  type        = string
}

variable "stamp_attribute" {
  description = "The user property the synchronisation writes the company into. One of extensionAttribute1 to extensionAttribute15."
  type        = string
  default     = "extensionAttribute15"

  validation {
    condition     = can(regex("^extensionAttribute([1-9]|1[0-5])$", var.stamp_attribute))
    error_message = "stamp_attribute must be extensionAttribute1 to extensionAttribute15."
  }
}
