# L1: the `company` value

**Design:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §25.3. **Test:** §17.2, L1.

Every user gets a `company` value: `a`, `b` or `shared`. It is derived from the domain the account is synchronised from and is never typed by a person. The AWS wall (L2) and every check on elevation groups key on it, so this test runs first.

## Passes when

- Every test user gets the right value by both methods within one synchronisation cycle.
- Moving a user between units changes it.
- Nobody outside tier 0 can set it by hand.

## The two methods

| | By distinguished name | By stamp |
|---|---|---|
| How | A dynamic group rule tests how the account's `onPremisesDistinguishedName` ends | The synchronisation writes `a`, `b` or `shared` into an extension attribute; a dynamic group rule tests it |
| New things | None | One synchronisation rule |
| Who can change the outcome | Whoever can move an account between domains or into the shared-services unit | The same people, and whoever can edit synchronisation rules or write that attribute in the directory |
| Usable as a claim to AWS | Through a group-based claim condition | Directly, as the attribute |

The Terraform here builds the six dynamic groups: three per method. It changes no user.

## Before you apply

1. **Test accounts**: at least two in each child domain and one in the shared-services unit. List them in `expected.csv` (copy `expected.example.csv`).
2. **For the stamp method**, a synchronisation rule that writes the value. This is done on the synchronisation server by whoever runs it, and it is a tier-0 change. A sketch of the rule, for Entra Connect Sync, **not tested**:

   - Direction inbound, from the Active Directory connector, object type `user`, precedence ahead of the default rules.
   - One transformation of type *Expression* into the target attribute, for example `extensionAttribute15`:

     ```
     IIF(InStr([distinguishedName], ",OU=Shared Services Admins,") > 0, "shared",
       IIF(%Domain.FQDN% = "a.corp.example", "a",
         IIF(%Domain.FQDN% = "b.corp.example", "b", NULL)))
     ```

   - Nothing in the directory itself needs the attribute to be filled in. If the attribute is also writable in Active Directory, record who can write it: that is part of the third pass condition.

   With Entra Cloud Sync the same is an attribute mapping with an expression. Confirm the function names against the documentation for the version in use.

## Run

```sh
terraform init
terraform apply \
  -var tenant_id=00000000-0000-0000-0000-000000000000 \
  -var 'domain_dn={a="DC=a,DC=corp,DC=example",b="DC=b,DC=corp,DC=example"}' \
  -var 'shared_services_ou_dn=OU=Shared Services Admins,DC=a,DC=corp,DC=example'

cp expected.example.csv expected.csv   # then edit
./check.py
```

Dynamic groups are evaluated by the tenant on its own schedule, which can be minutes or longer. Note the time of the apply, the time of the next synchronisation cycle, and the time `check.py` first passes: that interval is a result.

## Then, by hand

| Step | Expected |
|---|---|
| Move a company A test account into the shared-services unit; wait one cycle; `./check.py` with its expected value changed to `shared` | Both methods now say `shared`, and neither still says `a` |
| Move it back | Both say `a` again |
| As a User Administrator who is not tier 0, try to set the extension attribute on a synchronised test user in Entra | Refused: the attribute is mastered on-premises |
| As a helpdesk-level directory account, try to write the attribute, or move a test account, in Active Directory | Refused. If it is not, record who can, because that group is now tier 0 for the wall |
| Create a cloud-only test user | In no group by either method. The guardrails refuse an account with no value (§25.3) |
| Paste each rule from `terraform output rules` into the portal's rule validator with one user of each kind | Matches the table `check.py` prints |

## If it fails

Use the method that works. If neither does, the value is set by the joiner process and checked nightly against the directory: detective, not structural (§17.2).

## Clean up

```sh
terraform destroy
```

Remove the synchronisation rule separately if it was added.
