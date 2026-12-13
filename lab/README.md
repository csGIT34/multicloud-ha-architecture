# Lab plan, wave 1: starter code

Unrun starter code for the five tests that can change the foundations of the design. It was written without access to any work system, to show that the lab plan is concrete. It is an illustration, offered to whoever would own each test, and is not part of what the proposal asks for.

The plan, the pass conditions and the fallbacks are in [ARCHITECTURE.md](../ARCHITECTURE.md) §17.2. Each folder here has its own notes.

| Test | Folder | Proves | Needs |
|---|---|---|---|
| L1 | [l1-company-value](l1-company-value/README.md) | A user's company can be derived from the source domain, two ways | The Entra tenant; test accounts in both child domains |
| L2 | [l2-aws-wall](l2-aws-wall/README.md) | An AWS policy refuses every call from a session of the other company | A sandbox AWS organisation with Identity Center; L1's value |
| L3 | [l3-azure-hubs](l3-azure-hubs/README.md) | Three Virtual WAN hubs in one region put two firewalls on every path between the companies | A sandbox subscription; a lab circuit for the full test |
| L4 | [l4-steering](l4-steering/README.md) | The steering engine does "preferred, then usable", and the other exit tests of §4.8 | A lab Grid; four lab hosts |
| L5 | [l5-identity-pilot](l5-identity-pilot/README.md) | The nine measured tests of §11.4, on Okta and on Entra | A pilot group; the identity team's agreement |

**Order.** L1 first: L2 and L5 use its value. L3 and L4 depend on nothing here and can start on the same day.

## What has and has not been checked

Read this before trusting any of it.

| Checked | How |
|---|---|
| Every Terraform folder | `terraform validate` against the provider's schema. Provider versions are pinned in each folder's lock file |
| Every shell script | Syntax only (`bash -n`) |
| `l4-steering/healthz_stub.py` | Run locally: status codes, switches and bad input |
| `l4-steering/steer_probe.py` | DNS parser unit-tested; run against a real resolver |
| `l1-company-value/check.py` | Its decision logic, unit-tested. Not run against a tenant |

**Nothing here has been applied to a cloud account, a tenant or a Grid.** No credentials were available when it was written. A schema check proves the arguments exist, not that the result behaves as the design says. That is what the tests are for: treat the first apply in a sandbox as part of the test, and expect to fix things.

## Rules for running it

- **Sandbox only.** A sandbox subscription, a sandbox AWS organisation, a lab Grid, lab address space from the IPAM owner. Nothing here belongs in an account that holds either company's workloads.
- **One step changes something real people use**, and it defaults to safe: the Conditional Access policy in L5 blocks people once it is switched from report-only to enabled. Moving the pilot group's sign-in from Okta to Entra is the identity team's step and is not scripted here.
- **L3 bills by the hour.** Destroy it when the record is written.
- **Terraform state holds identifiers** of your tenant, accounts and groups. Keep it out of Git: `.gitignore` already excludes it. Use a remote backend if more than one person runs a test.
- **No secrets in files.** Credentials come from the environment or from an interactive sign-in.

## The record

Every test ends in a one-page record (§17.2): what was set up, what was measured, pass or fail, and the change to the design. Copy [RECORD-TEMPLATE.md](RECORD-TEMPLATE.md) into the test's folder as `RECORD.md`. L5 has its own sheet already.

A failure in wave 1 goes to the people who approved phase 0a before phase 0b starts.

## Waves 2 and 3

Tests L6 to L21 have no code here. Wave 2 (L6 to L19) needs clusters, a lab BIG-IP and a test zone at Cloudflare. Wave 3 (L20, L21) runs in phase 1, on real cells and data (§17.2).
