# Blind tender family: selection rule (written before any document was opened)

Recorded 2026-11-05 (UTC), after the system freeze at 2026-11-05T18:07:03Z (`snapshots/v0.3.0_pre_blind`).

**Rule.** On the issuer page "Empanelment by NeGD" (https://negd.gov.in/empanelment-by-negd/, fetched 2026-11-05), take
the most recent tender family that (a) is not 2025_DIT_885957_1 or its 2026 re-opening and (b) lists a base document
and at least one corrigendum. Accept that family whatever it contains, and add every revision the issuer published for
it. Do not try other families to find a better-looking result.

| Order on the page (newest first) | Family | Has a corrigendum listed? | Decision |
|---|---|---|---|
| 1 | UI/UX designers rate contract (F. No. N22018/4/2019) | no | skip (rule b) |
| 2 | AI/ML RFE 2025_DIT_885957_1 | yes | excluded: diagnostic family |
| 3 | On-premises security audit rate contract 2026_DIT_900413_1 | no | skip (rule b) |
| 4 | **Call Centre agencies, 2025_DIT_890571_1** | **yes** | **selected** |
| 5 | Multi-channel messaging RFE 2025_DIT_882655_1 | yes | not reached. A web-search snippet about it was seen earlier, so it would not count as untouched anyway |

Nothing in the selected family was used to develop or tune the system. Expected answers are drafted by the coding agent
after the freeze, stored only in the label file, and must be validated by a human reviewer.
