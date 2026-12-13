# Brief: a private application platform across Azure and AWS

**For:** central IT (network), security, identity.
**From:** application development; drafted by one engineer, sponsor to be named. A proposal, not yet reviewed by anyone in the organisation.
**Asking for:** agreement to a lab phase, and answers to three questions.
**Full design:** [ARCHITECTURE.md](ARCHITECTURE.md). Section numbers below (§) point into it.

---

## The request

This proposes one private platform for application teams to deploy to: AKS first, reached only from the corporate network through the F5 and Infoblox estate, with PostgreSQL replicated between regions, and with routine changes to an application's entry made by pull request and not by ticket.

**It starts in one cloud.** The first two phases serve from Azure only, in two regions. Adding AWS is a later and separate decision (decision 1 in the design), and AWS is prepared alongside only if that decision has been made. Nobody has yet stated a requirement that justifies two clouds, and the design says so.

**We are asking for a lab phase only** (phase 0a, §17): nineteen tests in sandbox accounts and on lab devices, each with a pass condition and a fallback written before it runs. It makes no purchase beyond trial licences. It touches no production workload and no production device. Some tests need test objects in live shared systems: test users and groups in the directory, a test zone at Cloudflare, test repositories in GitHub. Three need their owner's explicit agreement and do not run without it: the sign-in pilot for a named group (§11.4), and two that change a tenant-wide or enterprise-wide setting (L18, L19, §17.2).

**Agreeing to the lab phase agrees to none of the changes in the tables below, except the identity pilot, which is identity's to grant separately.** The lab phase tests whether they are worth asking for. They are listed so that you can see where this leads before you spend time on it.

Much of this describes your systems from the outside. Where it is wrong about how they work today, that is the first thing we need to hear.

## What does not change

- **Nothing internal faces the internet.** Entry is Infoblox DNS, then regional BIG-IPs, over the private circuits. No internal cluster or appliance has a public address (§4).
- **Central IT owns the devices and the policy.** BIG-IP images, licences, upgrades and shared objects; the Infoblox Grid, zones and address plan; circuits and routing; hubs and firewalls; the Cloudflare accounts (§5.1).
- **The two companies stay in shared tenants, as today.** One forest, one Entra tenant, one AWS organisation, shared transport, shared-services staff serving both. The design builds a separate instance for each company inside them (§25).
- **The corporate firewall between the two companies stays.** Cloud firewalls are added to it and do not rely on it (§25.4).
- **Customer applications stay behind Cloudflare** (§26).

## Where this leads: central IT

None of these is decided by the lab phase. The last column says when each would come to you.

| # | Change | Why | What you keep | Decided |
|---|---|---|---|---|
| 1 | **Application teams change their own entry by pull request.** A team edits a small file: hostname, regions, whether it writes. A pipeline renders the BIG-IP and DNS objects and applies them (§5.2, §5.3) | So that a routine change does not need a ticket | The pipeline's policy cannot change without your approval. Teams are not given a device credential. The pipeline's runner is: it holds an Administrator credential for each device, one runner per company per region, operated by the platform team (§5.3). That runner is therefore fully trusted on its three devices, and accepting that is the main thing this row asks of you. The pipeline is designed to refuse any name, pool member or address outside the team's own company. Every change is in Git and in the device audit log | After lab tests L7 and L8 |
| 2 | **One steering credential, on a runner you own.** Region steering is global on either engine, so no company's pipeline holds the credential. Company pipelines hand your runner the rendered objects (§4.8) | Steering is the one place where both companies' automation meets | The credential, the runner, and the check that refuses anything outside the requesting company's zone and addresses | With the steering engine |
| 3 | **A region-steering engine.** F5 BIG-IP DNS is not licensed. The design proposes proving Infoblox DTC first and buying F5 DNS only if DTC fails (§4.8) | DTC adds no new product and may already be licensed | The choice | After lab test L4 (§4.8) |
| 4 | **A rebuild cycle for the regional BIG-IPs.** The design replaces instances from a new image about every six weeks instead of patching them in place (§4.6) | Instances stay identical and patched | The images and the schedule. This is new operating work for your team, and it is your call whether it is acceptable | Before the first BIG-IP is built (phase 0b) |
| 5 | **AWS private connectivity.** A redundant pair of hosted Direct Connect connections over Equinix Fabric in two US metros (§6.4) | AWS is not reachable from the corporate network today | The circuits and the cloud router | Its own decision, with its own contract (design decision 4). Needed only if AWS is added |
| 6 | **A firewall and a routing domain per company in each cloud region**, with a third segment for shared services (§25.4) | So that every path between the companies crosses two firewalls with separate rule bases, and one wrong rule is not enough to open a path | Every attachment and every rule base. Only your pipeline can attach a network | After lab test L3 (design decision 8) |
| 7 | **A Cloudflare account per company**, in place of today's single account (§26.6, §26.7) | API tokens are account-wide. One account cannot separate the two companies' automation | Both accounts, the zones, WAF profiles and tokens | Design decision 9. Needed only for the customer-facing zone |

## Where this leads: security and identity

