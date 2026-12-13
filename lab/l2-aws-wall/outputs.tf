output "branch_ids" {
  description = "Move each sandbox account into its branch: aws organizations move-account."
  value       = { for k, ou in aws_organizations_organizational_unit.company : k => ou.id }
}

output "permission_set_name" {
  value = aws_ssoadmin_permission_set.reader.name
}
