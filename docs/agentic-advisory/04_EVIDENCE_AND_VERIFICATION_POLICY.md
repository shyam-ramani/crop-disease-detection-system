# Agentic advisory: evidence rules

For: the team and the agriculture expert. Date: 27 December 2026.

**A step is used only if a person of the team read its source in full, the source sells nothing, and it covers Gujarat. "Verified official" means that an
official source says it. It does not mean that an expert approved it.**

## Kinds of sources

| Class | Meaning |
| --- | --- |
| A | Official government body or national institute |
| B | Peer-reviewed paper |
| C | University or international institute |
| D | Extension service |
| E | Company or news |
| F | Everything else |

## State of a claim

| State | When | Used as a step |
| --- | --- | --- |
| `VERIFIED_OFFICIAL` | Usable, and at least one class A source read in full | Yes, as a draft |
| `SUPPORTED` | Usable, from other sources read in full | Yes, as a draft |
| `PARTIALLY_SUPPORTED` | Source is clear, but not for Gujarat | No |
| `CONFLICTING` | Sources disagree | No. The reader is told |
| `EXPERT_REVIEW_REQUIRED` | An open question is noted, or all its pages are gone | No for an open question. A step with dead links stays, marked |
| `INSUFFICIENT` | Source not read in full, or commercial only | No |
| `UNVERIFIED` | No source | No |

`withheld_claims` lists each claim that was left out, with its reason.

## Papers found by search

They are for the expert. The code checks the title and abstract for crop, disease and region, names each limit, and leaves the year empty if it is missing.
A record is dropped if it was withdrawn, has no DOI, or contains text that gives orders to a program. No paper can become a step without a person who reads
it and adds it to the knowledge base.

## What the rules do not do

They do not understand a text. They compare fixed marks that people set in the knowledge base. A wrong mark there leads to a wrong grade here.
