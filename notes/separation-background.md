# Background: published rules for separating a ratings business from an affiliate

**What this is.** An engineer's reading of published rules for the kind of separation the organisation has described by example: a ratings business kept apart from its analytics affiliate. It was used to choose design defaults in [ARCHITECTURE.md, §25.8](../ARCHITECTURE.md#258-what-the-wall-is-for).

**What this is not.** It is not advice. It does not say that any of these rules applies to the organisation, and it does not say that the design meets any of them.

**Whose question it is.** Compliance. Which regulation and which jurisdictions apply has not been named (ARCHITECTURE.md, §27). When they are, compliance reads the design against them, and the defaults in §25.8 are revisited.

Section numbers below refer to ARCHITECTURE.md.

## What those rules ask for

The texts read were the US rules for rating organisations (Exchange Act section 15E and SEC rules 17g-2, 17g-4, 17g-5 and 17g-8), the EU regulation on credit rating agencies (1060/2009) with ESMA's guidelines and DORA, and IOSCO's code of conduct. The sources are listed at the end.

| The rules, as read | In their words | The design default it suggested |
|---|---|---|
| Are about people and information, not infrastructure | No text read requires separate infrastructure, directories or administrators. IOSCO asks a rating business to be separated "operationally, legally, and, if practicable, physically" from conflicting businesses | The texts read do not say how much structure is enough, and this note draws no conclusion on it. The default is an instance per company, with most attention on who can reach information (§25.3, §25.8) |
| Protect confidential and non-public information, including a rating not yet published | No "inappropriate dissemination within and outside" the organisation; no sharing "with rating analysts and employees of any person directly or indirectly linked to it by control" | That data is classed restricted (§19.6). Who can reach it, and who did, has to be answerable at any time |
| Limit access to need | "Only authorised individuals have access to information and tools on a need to know and least privilege basis", with reviews of the access lists | Elevation instead of standing access (§11.3); access reviews (Appendix C) |
| Allow shared and group functions, on conditions | Activities "may be carried out at group level" if that does not impede oversight or supervision; in the EU an intra-group IT provider is treated as a third-party provider, under a written agreement | The texts read allow shared functions on conditions. Whether that covers the organisation's shared services is for compliance. The default is a written agreement, service levels and oversight by the company served (§24.3; §25.8, point 6) |
| Are examined on access by contractors and affiliates | SEC staff have reported organisations that "lacked sufficient policies and procedures and controls concerning contractors' or non-NRSRO affiliates' access to information", and one where staff "may have had access to confidential information outside of their area of responsibility" | The default is that administering the protected company's systems and reading its data are separate roles, and each read is approved and recorded (§25.8, point 2) |
| Require records | Three years in the US, five in the EU, including who took part in a rating and the communications about it | Retention is set when the rule is named; five years is the planning figure, the longer of the two read (§25.8, point 7). The business records themselves are the application's, not the platform's |

Two further points from the same texts:

- One examination summary reports a confidentiality control that was switched off with nothing in its place. The default it suggested: a control on the wall is not removed without its replacement (§25.8, point 5).
- DORA, where it applies, asks the regulated entity for a written agreement with an intra-group ICT provider and for a register of such arrangements. The default it suggested: shared services works under a written agreement with each company it serves (§25.8, point 6).

## What this reading leaves out

- Which regulation and which jurisdictions apply. The reading used the published rules for the kind of separation described, not rules known to apply to the organisation.
- The texts read are silent on a shared directory, a single forest and tenant-wide roles. The organisation works with all three today, with shared services serving both companies (§25.1). What the applicable rule says about them is part of the question for compliance.
- Where people talk: chat, meetings, file sharing and mail are outside the platform design (§25.8).

## Sources

Read in December 2026, from primary sources. The US text was read from Cornell's copy of the regulations.

| Finding | Status | Source |
|---|---|---|
| SEC rule 17g-4 requires procedures against "inappropriate dissemination within and outside" the organisation of material non-public information, and of a pending rating action before publication | Found | [17g-4](https://www.law.cornell.edu/cfr/text/17/240.17g-4) |
| SEC rule 17g-5 bars anyone who determines ratings from taking part in sales or marketing "of a product or service of an affiliate". Nothing in it addresses the systems of other businesses | Found | [17g-5](https://www.law.cornell.edu/cfr/text/17/240.17g-5) |
| SEC rule 17g-2: records kept three years, including who took part in each rating and internal and external communications | Found | [17g-2](https://www.law.cornell.edu/cfr/text/17/240.17g-2) |
| SEC staff examination summaries report weak controls over "contractors' or non-NRSRO affiliates' access to information" (2014) and staff with access "outside of their area of responsibility" (2017) | Found | [2014](https://www.sec.gov/ocr/reportspubs/special-studies/nrsro-summary-report-2014.pdf), [2017](https://www.sec.gov/ocr/reports-and-publications/special-studies/nrsro-summary-report-2017.pdf) |
| EU regulation 1060/2009, Annex I: rating staff "do not share confidential information" with staff of group entities not involved in rating; records kept five years; outsourcing must not impair internal control or supervision (Article 9) | Found, in the consolidated text of 2025-01-17 | [1060/2009](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:02009R1060-20250117) |
| ESMA's internal-control guidelines of 2026: access "on a need to know and least privilege basis"; activities "may be carried out at group level" if oversight and supervision are not impeded. DORA lists credit rating agencies and treats intra-group ICT providers as third-party providers | Found | [ESMA guidelines](https://www.esma.europa.eu/sites/default/files/2026-05/ESMA80-634726060-3082_Guidelines_on_Internal_Controls_for_Benchmark_Administrators__Credit_Rating_Agencies_and_Market_Transparency_Infrastructures.pdf), [DORA](https://eur-lex.europa.eu/legal-content/EN/TXT/HTML/?uri=CELEX:32022R2554) |
| IOSCO code, 2.5: separate the rating business "operationally, legally, and, if practicable, physically" from conflicting businesses. The code does not mention IT systems | Found | [IOSCO code](https://www.iosco.org/library/pubdocs/pdf/IOSCOPD482.pdf) |
| None of these texts requires separate IT infrastructure, directories or administrators, and none addresses a shared directory, tenancy or network segmentation between affiliates | This note's reading, not a legal opinion | As above |
