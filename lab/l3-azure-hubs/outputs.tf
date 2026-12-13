output "resource_group" {
  value = azurerm_resource_group.lab.name
}

output "vm_addresses" {
  description = "Private address of each test VM."
  value       = { for k, nic in azurerm_network_interface.vm : k => nic.private_ip_address }
}

output "hubs" {
  value = { for k, hub in azurerm_virtual_hub.this : k => hub.name }
}

output "firewalls" {
  value = { for k, fw in azurerm_firewall.this : k => fw.name }
}

output "workspace_id" {
  description = "Customer id of the workspace that holds the firewall logs."
  value       = azurerm_log_analytics_workspace.lab.workspace_id
}
