# 2026-07-08-ci4-forms-emails

**English** · [Español](../../../examples/ci4-forms-emails/improvement-plan.md)

> CodeIgniter 4 app with 2 forms and 2 email sends — implementation plan.

| | |
|---|---|
| **Fecha** | 2026-07-08 |
| **Estado** | borrador |
| **Type** | New Feature |
| **Priority** | Medium |
| **Requester** | daycry |
| **Owner** | — |
| **Spec** | [`spec.md`](spec.md) |
| **Evaluation** | [`evaluation.md`](evaluation.md) |

---

## Scorecard

| Metric | Estimated | Actual | Confidence |
|--------|---------|------|-----------|
| Human time | **26.4 h** (22 h base +20 %) | 0 h | High |
| AI time (execution) | **1.8 h** (+ 0.45 h supervision) | 0 h | High |
| Total cost | **~1,329 €** | 0 € | High |
| AI tokens | **390k** (in 300k / out 90k) | 0 | Medium |
| Productivity multiplier | **×11.7** | — | — |
| Tasks | **13** | 0 done | — |

---

## Estimate per phase

| Phase | Estimated (h) | Tokens (in / out) | Cost € |
|------|-------------|-------------------|---------|
| F1 — CI4 setup + email config | 3 | 30k / 8k | 150 |
| F2 — Contact form + email | 6 | 80k / 22k | 300 |
| F3 — Request form + email | 7 | 90k / 25k | 350 |
| F4 — Anti-spam + UX (PRG/messages) | 2 | 30k / 10k | 100 |
| F5 — Tests | 3 | 55k / 20k | 150 |
| F6 — Documentation | 1 | 15k / 5k | 50 |
| **Total** | **22 h** | **300k / 90k** | **1,100 €** |

---

## Economic budget

**Cost = (hours × rate) + AI token cost.** Amounts in **EUR**.

### Assumptions (adjustable)

| Parameter | Value | Note |
|-----------|-------|------|
| Development rate | 50 €/h | — |
| Assumed AI model | claude-opus-4-8 | Basis of the token forecast |
| Input price | 12 € / 1M tokens | illustrative, check the current rate |
| Output price | 60 € / 1M tokens | illustrative, check the current rate |
| Supervision ratio | ~25 % of AI hours | — |
| Hours per employee-month (FTE) | 160 h | — |
| Contingency margin | 20 % | On base hours (human and AI) |

### Breakdown

| Item | Calculation | Amount |
|----------|---------|---------|
| Development (human, base) | 22 h × 50 €/h | 1,100 € |
| Contingency margin | +20 % on base development | 220 € |
| AI tokens (input) | 300k × 12 €/1M | 3.6 € |
| AI tokens (output) | 90k × 60 €/1M | 5.4 € |
| **Estimated total (with margin)** | | **~1,329 €** |

> The "Estimate per phase" table is in **base** hours (22 h); the contingency margin (+20 %) is applied to the aggregate → 26.4 h / ~1,329 €.

---

## Token forecast (per phase)

| Phase | Input (tok) | Output (tok) | Total (tok) | Cost € |
|------|------------|-------------|-------------|---------|
| F1 | 30k | 8k | 38k | 0.9 |
| F2 | 80k | 22k | 102k | 2.3 |
| F3 | 90k | 25k | 115k | 2.6 |
| F4 | 30k | 10k | 40k | 1.0 |
| F5 | 55k | 20k | 75k | 1.9 |
| F6 | 15k | 5k | 20k | 0.5 |
| **Total** | **300k** | **90k** | **390k** | **~9 €** |

**Estimation method:** number of files to read/create (controllers, views, config, tests) × average size + generation of code and tests.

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

## Executive summary

Implement two public forms (contact and quote request) in CodeIgniter 4, each with one email send (notification to the team and confirmation to the user), using only native CI4 components (Email/SMTP, Validation, CSRF, Honeypot, Throttler). A small, closed, low-uncertainty development.

### Goals

- Two working forms with server-side validation and anti-spam.
- Two email sends with HTML templates.
- Feature tests that cover the happy path and the validation errors.

---

## Data needed for a complete report

- [x] Functional requirements confirmed (spec approved)
- [x] Closed scope (spec §Scope)
- [x] Success criteria agreed
- [ ] **SMTP** available (host, user, password) for `.env`
- [x] Known constraints (no database, no captcha in this iteration)
- [x] Hourly rate and cost assumptions confirmed

---

## Impact analysis

- **`app/Controllers/`** — new `ContactController` and `QuoteController`.
- **`app/Views/`** — form and email views (`emails/*`).
- **`app/Config/Routes.php`** — `/contacto` and `/solicitud` routes.
- **`app/Config/Email.php`** + **`.env`** — SMTP configuration.
- **`app/Config/Filters.php`** — CSRF + honeypot + throttle on the POST routes.

---

## Architectural changes

- One controller per form; **PRG** pattern (Post/Redirect/Get) after submission.
- Emails through `service('email')` with HTML views as the body.
- Anti-spam with honeypot + throttler (no external dependencies).

---

## Files to create/modify

| File | Action | Purpose |
|---------|--------|-----------|
| `app/Controllers/ContactController.php` | Create | Contact form + notification sending |
| `app/Controllers/QuoteController.php` | Create | Request form + confirmation sending |
| `app/Views/contact/form.php` | Create | Contact form view |
| `app/Views/quote/form.php` | Create | Request form view |
| `app/Views/emails/contact_notify.php` | Create | Notification email template |
| `app/Views/emails/quote_confirm.php` | Create | Confirmation email template |
| `app/Config/Routes.php` | Modify | Routes for both forms |
| `app/Config/Email.php` + `.env` | Modify | SMTP configuration |

---

## Dependencies and prerequisites

- CI4 project initialized (F1 before the rest).
- **SMTP** server with credentials (blocks the F2/F3 sending phases until it is available).

---

## Acceptance criteria (global)

- [ ] `/contacto` and `/solicitud` respond `200` and render their fields.
- [ ] Valid submission → email sent to the correct recipient + success message (PRG).
- [ ] Invalid submission → back with errors and does **not** send an email.
- [ ] Honeypot filled in → discards the submission without revealing that it detected a bot.
- [ ] All feature tests green.

---

## Risks and mitigations

| Risk | Probability | Impact | Mitigation |
|--------|-------------|---------|------------|
| Emails go to spam | Medium | Medium | SMTP with SPF/DKIM; sender from the domain |
| Bots in forms | Medium | Low | Honeypot + rate limit |
| SMTP not available in time | Medium | High | Configure `.env` at the start; mock in tests |

---

## Success metrics

- Working forms with a reasonable validation error rate.
- Emails delivered correctly (checked in a test mailbox).

---

## Time aggregation

- 2026-07-08: Plan created (`Tiempo consumido` (time spent): 0h).

---

## Changelog

- 2026-07-08: Plan created from [`evaluation.md`](evaluation.md) (C-01 and C-02 approved) and [`spec.md`](spec.md).
