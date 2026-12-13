output "groups" {
  description = "Object id of each lab group, keyed method/company. check.py reads this."
  value = merge(
    { for k, g in azuread_group.by_dn : "by-dn/${k}" => g.object_id },
    { for k, g in azuread_group.by_stamp : "by-stamp/${k}" => g.object_id },
  )
}

output "rules" {
  description = "The membership rules as sent to Entra. Paste one into the portal's rule validator with a test user."
  value = merge(
    { for k, r in local.rule_by_dn : "by-dn/${k}" => r },
    { for k, r in local.rule_by_stamp : "by-stamp/${k}" => r },
  )
}

output "stamp_attribute" {
  value = var.stamp_attribute
}
