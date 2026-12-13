# Decision brief: a private platform across Azure and AWS

**For:** central IT (network), security, identity.
**From:** the application teams.
**Asking for:** approval of phase 0 only, and answers to three questions.
**Full design:** [ARCHITECTURE.md](ARCHITECTURE.md), draft v11. Section numbers below (§) point into it.

---

## The request in one paragraph

Application teams want to run on AKS and EKS in four US regions with PostgreSQL, reached only from the corporate network, without waiting on a ticket for each change to load balancing or DNS. The design keeps F5 and Infoblox as the entry tier, keeps central IT as the owner of every shared device and guardrail, and keeps the two companies apart inside the shared tenants as they are today. We are asking you to approve phase 0: two to three months of lab work that proves or disproves the parts of the design that could be wrong. Phase 0 commits the organisation to nothing after it.

## What does not change

- **Nothing internal faces the internet.** Entry is Infoblox DNS, then regional BIG-IPs, over ExpressRoute and (new) Direct Connect. No public address on any internal cluster or appliance (§4).
- **Central IT owns the devices.** BIG-IP images, licences, upgrades and everything in `/Common`; the Infoblox Grid, zones and address plan; circuits and routing; hubs and firewalls; the Cloudflare accounts (§5.1).
- **The shared arrangement stays.** One forest, one Entra tenant, one AWS organisation, shared transport, shared-services staff serving both companies. The separation is built inside them (§25).
- **The corporate firewall between the two companies stays.** The cloud firewalls are added to it and do not rely on it (§25.4).
- **Customer applications stay behind Cloudflare** (§26).

## What we are asking central IT to change

| # | Change | Why | What you keep |
|---|---|---|---|
| 1 | **Application teams change their own entry by pull request.** A team edits a small file (hostname, regions, whether it writes); a pipeline renders the BIG-IP and DNS objects and applies them (§5.2, §5.3) | Today each change waits in a queue. The pipeline makes the common change take minutes | The pipeline's policy cannot change without your approval. Teams never hold a device credential. The pipeline refuses any name, pool member or address outside the team's own company and zone. Every change is in Git and in the device audit log |
| 2 | **One steering credential, held by a runner you own.** Region steering is global on either engine, so no company pipeline holds it. Company pipelines hand your runner the rendered objects and it refuses anything outside that company's steering zone and address block (§4.8) | Steering is the one place both companies' automation meets | The credential, the runner, and the check |
| 3 | **A region-steering engine.** F5 BIG-IP DNS is not licensed. Prove Infoblox DTC first; buy F5 DNS only if DTC fails its tests (§4.8) | DTC adds no new product and may already be licensed | The choice, after the proof of concept |
| 4 | **AWS private connectivity.** A redundant pair of hosted Direct Connect connections over Equinix Fabric in two US metros (§6.4) | AWS is not reachable from the corporate network today. This order gates phase 2, so it starts now | The circuits and the cloud router |
| 5 | **A firewall and a routing domain per company in each cloud region**, with a third segment for shared services (§25.4) | Every path between the companies then crosses two firewalls with separate rule bases. One wrong rule opens nothing | Every attachment and every rule base. Only your pipeline can attach a network |
| 6 | **A Cloudflare account per company**, in place of today's single account (§26.6, §26.7) | API tokens are account-wide. One account cannot separate the two companies' automation | Both accounts, the zones, WAF profiles and tokens |

## What we are asking security and identity to accept

