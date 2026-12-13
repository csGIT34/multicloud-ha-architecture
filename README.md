# Multi-cloud HA architecture

A design for a private, highly available application platform across Azure (AKS) and AWS (EKS), with PostgreSQL and blue/green cells in four US regions, for an organisation of two companies that must be kept apart.

| | |
|---|---|
| [ARCHITECTURE.md](ARCHITECTURE.md) | The design, in one document. Start with its decision summary |
| [BRIEF.md](BRIEF.md) | Three pages for central IT, security and identity: what is asked of them |
| [lab/](lab/README.md) | Starter code for the first five lab tests of phase 0 |
| [diagrams/](diagrams/) | The thirteen diagrams, and `build.py`, which generates them |

**Status:** draft for review. Nothing in the design has been lab-tested; §17.2 of the design is the plan for that.

To rebuild the diagrams: `python3 diagrams/build.py`.
