# A private application platform across Azure and AWS

A proposal for a private, highly available application platform on AKS and EKS, with PostgreSQL and blue/green cells in four US regions, for an organisation of two companies that are kept apart.

**Status:** a proposal for review. Not reviewed inside the organisation. Nothing in it has been lab-tested.

| Read | For | Length |
|---|---|---|
| [PROPOSAL.md](PROPOSAL.md) | A manager deciding whether to back it | One page |
| [BRIEF.md](BRIEF.md) | Central IT, security and identity: what is asked of them and where it leads | Three pages |
| [ARCHITECTURE.md](ARCHITECTURE.md) | The design. Approvers need its decision summary and first section; each later section is reference for one specialist | Long |
| [diagrams/](diagrams/) | The thirteen diagrams used in the design | |
| [notes/separation-background.md](notes/separation-background.md) | Compliance: an engineer's reading of published separation rules, used to choose defaults. Not advice, and not a claim that the design meets any rule | Two pages |

`lab/` holds unrun starter code for the first five lab tests. It illustrates the lab plan in §17.2 of the design and is not part of what is being asked for.

To rebuild the diagrams: `python3 diagrams/build.py`.
