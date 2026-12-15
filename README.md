# A private application platform across Azure and AWS

A design proposal for one platform that every application team deploys to: private only, self-service inside guardrails, and built to survive the loss of a zone, a cluster, a region or a whole cloud provider. It runs on AKS and EKS with PostgreSQL as the system of record, behind the F5 and Infoblox estate the organisation already owns, for an organisation of two companies that are kept apart.

> [!IMPORTANT]
> **Status: a proposal for review.** Nobody in the organisation has reviewed it, and nothing in it has been lab-tested. It asks for one thing: a lab phase that tests it. Treat it as internal.

![One company's internal zone: private only, two clouds, four regions](diagrams/01-topology.svg)

## Start here

| If you are | Read | Time |
|---|---|---|
| A manager deciding whether to back it | [PROPOSAL.md](PROPOSAL.md) | 5 minutes |
| Central IT, security or identity | [BRIEF.md](BRIEF.md): what is asked of you, what you keep, and where it leads | 10 minutes |
| An approver | The [decision summary](ARCHITECTURE.md#decision-summary) and [the design in one page](ARCHITECTURE.md#1-the-design-in-one-page) | 20 minutes |
| A specialist checking one area | The section for that area in [ARCHITECTURE.md](ARCHITECTURE.md). Each section stands alone | As needed |
| Compliance | [§25, two companies in one estate](ARCHITECTURE.md#25-two-companies-in-one-estate), then [notes/separation-background.md](notes/separation-background.md) | 20 minutes |

## What is being asked for

**A lab phase, and nothing else.** Nineteen tests in sandbox accounts and on lab devices, each with a pass condition and a fallback written before it runs. No purchase beyond trial licences. No production workload or device is touched, and any test that needs a live shared system runs only with its owner's agreement.

Agreeing to the lab phase does not agree to a platform team, to AWS, to new circuits, to replacing Okta, to a budget or to a date. Those are later decisions, taken with the lab results in hand. The plan is in [§17.2](ARCHITECTURE.md#172-lab-plan).

## The design in six lines

| | |
|---|---|
| **Private only** | Internal applications have no public listener and no public DNS record. Entry is Infoblox DNS, a region-steering engine, and a BIG-IP tier in each region, over private circuits |
| **Cells** | Every cluster is a complete, independent cell: 2 clouds × 2 regions × blue/green. A failed cell is removed by a traffic decision alone |
| **Data** | PostgreSQL on CloudNativePG, one write primary per database group, a promotable replica cluster in every other region. Promotion across clouds is decided by a person and executed by automation |
| **Self-service** | A team changes its own entry by pull request. A pipeline applies it and refuses anything outside the team's own scope. Central IT keeps the devices and approves the pipeline's rules |
| **Two companies** | Each company gets its own instance inside the shared tenants, with a firewall and a routing domain of its own in every region |
| **One cloud first** | The first two phases serve from Azure only. Two clouds roughly double the effort and remove one risk, so adding AWS is a separate decision that needs a stated requirement |

## Targets

Design targets, to be proven by drills. They are not vendor guarantees and none has been measured.

| Failure | Recovery time | Data lost |
|---|---|---|
| Pod, node or availability zone | Under 1 minute | None |
| A bad platform change in a cluster | Under 5 minutes | None |
| The application tier of a region | Under 2 minutes | None |
| The primary region, or the primary's whole cloud | 15 minutes or less | Seconds; target 30 seconds or less |

Reads are designed for 99.99 % and writes for 99.95 %, measured separately because they fail differently.

## Diagrams

| | | |
|---|---|---|
| [1. Topology](diagrams/01-topology.svg) | [2. Network](diagrams/02-network.svg) | [3. Data tier](diagrams/03-data-tier.svg) |
| [4. Blue/green](diagrams/04-blue-green.svg) | [5. Entry path](diagrams/05-entry-path.svg) | [6. Access model](diagrams/06-access-model.svg) |
| [7. Identity](diagrams/07-identity.svg) | [8. Trust boundaries](diagrams/08-trust-boundaries.svg) | [9. Accounts](diagrams/09-accounts.svg) |
| [10. Environments](diagrams/10-environments.svg) | [11. Two companies](diagrams/11-two-companies.svg) | [12. Internet edge](diagrams/12-internet-edge.svg) |
| [13. Image management](diagrams/13-images.svg) | | |

They show the target state with both clouds built. To rebuild them: `python3 diagrams/build.py`.

## What is not known

- **Whether it works.** Nothing is lab-tested. [§27](ARCHITECTURE.md#27-what-is-still-open) lists the untested statements the design depends on, each with its test number.
- **Whether two clouds are required.** Nobody has yet stated the requirement.
- **What it costs.** Quantities are listed so that finance can price them. Licence prices are on request.
- **How other teams' systems work today**, beyond what an application team can see. The brief asks; it does not tell.
- **Which regulation governs the separation of the two companies.** The design keeps today's arrangement and does not claim to satisfy any rule.

## In this repository

| Path | What it is |
|---|---|
| [PROPOSAL.md](PROPOSAL.md) | One page for a sponsor |
| [BRIEF.md](BRIEF.md) | Three pages for central IT, security and identity |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The design: 27 sections and three appendices, including a log of every vendor claim that was checked |
| [diagrams/](diagrams/) | Thirteen diagrams and the script that generates them |
| [notes/](notes/separation-background.md) | Background reading on published separation rules. An engineer's reading, not advice |
| [lab/](lab/README.md) | Unrun starter code for the first five lab tests. An illustration of the lab plan, not part of the ask |
