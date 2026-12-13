output "pilot_group_object_id" {
  description = "The group the identity team enables staged rollout for."
  value       = azuread_group.pilot.object_id
}

output "elevation_group_object_id" {
  description = "Assign this group the admin role on the pilot's AKS cluster, Azure subscription and, through Identity Center, the sandbox AWS account."
  value       = azuread_group.elevation.object_id
}