| # | Item | The risk | The control | Decided |
|---|---|---|---|---|
| 1 | **A `company` value on every user**, derived from the domain the account is synchronised from and never typed by a person (§25.3) | It becomes the key for separating the companies in AWS. Whoever can change it can cross | Four controls, all yours and all alarmed: where accounts are created, the synchronisation rules, the claim sent to AWS, and the mapping in IAM Identity Center | After lab tests L1 and L2 |
| 2 | **An identity pilot.** A named group signs in at Entra directly, without Okta in front, and the same nine tests are run both ways (§11.4) | It touches the federation | Microsoft's staged rollout: everyone outside the group is untouched, and it is reversed by removing people from the group. **The platform works with Okta in front.** The design recommends Entra, says what is given up without it (§11.2), and leaves the decision with the identity team | The identity team, before the lab phase. This is the one part of the lab phase that is not a sandbox |
| 3 | **Administering a system and reading its data become separate roles** in the protected company's estate (§25.8) | Standard administrator roles, such as cluster administrator or subscription Owner, can read everything they administer | An administrative role that cannot read Secrets, open a shell in an application's pod, decrypt with data keys or copy a snapshot. Reading data is a separate elevation with a record | After lab test L17 |
| 4 | **How base-image fixes are merged** (§11.9). Two options: a bot merges base-image updates with no human approval, held to that kind of change by a required check; or one human approves each | The first puts a bot on the bypass list of the review rule. The second makes a critical fix wait on one approval in every repository | The design's response deadlines assume the first. With the second they are reset to what is measured. Your choice | After lab test L11 |
| 5 | **Wiz by CLI, sensor and connector, with no admission controller.** The one check that decides whether a pod starts is a signature check inside the cluster (§11.8) | Pod start depends on that check | It runs three replicas and fails closed. Its failure is in the failure table (§14) | With the platform design |

## Quantities

No total is given: licence prices are on request. These are the quantities for both companies with both clouds built. With Azure only, the AWS lines go and the BIG-IP and vNIOS counts halve.

| Line | Quantity | Note |
|---|---|---|
| Regional BIG-IP VE | 24: three per region per company | Internal zone only |
| Infoblox vNIOS in the clouds | 8: two per region | Shared by both companies |
| Region steering | DTC on ten Grid members (the eight above and two on-premises), or BIG-IP DNS on six listeners | A new purchase unless DTC is already held |
| Azure hubs with firewalls | 6: in each region, one per company and one for shared services | A shared design would have 2. The other four are the price of two rule bases between the companies |
| AWS inspection and egress VPCs | 4: one per company per region | |
| Direct Connect | A redundant pair in each of two metros, with the Fabric Cloud Router packages | Shared |
| A platform team | Eight to twelve engineers was assumed for one company's instance. Two instances are not estimated | The design depends on this team existing (§24). It is not a central IT team |
| Your people | We need your estimate. The design's placeholder is two people's time from the network team during the build, and one from security and identity through the first two phases | Placeholders, made without asking you |

The cheaper alternative to six hubs is one hub per region with the companies separated by firewall policy. It saves four hubs and firewalls and leaves one rule base between the companies (§25.7).

## The lab phase

Five tests can change the foundations, so they run first (§17.2).

| Test | Question | If the answer is no |
|---|---|---|
| L1 | Can the `company` value be derived from the source domain? | It is set by the joiner process and checked nightly |
| L2 | Does an AWS policy refuse every call from a session of the other company? | Assignments only through the pipeline, with a check on every assignment event |
| L3 | Do three Virtual WAN hubs in one region put two firewalls on every path between the companies? | A hub-and-spoke network per company with its own gateway |
| L4 | Does the steering engine send clients to regions that can write, then to regions that can only serve, and can a bad change be reversed in ten minutes? | The other engine |
| L5 | What do the nine identity tests measure, with Okta in front and with Entra direct? | Okta stays in front |

Fourteen more follow. Each ends in a one-page record: what was set up, what was measured, and the change to the design.

**What the lab phase would need from you:** a sandbox subscription and a sandbox AWS organisation; a lab BIG-IP and a lab Grid member; test users in each child domain; a test zone at Cloudflare and three test repositories; a pilot group, if identity agrees; and someone from each team to say when we have your systems wrong.

Unrun starter code for tests L1 to L5 exists and is offered to whoever would own each test.

## Three questions

| # | Question | For | Why it matters |
|---|---|---|---|
| 1 | Is Infoblox DTC licensed on the Grid, and do the licences cover vNIOS members in AWS and Azure? | Grid administrators | It decides whether region steering is a new purchase |
| 2 | Which rule or policy requires the two companies to be kept apart, and who in compliance should see this design? | Compliance | The design keeps today's arrangement and does not claim to satisfy any rule. Compliance should read it before it goes further |
| 3 | Could each company have an address block of its own in each cloud region, with one for shared services? | IPAM owners | Everything is built on the address plan |

## What is not known

- **Nothing here is lab-tested.** §27 lists the untested statements the design depends on.
- **How your systems work today**, beyond what application teams can see.
- **Prices** for F5, Infoblox, Buoyant and Equinix.
- **The size of the platform team** for two companies.
- **Whether two clouds are required.**

## What we would like back

1. Agreement to the lab phase, or what would need to change for you to agree.
2. Answers to the three questions.
3. A contact in network, security and identity.
