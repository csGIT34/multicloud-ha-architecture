# L5: the identity pilot

**Design:** [ARCHITECTURE.md](../../ARCHITECTURE.md) §11.2 to §11.4. **Test:** §17.2, L5.

The claim to prove or drop: signing in at Entra directly is better for this platform than Okta in front of Entra. "Better" is measured on both arrangements by the same nine tests (§11.4). The outcome is the identity team's decision.

## Passes when

The exit tests in §11.4, each run twice: once as today (Okta in front), once with the pilot group signing in at Entra directly. `RECORD.md` is the sheet.

## What is here

| File | Does | Touches |
|---|---|---|
| `main.tf` | The pilot group; a Conditional Access policy for it on the Azure management and AKS applications, **report-only by default**; one role-assignable elevation group with one-hour activation and an approver | Creates four objects. Changes nobody's sign-in |
| `RECORD.md` | The nine tests, a row per run. An empty sheet | Nothing |

**Not here, on purpose:** the step that moves the pilot group's sign-in from Okta to Entra. That is Microsoft's staged rollout for password hash synchronisation, it changes where real people sign in, and it is the identity team's to perform and to reverse. Nothing in this folder does it.

## Conditions, from Microsoft's documentation (§11.4)

- Password hash synchronisation is enabled. The organisation has confirmed it is.
- At most ten groups per feature; no nested or dynamic groups. The pilot group here is a plain group with direct members.
- Legacy protocols such as POP3 and SMTP are not supported for those users. Sign-ins that carry a domain hint still go to Okta.
- It is a temporary testing mechanism. It gathers evidence; it is not the end state.

## Order of work

1. **Okta run first**, before anything here is applied. Fill the "Okta in front" column of `RECORD.md`. Nothing has changed yet, so this is the baseline.
2. `terraform apply`. The access policy is report-only: it records what it would do and blocks nobody.
3. Every pilot member registers a passkey in Entra.
4. **The identity team enables staged rollout for the pilot group.**
5. Check the access policy's report-only results in the sign-in logs for a day. Then `terraform apply -var access_policy_state=enabled`.
6. Assign the elevation group the admin role on the pilot's AKS cluster and Azure subscription.
7. **Entra run.** Fill the second column.
8. The identity team removes the staged rollout; then `terraform destroy`, unless the identity team decides to keep the pilot running.

```sh
terraform init
terraform apply \
  -var tenant_id=00000000-0000-0000-0000-000000000000 \
  -var 'pilot_member_object_ids=["..."]' \
  -var 'break_glass_group_object_ids=["..."]' \
  -var approver_object_id=... \
  -var 'eligible_user_object_ids=["..."]'
```

## The AWS half

Tests 2, 3, 6, 7 and 9 need AWS. They run in a **sandbox AWS organisation** whose IAM Identity Center is sourced from Entra, not in the production organisation, whose Identity Center stays on Okta until the identity team decides otherwise (§11.2).

The sandbox starts on a test Okta source and is switched to Entra, which also rehearses the switch itself. Check the assignments after the switch. Test 9 is the wall: it is [L2](../l2-aws-wall/README.md), run with each provider.

Setting up the sandbox's identity source is done in the two consoles and is not automated here.

## Needs

- Entra ID P2 for the pilot users (held, as part of E5).
- An account that can create Conditional Access policies and role-assignable groups.
- A break-glass group to exclude. Do not enforce the policy without one.

## If it fails, or the identity team declines

Okta stays in front. §11.2 states what is then given up: just-in-time elevation is available only for Azure and for the cluster API.