| # | Item | The risk | The control |
|---|---|---|---|
| 1 | **A `company` value on every user**, derived from the source domain and never typed by a person (§25.3) | It becomes the key for the AWS wall. Whoever can change it can cross | Four tier-0 controls, all yours, all alarmed: account placement, synchronisation rules, the claim on the AWS application, the Identity Center mapping |
| 2 | **An identity pilot: a named group signs in at Entra directly, without Okta in front** (§11.4) | It touches the federation | Microsoft's staged rollout. Everyone outside the group is untouched; it is reversed by removing people from the group. The outcome is the identity team's decision |
| 3 | **Administering a system and reading its data become separate roles** in the protected company's estate (§25.8) | Today an administrator role can read everything | The admin role cannot read Secrets, open a shell in an application's pod, decrypt with data keys or copy a snapshot. Reading data is a separate elevation with a record |
| 4 | **Automatic base-image updates merge without a human approval** (§11.9) | One bot is on the bypass list of the review rule | A required check holds the bot to base-image tag and digest changes and refuses anything else. Without this, a critical fix waits on one approval per repository. The fallback is exactly that approval |
| 5 | **Wiz by CLI, sensor and connector; no admission controller.** The single point that decides whether a pod starts is a signature check in the cluster (§11.8) | Pod start depends on that check | Three replicas, fails closed, and it is in the failure table (§14) |

## What it costs central IT

No total is given: licence prices are on request. The quantities, for both companies:

| Line | Quantity | Note |
|---|---|---|
| Regional BIG-IP VE | 24: three per region per company | Internal zone only |
| Infoblox vNIOS in the clouds | 8: two per region | Shared |
| Region steering | DTC on ten Grid members, or BIG-IP DNS on six listeners | New purchase unless DTC is already held |
| Azure hubs with firewalls | 6: per region, one per company and one for shared services | A shared design would have 2. This is the price of two rule bases between the companies |
| AWS inspection and egress VPCs | 4: one per company per region | |
| Direct Connect | A redundant pair in each of two metros, plus the Fabric Cloud Router packages | Shared |
| People | Roughly two people's time from the network team during the build; about one from security and identity through phases 0 and 1 | Planning assumptions, not estimates by your teams |

The cheaper alternative to the hubs is one hub per region with the companies separated by firewall policy. It saves four hubs and firewalls and leaves one rule base between the companies (§25.7). That is decision 8 in the design, and it is yours.

## What phase 0 is

Five tests can change the foundations. They need only sandbox accounts and subscriptions in the existing tenants (§17.2). Starter code is in [lab/](lab/README.md).

| Test | Proves | If it fails |
|---|---|---|
| L1 | The `company` value can be derived from the source domain | It is set by the joiner process and checked nightly |
| L2 | An AWS policy refuses every call from a session of the other company | Assignments only through the pipeline, with event checks |
| L3 | Three Virtual WAN hubs in one region put two firewalls on every path between the companies | A hub-and-spoke network per company with its own gateway |
| L4 | The steering engine does "preferred, then usable" and can be reversed in ten minutes | The other engine |
| L5 | The identity pilot's nine measured tests | Okta stays in front |

Sixteen more tests follow in two waves. Each has a pass condition written before it runs and a stated fallback. Each ends in a one-page record.

**What phase 0 needs from you:** a sandbox subscription and a sandbox AWS organisation; a lab BIG-IP and a lab Grid member; a pilot group of users; named people for the roles in the table above.

## Three questions that cost nothing to answer

| # | Question | For | Why it matters |
|---|---|---|---|
| 1 | Is Infoblox DTC licensed on the Grid, and do the licences cover vNIOS members in AWS and Azure? In Grid Manager: *Grid → Licenses*, feature "DNS Traffic Control" | Grid administrators | It decides whether region steering is a new purchase |
| 2 | Which regulation and jurisdictions require the two companies to be separate? | Compliance | Only for mapping controls to evidence (Appendix C). The design does not wait on it |
| 3 | What address block can each company have in each cloud region, and one for shared services? | IPAM owners | Everything is built on the address plan. Blocks must not overlap anything on the corporate network |

## What is not known

- **Nothing here is lab-tested.** That is what phase 0 is for. §27 lists every design statement that is still untested.
- **Prices** for F5, Infoblox, Buoyant and Equinix are not in the design.
- **The platform team's size** for two instances is not estimated.
- **Whether two clouds are required** is decision 1 in the design. Without a stated requirement, the same design with one cloud left out gives most of the availability for about half the effort. Phases 0 and 1 build exactly that, on Azure, so the decision can wait until there is a working platform to look at.

## What we need back

1. Approval to run phase 0, or the objections that stop it.
2. Answers to the three questions.
3. A named contact in network, security and identity.
