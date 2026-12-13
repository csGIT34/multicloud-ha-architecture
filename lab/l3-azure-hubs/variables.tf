variable "subscription_id" {
  description = "A sandbox subscription. Not one that holds either company's workloads."
  type        = string
}

variable "location" {
  description = "One region. All three hubs go here: the same-region case is what the test is for."
  type        = string
  default     = "eastus2"
}

variable "owner_tag" {
  description = "Who to ask before deleting this."
  type        = string
}

variable "address_space" {
  description = "A hub prefix (/23 or larger) and a spoke prefix per segment. They must not overlap each other or anything reachable over the circuit. Ask the IPAM owner for lab space."
  type = object({
    a  = object({ hub = string, spoke = string })
    b  = object({ hub = string, spoke = string })
    sh = object({ hub = string, spoke = string })
  })

  validation {
    condition     = alltrue([for s in values(var.address_space) : can(cidrhost(s.hub, 0)) && can(cidrhost(s.spoke, 0))])
    error_message = "Every hub and spoke value must be a valid CIDR prefix."
  }
}

variable "open_a_to_b_on" {
  description = "Which firewalls carry the rule that lets company A call company B: any of a, b, sh. Empty is the baseline. The wall holds if the flow works only when both a and b are listed."
  type        = set(string)
  default     = []

  validation {
    condition     = length(setsubtract(var.open_a_to_b_on, ["a", "b", "sh"])) == 0
    error_message = "open_a_to_b_on may contain only a, b and sh."
  }
}

variable "without_firewall" {
  description = "Segments (a, b, sh) whose firewall and routing intent are removed, for the test of losing a hub's firewall. Empty for every other step."
  type        = set(string)
  default     = []

  validation {
    condition     = length(setsubtract(var.without_firewall, ["a", "b", "sh"])) == 0
    error_message = "without_firewall may contain only a, b and sh."
  }
}

variable "admin_ssh_public_key" {
  description = "A public key for the test VMs. Azure requires one; the test never signs in with it."
  type        = string
}

variable "vm_size" {
  type    = string
  default = "Standard_B2s"
}

variable "expressroute_circuit_peering_id" {
  description = "Resource id of the private peering of a lab or non-production circuit. Null runs the test without a circuit."
  type        = string
  default     = null
}

variable "expressroute_authorization_keys" {
  description = "Authorization key per segment (a, b, sh), when the circuit is in another subscription."
  type        = map(string)
  default     = {}
  sensitive   = true
}
