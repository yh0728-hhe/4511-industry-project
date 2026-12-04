# What Funding Y can be defined as, and what each definition measures

Date: 2026-11-07. **A recommendation, not a decision.** Nothing is frozen, no
model has been run, and no negative label is assigned anywhere.

The backtest's decision point is 2024-04-04 and the outcome window is
(2024-04-04, 2026-04-04]. The question "did this company raise money in the
window" turns out to have two different answers depending on which date you use,
and the cohort's data makes the gap between them unusually large.

---

## The two dimensions, and what the cohort actually supports

| | Y-A: disclosure in window | Y-B: transaction in window |
| --- | --- | --- |
| question | was a funding event publicly **disclosed** inside the window? | can a funding **transaction** be confirmed to have occurred inside it? |
| answered by | registry `announced_on`; company, investor or press announcements | a Form D **date of first sale**, filed by the company itself |
| date meaning | when the world was told | when securities were first sold |
| companies YES | **93 / 240** | **12 / 240** |
| companies UNKNOWN | 147 | 228 |

Cross-tabulated:

```
                        transaction YES   transaction UNKNOWN
  disclosure YES               11                 82
  disclosure UNKNOWN            1                146
```

Plus, outside both dimensions:

```
funding known, window attribution undetermined    13
SPV indirect lead only                             5
conflict-held                                      6
```

**The single most important number here is 82.** Eighty-two companies have a
date saying when a round was *announced* and no evidence at all of when the money
moved. Any Y built on announcement dates is built on those 82.

## What Y-A measures, and what it cannot

**Measures:** whether the market learned, inside the window, that this company
had raised. That is a real and defensible outcome variable. It is what a
practitioner reading the press at the end of the window would have believed, and
it is the only dimension with enough coverage to train or evaluate on.

**Cannot measure:** when the money arrived. Three cases in this cohort show the
gap directly:

* **Greenboard** — press announced a $4.5M seed on 2024-05-08, inside the window;
  the registry dates the same round 2024-04-03, one day before the cutoff.
* **Octolane** — a company release on 2025-04-14 announced a $2.6M seed; the
  registry holds $2.1M on 2024-03-07 plus $500K on 2024-04-03, summing to exactly
  $2.6M. The release reads as a cumulative pre-cutoff total, disclosed 13 months
  later.
* **Veles** — a notice signed 2024-05-23, inside the window, reports a first sale
  on 2024-03-18, before the cutoff.

**The look-ahead risk specific to Y-A:** a disclosure date is set by the company's
PR calendar, which correlates with how well the company is doing. A company that
raised quietly before Demo Day and announced it later lands in Y-A as a positive
on the strength of its communications choice, not its financing. A company that
raised in the window and never announced lands as UNKNOWN. Y-A therefore partly
measures *willingness and ability to publicise*, and the write-up has to say so.

Also, **65 registry rounds in this cohort carry `announced_on` 2024-04-03 and 17
carry 2024-03-01** — batch-entry conventions for the W24 Demo Day period, not
real dates. Y-A inherits that: companies whose only round sits on a convention
date are pushed just outside the window by a placeholder.

## What Y-B measures, and what it cannot

**Measures:** that this company itself sold securities on a dated day inside the
window, reported by the company to a regulator within 15 days of the first sale.
It is the only dimension where the date is a transaction date rather than a
communications date, and it is close to unfakeable.

**Cannot measure:** anything about the 228 companies with no Form D. Filing is
required but widely skipped at seed stage, done late, or done under a legal name
that bears no resemblance to the product. Absence of a Form D is not absence of
financing. `amount_sold` is also not a round size, so Y-B gives no usable amount.

**Why Y-B cannot carry the study on its own:** 12 of 240 is a 5% positive rate on
a dimension whose UNKNOWNs are dominated by filing behaviour rather than funding
behaviour. Training or evaluating on it would mostly learn who files with the SEC.

## Recommendation

1. **Define Y as Y-A and name it accurately.** Something like
   *"a funding round publicly disclosed between 2024-04-05 and 2026-04-04"* —
   not "raised in the window". Every table and chart should carry the
   disclosure-date qualifier, and the write-up should state the PR-calendar bias
   in the limitations rather than in a footnote.
2. **Keep Y-B as a separate, reported column, never merged into Y-A.** Its value
   is as a validity check: of the 93 Y-A positives, 11 also have a confirmed
   transaction date, and in none of those 11 does the transaction fall outside the
   window. That is a small but real corroboration of Y-A, and it is worth
   reporting as such.
3. **Leave the 13 window-undetermined companies out of both.** Their date
   precision was never supplied by the source and cannot be recovered by
   re-querying it; a date's shape does not establish its precision, and not
   finding an announcement does not prove the registry date wrong. They stay
   UNKNOWN on both dimensions.
4. **Leave the 6 conflict-held companies out of both.** For CrowdVolt, Greenboard
   and Octolane the amount, investors and company are all certain and the side of
   the cutoff is not, which is exactly what Y needs.
5. **Treat the 5 SPV leads as leads.** An investment vehicle's sale is the fund
   selling LP interests. It corroborates that an allocation was being assembled
   and it answers neither dimension.
6. **Do not admit the 146 companies with neither dimension YES as negatives.**
   For the 117 with no event returned the *reason* is not established — the search
   scope and the documents not obtained are listed in
   `docs/research_log/2026-11-07_y_sec_form_d_recovery.md` §7. An evaluation set
   has to be defined before it can be assumed.
7. **If a positive-and-negative evaluation set is needed**, the honest
   construction is a two-class set built only from companies where *both*
   dimensions were genuinely searchable, with the UNKNOWNs excluded and the
   exclusion rate reported, rather than a 240-row table with 146 implicit zeros.

## What would change these numbers, at no API cost

* A dated first-party or investor announcement, or a Wayback capture of one, for
  any of the 13 undetermined or the 6 conflict-held companies. This is how
  Buster/keystroke was resolved.
* A closing date for Greenboard's or Octolane's round from any source.
* EDGAR full-text results beyond the 100-row cap for the 32 truncated phrases,
  and Form D notices filed before 2024-03 that our fetch filter excluded.

None of these needs the 3 remaining Crunchbase requests, and no Crunchbase
request can supply a precision for `announced_on`, because the field is not
returned with one.
