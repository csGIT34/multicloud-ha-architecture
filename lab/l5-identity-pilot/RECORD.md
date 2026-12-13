# L5 record: the nine tests of §11.4

One sheet per pilot. Fill each cell with what was measured, not with "pass". Times are wall-clock, with the date.

| Run | Date | Run by | Pilot users |
|---|---|---|---|
| Okta in front | | | |
| Entra direct | | | |

| # | Test | What is measured | Okta in front | Entra direct | Expected to favour |
|---|---|---|---|---|---|
| 1 | A developer reaches their own namespace on AKS, and is refused another team's | Whether phishing-resistant MFA and device state can be required at the cluster API. Number of services that must be up to sign in | | | Entra |
| 2 | An engineer obtains admin for one hour with approval, on an Azure subscription, an AWS account, AKS and EKS; it expires unaided | Whether it works with products already owned. Time from activation to working access. How long access outlives expiry. Quality of the audit record | | | Entra |
| 3 | A developer reaches their team's AWS account and their namespace on EKS, and is refused another team's | Time from group change to working access. Whether device state is enforced | | | Equal for sign-in; Entra for device state |
| 4 | A user in more than 200 groups signs in to Argo CD and to Git | Correct roles, by name, without manual mapping | | | Okta, unless the flat-group rule is applied |
| 5 | A central IT administrator reaches a BIG-IP; an application-team member tries to | The administrator is forced through the jump host and MFA. The team member has no route and no account | | | Equal |
| 6 | A leaver is disabled in Active Directory | Time until access is gone from Azure, AWS, AKS, EKS, Git (including tokens and SSH keys) and Argo CD, including live sessions | | | Unknown: measure |
| 7 | Each provider is made unreachable in turn | Applications keep serving. Break-glass works. Which sign-ins fail when only Okta is down, and when only Entra is down | | | Entra |
| 8 | Cost | Licences needed beyond those already owned, for the platform population | | | Equal for sign-in; Entra for privileged access |
| 9 | A user of company B is assigned to an account, a subscription, a cluster and an organisation of company A | AWS refuses every call by the session tag. The other assignments are refused by the pipeline, or alarmed as they happen | | | Neither: the result must be the same with both |

## Result

| | |
|---|---|
| Tests that favoured Entra | |
| Tests that favoured Okta | |
| Tests with no difference | |
| Anything that surprised | |
| The identity team's decision | |
| Change to ARCHITECTURE.md | |
