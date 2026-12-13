output "pilot_group_object_id" {
  description = "Pass this to staged-rollout.sh."
  value       = azuread_group.pilot.object_id
}

output "elevation_group_object_id" {
  description = "Assign this group the admin role on the pilot's AKS cluster, Azure subscription and, through Identity Center, the sandbox AWS account."
  value       = azuread_group.elevation.object_id
}
