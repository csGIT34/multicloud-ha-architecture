# L3: three Virtual WAN hubs in one region (ARCHITECTURE.md §25.4, §17.2).
#
# One Virtual WAN. In one region: a hub for company A, a hub for company B and
# a hub for shared services. Each hub has its own Azure Firewall, on a policy
# of its own with NO parent policy, and routing intent that sends private
# traffic through that firewall.
#
# Behind each hub: one spoke network with one small test VM that listens on
# TCP 8080.
#
# This bills by the hour for three hubs, three firewalls and, when a circuit
# is connected, three ExpressRoute gateways. Destroy it when the record is
# written.

terraform {
  required_version = ">= 1.6"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 4.0"
    }
  }
}

provider "azurerm" {
  features {}
  subscription_id = var.subscription_id
}

locals {
  segments = {
    a  = { hub = var.address_space.a.hub, spoke = var.address_space.a.spoke, label = "company A" }
    b  = { hub = var.address_space.b.hub, spoke = var.address_space.b.spoke, label = "company B" }
    sh = { hub = var.address_space.sh.hub, spoke = var.address_space.sh.spoke, label = "shared services" }
  }

  test_port = "8080"

  # --- Rule bases -----------------------------------------------------------
  #
  # Each firewall is closed by default. The standing rules model §25.4 rule 4:
  # shared services reaches both companies on a named port, and neither
  # company reaches the other.
  #
  # The rule under test, "company A may call company B", is added only to the
  # firewalls named in var.open_a_to_b_on. The wall holds if the flow works
  # only when BOTH company firewalls carry it.

  from_shared = { for k in ["a", "b"] : k => {
    name        = "shared-to-${k}"
    source      = local.segments.sh.spoke
    destination = local.segments[k].spoke
  } }

  a_to_b = {
    name        = "a-to-b-under-test"
    source      = local.segments.a.spoke
    destination = local.segments.b.spoke
  }

  rules = {
    a  = concat([local.from_shared.a], contains(var.open_a_to_b_on, "a") ? [local.a_to_b] : [])
    b  = concat([local.from_shared.b], contains(var.open_a_to_b_on, "b") ? [local.a_to_b] : [])
    sh = concat(values(local.from_shared), contains(var.open_a_to_b_on, "sh") ? [local.a_to_b] : [])
  }

  with_circuit = var.expressroute_circuit_peering_id != null

  # Segments that have a firewall. var.without_firewall takes one away, to
  # see what the others do when a hub's firewall is lost.
  filtered = { for k, v in local.segments : k => v if !contains(var.without_firewall, k) }
}

resource "azurerm_resource_group" "lab" {
  name     = "rg-lab-l3-three-hubs"
  location = var.location
  tags     = { purpose = "lab-l3", owner = var.owner_tag }
}

resource "azurerm_virtual_wan" "lab" {
  name                = "vwan-lab-l3"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  type                = "Standard"
}

# --- A hub, a firewall and a rule base per segment ----------------------------

resource "azurerm_virtual_hub" "this" {
  for_each            = local.segments
  name                = "hub-lab-${each.key}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  virtual_wan_id      = azurerm_virtual_wan.lab.id
  address_prefix      = each.value.hub
  sku                 = "Standard"
}

resource "azurerm_firewall_policy" "this" {
  for_each            = local.segments
  name                = "fwp-lab-${each.key}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  sku                 = "Standard"
  # No base_policy_id, on purpose. A parent's rules take priority over the
  # child's, so one allow rule in a shared baseline would open both sides.
}

resource "azurerm_firewall_policy_rule_collection_group" "this" {
  for_each           = local.segments
  name               = "lab-rules"
  firewall_policy_id = azurerm_firewall_policy.this[each.key].id
  priority           = 1000

  network_rule_collection {
    name     = "allow-named-flows"
    priority = 1000
    action   = "Allow"

    dynamic "rule" {
      for_each = local.rules[each.key]
      content {
        name                  = rule.value.name
        protocols             = ["TCP"]
        source_addresses      = [rule.value.source]
        destination_addresses = [rule.value.destination]
        destination_ports     = [local.test_port]
      }
    }
  }
}

resource "azurerm_firewall" "this" {
  for_each            = local.filtered
  name                = "fw-lab-${each.key}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  sku_name            = "AZFW_Hub"
  sku_tier            = "Standard"
  firewall_policy_id  = azurerm_firewall_policy.this[each.key].id

  virtual_hub {
    virtual_hub_id  = azurerm_virtual_hub.this[each.key].id
    public_ip_count = 1
  }
}

resource "azurerm_virtual_hub_routing_intent" "this" {
  for_each       = local.filtered
  name           = "intent-lab-${each.key}"
  virtual_hub_id = azurerm_virtual_hub.this[each.key].id

  routing_policy {
    name         = "private"
    destinations = ["PrivateTraffic"]
    next_hop     = azurerm_firewall.this[each.key].id
  }
}

