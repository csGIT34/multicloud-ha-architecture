# Proposal: a private application platform across Azure and AWS

**For:** my manager. **Read time:** five minutes.
**Status:** a proposal I wrote on my own time, away from work systems. It was drafted with AI assistance and its vendor claims were checked against public documentation. Nobody in the organisation has reviewed it. Nothing in it has been lab-tested.

---

## The problem

1. **Routine changes wait on a ticket.** When one of our applications needs a new hostname, a change to load balancing or a DNS record, central IT makes it. *[Fill in: how many such changes a month, and how long one typically takes.]*
2. **What happens when a region or a provider fails.** *[Fill in: our recovery position today, in one sentence, or the incident that made this matter.]*
3. **Who is affected.** *[Fill in: how many teams and services this covers.]*

These three numbers are the case. Without them this is a design looking for a problem.

## What I propose

One platform that every application team deploys to, built the same way in each region:

- **Private only.** Reached from the corporate network through the F5 and Infoblox estate we already own. Nothing internal faces the internet.
- **Self-service inside guardrails.** A team changes its own entry by pull request. A pipeline applies the change, and central IT approves the pipeline's rules. Central IT keeps every device and every policy. The pipeline holds the credential that writes to a device; no person does.
- **Survives a region, and later a provider.** Four US regions, two in each cloud, with PostgreSQL replicated between them and failover that is rehearsed on a schedule.
- **The two companies stay apart**, as they are today, with a separate instance each inside the shared tenants.

The pipeline alone, on the devices we have today, would fix problem 1. The platform is what problem 2 needs. If problem 2 does not carry the case, the pipeline alone is the smaller proposal to make.

The detail is in [ARCHITECTURE.md](ARCHITECTURE.md). What it asks of central IT, security and identity is in [BRIEF.md](BRIEF.md), which is three pages.

## It does not start with two clouds

The design argues against its own largest option. Two clouds roughly double the platform effort and remove one risk: a provider-wide outage or a forced exit. Nobody has yet stated a requirement that justifies that.

So the first two phases serve from Azure only. They deliver two regions in one cloud, which gives most of the availability for about half the effort. Adding AWS is a separate decision, taken later, with a working platform as the evidence. AWS is prepared alongside only if that requirement has been stated by then.

## What I am asking you for

1. **Tell me whether the problem is worth solving.** If the numbers above do not justify it, this stops here.
2. **If it is, sponsor one conversation** with central IT, security and identity, using the brief.
3. **In that conversation, ask for one thing: a lab phase.** Nineteen tests in sandbox accounts and on lab devices, each with a pass condition and a fallback written before it runs. It makes no purchase beyond trial licences and touches no production workload or device. Some tests need test accounts in live shared systems, such as the directory, and three need their owner's explicit agreement: an identity pilot for a named group, which the identity team runs and can reverse, and two that change a setting for the whole tenant or the GitHub enterprise. The lab phase tells us which parts of the design are wrong while changing them is still cheap. Its cost is people's time and some sandbox cloud spend. My assumption is a working group of about five people, part-time, for six to eight weeks: one each from network, the Infoblox administrators, security and identity, and me. Nobody who would do the work has estimated either.

## What you are not signing up to

| Not this | Because |
|---|---|
| A platform team | The design needs a standing team with on-call. It assumes eight to twelve engineers for one company's instance, as a placeholder. That is decided on the first lab results, before anything is built |
| AWS, or new circuits | Azure comes first. The Direct Connect order is its own decision, with its own contract |
| Replacing Okta | The design recommends Entra in front and proposes a pilot to measure it. The platform works with Okta in front. The decision belongs to the identity team |
| A budget | No total exists. The design lists quantities so that finance can price them. Licence prices are on request |
| A date | The planning assumption is 9 to 13 months from the start of the lab phase to both clouds serving traffic, before any application migrates, and not counting the wait for the AWS circuits. It is an assumption, not an estimate from the teams who would do the work |

## What could embarrass us, and what I have done about it

| Risk | Handling |
|---|---|
| **Nothing is tested** | The document says so on its first page, and lists the untested statements the design depends on (§27). The lab phase exists to test them |
| **I describe other teams' systems from the outside** | Where I state how central IT, security or identity work today, I may be wrong. The brief asks them; it does not tell them |
| **It is long** | About 3,300 lines. An approver needs the first 175. The rest is reference for the specialist who wants to check one section |
| **It touches the separation of the two companies** | The design keeps today's arrangement and adds controls inside it. I do not know which regulation governs the separation, and the design does not claim to satisfy one. Compliance should see it before it circulates widely |
| **It was written at home** | It names no company, no person and no system identifier. It does describe our structure, size and tooling closely enough to be recognised, including what we do not have licensed. Treat it as internal, and decide whether it can be shared as it is |

## Where to read next

| If you have | Read |
|---|---|
| 5 more minutes | [BRIEF.md](BRIEF.md) |
| 20 minutes | The decision summary and "The design in one page" at the top of [ARCHITECTURE.md](ARCHITECTURE.md) |
| A specialist to hand it to | The section for their area. Every section stands alone |
