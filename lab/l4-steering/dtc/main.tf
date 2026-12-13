# L4, Infoblox DTC half: "preferred, then usable" for one test name
# (ARCHITECTURE.md §4.4, §4.8).
#
# One steered name over two pools that hold the same regional servers:
#
#   preferred   a region is in it while /healthz/write passes
#   usable      a region is in it while /healthz/serve passes
#
# The name uses the pools in order (global availability): clients are sent to
# preferred regions, and to usable ones only when no region is preferred.
#
# The two health monitors are not created here: the provider has no resource
# for them. Create them first with monitors.sh.
#
# Checked against the provider's schema only. It has never been applied to a
# Grid. Treat the first apply, on a lab Grid, as part of the test.

terraform {
  required_version = ">= 1.6"
  required_providers {
    infoblox = {
      source  = "infobloxopen/infoblox"
      version = ">= 2.9"
    }
  }
}

# Connection settings come from the environment, so no credential is written
# to a file: INFOBLOX_SERVER, INFOBLOX_USERNAME, INFOBLOX_PASSWORD.
provider "infoblox" {}

resource "infoblox_dtc_server" "region" {
  for_each = var.regions
  name     = "lab-l4-${each.key}"
  host     = each.value.address
  comment  = "L4 lab: stand-in for the ${each.key} front end"
}

resource "infoblox_dtc_pool" "preferred" {
  name                = "lab-l4-preferred"
  comment             = "L4 lab: regions that can write"
  lb_preferred_method = "RATIO"
  availability        = "ALL"

  monitors {
    monitor_name = var.write_monitor_name
    monitor_type = "http"
  }

  dynamic "servers" {
    for_each = var.regions
    content {
      server = infoblox_dtc_server.region[servers.key].name
      ratio  = servers.value.ratio
    }
  }
}

resource "infoblox_dtc_pool" "usable" {
  name                = "lab-l4-usable"
  comment             = "L4 lab: regions that can serve"
  lb_preferred_method = "RATIO"
  availability        = "ALL"

  monitors {
    monitor_name = var.serve_monitor_name
    monitor_type = "http"
  }

  dynamic "servers" {
    for_each = var.regions
    content {
      server = infoblox_dtc_server.region[servers.key].name
      ratio  = servers.value.ratio
    }
  }
}

resource "infoblox_dtc_lbdn" "app" {
  name      = "lab-l4-app"
  comment   = "L4 lab: preferred, then usable"
  lb_method = "GLOBAL_AVAILABILITY"
  types     = ["A"]
  patterns  = [var.steered_name]
  ttl       = 30

  auth_zones {
    fqdn     = var.steering_zone
    dns_view = var.dns_view
  }

  # Order matters: global availability takes the first pool that is up.
  pools {
    pool  = infoblox_dtc_pool.preferred.name
    ratio = 1
  }

  pools {
    pool  = infoblox_dtc_pool.usable.name
    ratio = 2
  }
}
