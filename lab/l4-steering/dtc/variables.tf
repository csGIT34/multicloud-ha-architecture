variable "regions" {
  description = "The test front ends: an address and a ratio each. In the lab these are the hosts running healthz_stub.py."
  type = map(object({
    address = string
    ratio   = number
  }))
}

variable "steering_zone" {
  description = "A lab steering zone that already exists on the Grid, for example gslb.lab.corp.example. Never a production zone."
  type        = string
}

variable "steered_name" {
  description = "The name to steer, inside steering_zone."
  type        = string
}

variable "dns_view" {
  type    = string
  default = "default"
}

variable "write_monitor_name" {
  description = "Name of the HTTP monitor on /healthz/write, as created by monitors.sh."
  type        = string
  default     = "lab-l4-write"
}

variable "serve_monitor_name" {
  description = "Name of the HTTP monitor on /healthz/serve, as created by monitors.sh."
  type        = string
  default     = "lab-l4-serve"
}
