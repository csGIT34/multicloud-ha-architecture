# L2: the AWS wall

**Design:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §25.3. **Test:** §17.2, L2.

A service control policy on each company's branch denies every IAM Identity Center session whose `company` session tag is not that company or `shared`. A wrong assignment is then harmless for AWS's own APIs: the person signs in and every call is refused.

## Passes when

- A company B test user assigned by hand to a company A account is refused on every action.
- A company A user is not.
- A shared-services elevation works in both.
- The user cannot set or change the tag.

Run the whole test twice: with Okta sending the value, then with Entra.

## Before you apply

1. **A sandbox AWS organisation**, with IAM Identity Center enabled and service control policies switched on for the organisation. Not the production organisation.
2. **Two sandbox member accounts**, one standing in for each company.
3. **Three groups in the identity provider**, synchronised to Identity Center: test users of company A, test users of company B, shared-services test accounts.
4. **The provider sends the value.** On the AWS application in the identity provider, add the SAML attribute `https://aws.amazon.com/SAML/Attributes/AccessControl:company`, taken from the user's `company` value (test L1). For shared-services test accounts it is `shared`.
5. **Attributes for access control is enabled** in Identity Center's settings. Add no mapping for `company` there: a mapping in Identity Center overrides what the provider sends, which is one of the four tier-0 controls in §25.3.

## Run

```sh
terraform init
terraform apply \
  -var identity_center_region=us-east-1 \
  -var parent_id=r-xxxx \
  -var 'account_ids={a="111111111111",b="222222222222"}' \
  -var 'group_ids={a="...",b="...",shared="..."}'

# Move each sandbox account into its branch (ids are in the output).
aws organizations move-account --account-id 111111111111 \
  --source-parent-id r-xxxx --destination-parent-id <branch a>
aws organizations move-account --account-id 222222222222 \
  --source-parent-id r-xxxx --destination-parent-id <branch b>

./test.sh
```

`test.sh` needs one AWS CLI profile per row of the table at its top.

## Also record

- **CloudTrail** shows each refused call with the session's tags. Keep one event as evidence.
- **Okta run and Entra run** give the same result. If they differ, the difference is the finding.
- **A user with no `company` value** (create one) is refused in both branches.
- **A mapping for `company` typed into Identity Center** overrides the provider. Confirm it, then remove it. This shows why that setting is tier 0.

## If it fails

AWS falls back to Azure's position: assignments only through the pipeline, and an event check on every `CreateAccountAssignment`. The risk register gains a row (§17.2).

## Clean up

Move the accounts back to their original parent first, then `terraform destroy`. An organisational unit that still holds an account cannot be deleted.

## Not covered here

- The resource control policy and the statement on `sts:AssumeRoleWithWebIdentity`: test L18.
- The EKS cluster API, which this rule cannot protect (§25.3).
