# 2026-07-08-ci4-forms-emails

**English** · [Español](../../../examples/ci4-forms-emails/evaluation.md)

> Evaluation/budget of the CI4 app with 2 forms and 2 email sends.

| | |
|---|---|
| **Fecha** | 2026-07-08 |
| **Estado** | completado |
| **Prioridad global** | Medium |
| **Requester** | daycry |
| **Spec** | [`spec.md`](spec.md) |
| **Plan** | [`improvement-plan.md`](improvement-plan.md) |
| **Características evaluadas** | 2 |

---

## Scorecard

| Metric | Estimated total | Confidence |
|--------|----------------|-----------|
| Esfuerzo humano | **26.4 h** (22 h base +20 %) | High |
| AI time (execution) | **1.8 h** (+ 0.45 h supervision) | Medium |
| Coste | **~1,329 €** | High |
| Tokens IA | **390k** (in 300k / out 90k) | Medium |
| Multiplicador productividad | **×11.7** | — |
| Características | **2** | — |

---

## Executive summary

The spec asks for a CI4 app with two public forms (contact and quote request), each with one email send (notification to the team and confirmation to the user). It is a **small, low-uncertainty** development: everything is solved with what is native to CodeIgniter 4. It is budgeted to decide whether to include it in the sprint.

---

## Requirements received

| ID | Feature | Source requirement (ref.) | Clear? |
|----|---------------|-------------------------|---------|
| C-01 | Contact form + notification email | spec §Flow (Contact) | |
| C-02 | Request form + confirmation email | spec §Flow (Quote request) | |

**Ambiguities / missing information:** none that blocks. Only the **SMTP server** and the final email texts are pending (assumed provisional).

---

## Data needed for a complete evaluation

- [x] Complete, unambiguous requirements
- [x] Bounded scope for each feature (spec §Scope)
- [x] Acceptance / success criteria per feature
- [ ] **SMTP** credentials/server available
- [x] Technical context (CI4, no database in this iteration)
- [x] Hourly rate and cost assumptions confirmed

---

## Economic assumptions (adjustable)

**Cost = (hours × rate) + AI token cost.** Amounts in **EUR**.

| Parameter | Value | Note |
|-----------|-------|------|
| Development rate | 50 €/h | — |
| Assumed AI model | claude-opus-4-8 | Basis of the token forecast |
| Input price | 12 € / 1M tokens | illustrative, check the current rate |
| Output price | 60 € / 1M tokens | illustrative, check the current rate |
| Supervision ratio | ~25 % of AI hours | — |
| Contingency margin | 20 % | On base hours (human and AI) |

---

## Evaluation per feature

### C-01 — Contact form + notification email

- **Source requirement**: spec §Flow (Contact)
- **Description**: public form (name, email, message) that, once validated, sends a notification email to the team mailbox.
- **Complexity**: Low-Medium
- **Effort**: 10 h · confidence High
- **AI forecast**: 140k in / 40k out tok · 4.1 €
- **Cost**: (10 h × 50 €/h) + tokens = **~504 €**
- **Impact / affected areas**: `Controllers/ContactController`, `Views/contact/*`, `Views/emails/contact_notify`, `Config/Routes`, `Config/Email`
- **Dependencies and prerequisites**: CI4 project initialized + SMTP configured
- **Risks**: email delivery (domain SPF/DKIM); can be mitigated with a good SMTP server
- **Unknowns / open questions**: the team's final destination mailbox

### C-02 — Request form + confirmation email

- **Source requirement**: spec §Flow (Quote request)
- **Description**: form (name, email, company, details) that, once validated, sends a confirmation email (acknowledgement) to the user with their request.
- **Complexity**: Medium
- **Effort**: 12 h · confidence Medium
- **AI forecast**: 160k in / 50k out tok · 4.9 €
- **Cost**: (12 h × 50 €/h) + tokens = **~605 €**
- **Impact / affected areas**: `Controllers/QuoteController`, `Views/quote/*`, `Views/emails/quote_confirm`, `Config/Routes`
- **Dependencies and prerequisites**: shares the CI4 + SMTP setup with C-01
- **Risks**: content of the acknowledgement (personal data in the email); keep it to the minimum necessary
- **Unknowns / open questions**: exact fields of the request form

---

## Comparison

| # | Feature | Complexity | Hours | Cost € | Tokens | Priority | Confidence |
|---|---------------|-------------|-------|---------|--------|-----------|-----------|
| C-01 | Contact + notification email | Low-Medium | 10 h | ~504 € | 180k | Medium | High |
| C-02 | Request + confirmation email | Medium | 12 h | ~605 € | 210k | Medium | Medium |
| | **Total** | | **22 h** | **~1,109 €** | **390k** | | |

---

## Total budget

| Item | Calculation | Amount |
|----------|---------|---------|
| Development (human, base) | 22 h × 50 €/h | 1,100 € |
| Contingency margin | +20 % on base development | 220 € |
| AI tokens (input) | 300k × 12 €/1M | 3.6 € |
| AI tokens (output) | 90k × 60 €/1M | 5.4 € |
| **Estimated total (with margin)** | | **~1,329 €** |

---

## AI productivity (human vs. AI)

| KPI | Value |
|-----|-------|
| Estimated human hours | 26.4 h (22 h base +20 %) |
| AI hours (execution) | 1.8 h (1.5 h base +20 %) |
| Human supervision | 0.45 h |
| **Total hours (AI + supervision)** | **2.25 h** |
| Hours saved | 24.15 h |
| **Savings** | **91.5 %** |
| **Productivity multiplier** | **×11.7** |
| FTE equivalents *(optional)* | 0.15 |

> Hours **with the contingency margin (+20 %)** already applied. Base: 22 h human / 1.5 h AI. AI hours are estimated as an assumption (≈ human hours ÷ 15); supervision at 25 % of AI hours.

---

## Recommendation

- **Verdict**: **go**. Low cost, low uncertainty, high value (lead capture).
- **Quick win**: C-01 (contact) — simpler, and it unblocks the contact channel now.
- **Suggested order**: C-01 → C-02 (C-02 reuses the email setup from C-01).
- **Minor blocker to resolve**: have the **SMTP** server available before starting the email sends.

---

## Cross-cutting risks

| Risk | Probability | Impact | Mitigation |
|--------|-------------|---------|------------|
| Emails go to spam (domain reputation) | Medium | Medium | SMTP with SPF/DKIM; sender from the own domain |
| Bot spam in forms | Medium | Low | Honeypot + rate limit (in scope) |

---

## Next step

To **execute** what was approved, the detailed plan is in [`improvement-plan.md`](improvement-plan.md) (generated by `planner`). Features approved for planning: **C-01 and C-02**.

---

## Changelog

- 2026-07-08: Evaluation created from [`spec.md`](spec.md).
- 2026-07-08: Handoff to `planner`; plan linked.
