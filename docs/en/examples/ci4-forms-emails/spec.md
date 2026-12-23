---
spec: ci4-forms-emails
descripcion: CodeIgniter 4 app with 2 public forms (contact and quote request) that send an email on submission (notification to the team and confirmation to the user).
estado: aprobada
creado: 2026-07-08
actualizado: 2026-07-08
evaluacion: ./evaluation.md
plan: ./improvement-plan.md
---

# CodeIgniter 4 app — 2 forms with email sending

**English** · [Español](../../../examples/ci4-forms-emails/spec.md)

> **Evaluation:** [`evaluation.md`](evaluation.md)
> **Implementation plan:** [`improvement-plan.md`](improvement-plan.md)

## Context and goal

A corporate website in **CodeIgniter 4** that needs to capture contacts and requests. **Two public forms** are requested, and each submission triggers **one email**:

1. **Contact form** → on submission, **notifies the team** by email.
2. **Quote request form** → on submission, sends a **confirmation email (acknowledgement)** to the user with the data received.

Goal: capture the data reliably (validation + anti-spam) and communicate by email, reusing what is **native** to CI4 (no extra dependencies).

## Design decisions

| Decision | Choice | Reason |
|---|---|---|
| Framework | **CodeIgniter 4** (current 4.x branch) | Project requirement. |
| Email sending | **Native CI4 Email service** over SMTP | Covers the case without third-party libraries; credentials stay out of the repo. |
| Validation | **CI4 Validation** (server-side rules) + active **CSRF** | Security and clean data without reinventing anything. |
| Anti-spam | **Honeypot** + **rate limit** (Throttler) | Stops bots without friction; an external captcha is out of this iteration. |
| Email templates | Dedicated **HTML views** rendered with `view()` | Maintainable, formatted emails. |
| Configuration | **SMTP in `.env`** | Do not version credentials. |
| Structure | **Controllers + views per form**, explicit routes | Simple and clear for 2 forms. |

## Configuration (keys)

| Parameter | Where | Value |
|---|---|---|
| SMTP credentials | `.env` (`email.SMTPHost/SMTPUser/SMTPPass/SMTPPort`) | from the provider |
| `mailType` | `Config/Email` | `html` |
| Protocol | `Config/Email` | `smtp` |
| CSRF | `Config/Security` / filters | enabled |
| Honeypot | `Config/Honeypot` + filter | enabled |
| Contact recipient | `.env` (`CONTACT_TO`) | team mailbox |

## Architecture and components

- **`ContactController`** — `index()` (GET, shows the form) and `submit()` (POST, validates and sends the notification to the team).
- **`QuoteController`** — `index()` (GET) and `submit()` (POST, validates and sends the confirmation to the user).
- **Views** — `contact/form`, `quote/form`, `emails/contact_notify`, `emails/quote_confirm`.
- **Routes** — `GET/POST /contacto`, `GET/POST /solicitud`.
- Native **Email service** (`service('email')`), rules in **Validation**, **CSRF** + **Honeypot** + **Throttler** protection.

## Flow (per form)

**Contact** (`/contacto`):
1. `GET` shows the form (name, email, message) with a CSRF token and a hidden honeypot field.
2. `POST` validates (CSRF, rules, honeypot). If it fails → back to the form with errors.
3. If OK → sends the **notification email to the team** (`CONTACT_TO`) with the data → success message / redirect (PRG pattern).

**Quote request** (`/solicitud`):
1. `GET` shows the form (name, email, company, details).
2. `POST` validates in the same way as contact.
3. If OK → sends the **confirmation email to the user** (acknowledgement with their request) → success message / redirect.

## Scope

- **In (this iteration):**
  - CI4 project with email configuration (SMTP in `.env`).
  - 2 forms with server-side validation, CSRF and honeypot.
  - 2 email sends with HTML templates (notification and confirmation).
  - Success/error messages in Spanish and PRG pattern (redirect after POST).
  - Basic rate limit on submissions per IP.
  - Feature tests for both forms (incl. email mock).
- **Out (next specs):**
  - External captcha (reCAPTCHA/hCaptcha).
  - Database persistence of submissions / admin panel.
  - Email queue / asynchronous sending.
  - Attachments and final marketing email templates.

## Error handling

| Case | Behavior |
|---|---|
| Failed validation | Back to the form with errors and the data filled in; messages in Spanish. |
| Honeypot filled in (bot) | The submission is discarded silently (neutral success response). |
| SMTP failure | It is logged; the user sees a "could not send, try again later" message. |
| Too many submissions (rate limit) | Temporarily blocked with a message; prevents abuse. |

## Tests

Feature tests (CI4 `FeatureTestTrait`), email in mock mode:
- Each form responds `200` to `GET` and renders its fields.
- Valid `POST` → success `redirect` and **email sent** (mock) to the correct recipient.
- Invalid `POST` → back with errors, **without** sending an email.
- Honeypot filled in → sends no email and does not reveal that it detected a bot.

## References

- CodeIgniter 4 — *Email*, *Validation*, *CSRF/Security*, *Honeypot*, *Throttler* (official documentation for the version used).

## Confirmed decisions (user review · 2026-07-08)

1. **Native CI4 SMTP only**, without third-party email libraries. **Confirmed.**
2. **Anti-spam** = honeypot + rate limit; external captcha **deferred**. **Confirmed.**
3. No database persistence in this iteration (email only). **Confirmed.**

## Assumptions

- (a) An SMTP server is available, with credentials for `.env`.
- (b) Submissions are not stored in a database (to be decided in a future spec).
- (c) Email texts and templates are provisional (final content is handled separately).