# --- Evidence: every firewall logs to one workspace ---------------------------

resource "azurerm_log_analytics_workspace" "lab" {
  name                = "log-lab-l3-${substr(sha1(azurerm_resource_group.lab.id), 0, 8)}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  sku                 = "PerGB2018"
  retention_in_days   = 30
}

resource "azurerm_monitor_diagnostic_setting" "firewall" {
  for_each                       = local.filtered
  name                           = "to-workspace"
  target_resource_id             = azurerm_firewall.this[each.key].id
  log_analytics_workspace_id     = azurerm_log_analytics_workspace.lab.id
  log_analytics_destination_type = "Dedicated"

  enabled_log {
    category = "AZFWNetworkRule"
  }
}

# --- A spoke and a test VM per segment ----------------------------------------

resource "azurerm_virtual_network" "spoke" {
  for_each            = local.segments
  name                = "vnet-lab-${each.key}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  address_space       = [each.value.spoke]
}

resource "azurerm_subnet" "spoke" {
  for_each             = local.segments
  name                 = "test"
  resource_group_name  = azurerm_resource_group.lab.name
  virtual_network_name = azurerm_virtual_network.spoke[each.key].name
  address_prefixes     = [cidrsubnet(each.value.spoke, 2, 0)]
}

resource "azurerm_virtual_hub_connection" "spoke" {
  for_each                  = local.segments
  name                      = "conn-lab-${each.key}"
  virtual_hub_id            = azurerm_virtual_hub.this[each.key].id
  remote_virtual_network_id = azurerm_virtual_network.spoke[each.key].id
  internet_security_enabled = true

  # The connection must find routing intent already in place, or it is
  # created on the default route table and then moved.
  depends_on = [azurerm_virtual_hub_routing_intent.this]
}

resource "azurerm_network_interface" "vm" {
  for_each            = local.segments
  name                = "nic-lab-${each.key}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location

  ip_configuration {
    name                          = "internal"
    subnet_id                     = azurerm_subnet.spoke[each.key].id
    private_ip_address_allocation = "Dynamic"
  }
}

resource "azurerm_linux_virtual_machine" "vm" {
  for_each              = local.segments
  name                  = "vm-lab-${each.key}"
  resource_group_name   = azurerm_resource_group.lab.name
  location              = azurerm_resource_group.lab.location
  size                  = var.vm_size
  admin_username        = "labadmin"
  network_interface_ids = [azurerm_network_interface.vm[each.key].id]

  # No public address and no password. The test drives the VM with
  # `az vm run-command`, so the key is never used to sign in.
  disable_password_authentication = true

  admin_ssh_key {
    username   = "labadmin"
    public_key = var.admin_ssh_public_key
  }

  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "Standard_LRS"
  }

  source_image_reference {
    publisher = "Canonical"
    offer     = "ubuntu-24_04-lts"
    sku       = "server"
    version   = "latest"
  }

  # A listener on the test port, from the image's own Python. Nothing is
  # downloaded, so the VM needs no route to the internet.
  custom_data = base64encode(<<-CLOUDINIT
    #cloud-config
    write_files:
      - path: /etc/systemd/system/lab-listener.service
        content: |
          [Unit]
          Description=L3 test listener
          After=network-online.target
          [Service]
          DynamicUser=yes
          WorkingDirectory=/var/empty
          ExecStart=/usr/bin/python3 -m http.server ${local.test_port} --bind 0.0.0.0
          Restart=always
          [Install]
          WantedBy=multi-user.target
    runcmd:
      - mkdir -p /var/empty
      - systemctl daemon-reload
      - systemctl enable --now lab-listener.service
    CLOUDINIT
  )
}

# --- Optional: the same circuit on all three hubs -----------------------------
#
# The pass condition includes "each hub learns the corporate routes" and the
# plan asks what each hub announces to the circuit. Both need a real circuit.
# Leave expressroute_circuit_peering_id null to run the firewall half of the
# test without one.

resource "azurerm_express_route_gateway" "this" {
  for_each            = local.with_circuit ? local.segments : {}
  name                = "ergw-lab-${each.key}"
  resource_group_name = azurerm_resource_group.lab.name
  location            = azurerm_resource_group.lab.location
  virtual_hub_id      = azurerm_virtual_hub.this[each.key].id
  scale_units         = 1
}

resource "azurerm_express_route_connection" "this" {
  for_each                         = local.with_circuit ? local.segments : {}
  name                             = "erconn-lab-${each.key}"
  express_route_gateway_id         = azurerm_express_route_gateway.this[each.key].id
  express_route_circuit_peering_id = var.expressroute_circuit_peering_id
  authorization_key                = lookup(var.expressroute_authorization_keys, each.key, null)
  internet_security_enabled        = true

  depends_on = [azurerm_virtual_hub_routing_intent.this]
}
