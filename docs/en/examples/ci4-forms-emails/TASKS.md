# Task checklist — CI4 app: 2 forms + 2 emails

**English** · [Español](../../../examples/ci4-forms-emails/TASKS.md)

| | |
|---|---|
| **Estado** | borrador |
| **Fecha** | 2026-07-08 |
| **Plan** | [`improvement-plan.md`](improvement-plan.md) |

---

## Resumen de progreso

| Fase | Completadas | Total | Progreso | Horas (real/est) | Tokens (real/est) |
|------|------------|-------|----------|------------------|-------------------|
| F1 — CI4 setup + email | 0 | 2 | 0% | 0 / 3h | 0 / 38k |
| F2 — Contact form | 0 | 3 | 0% | 0 / 6h | 0 / 102k |
| F3 — Request form | 0 | 3 | 0% | 0 / 7h | 0 / 115k |
| F4 — Anti-spam + UX | 0 | 2 | 0% | 0 / 2h | 0 / 40k |
| F5 — Tests | 0 | 2 | 0% | 0 / 3h | 0 / 75k |
| F6 — Documentation | 0 | 1 | 0% | 0 / 1h | 0 / 20k |
| **TOTAL** | **0** | **13** | **0%** | **0 / 22h** | **0 / 390k** |

---

## F1 — CI4 setup + email configuration

**Estado**: borrador · **Estimado**: 3h · **Real**: — · **Coste est.**: 150 € · **Tokens est.**: 38k

### T-01 — Initialize the CI4 project

- **Descripción**: create the CodeIgniter 4 project, base structure and `.env`.
- **Estado**: borrador
- **Tiempo**: est. 1h · real —
- **Previsión IA**: 10k in / 3k out tok · 0.3 €
- **Dependencias**: none
- **Archivos**: `.env`, `app/Config/App.php`

**Criterios de aceptación**
- [ ] The app starts (`php spark serve`) and responds on the home page.

**Subtareas**
- [ ] `composer create-project codeigniter4/appstarter`
- [ ] Configure `baseURL` and the environment in `.env`

### T-02 — Configure the Email service (SMTP)

- **Descripción**: configure `Config/Email` + SMTP credentials in `.env` (`mailType=html`, `protocol=smtp`).
- **Estado**: borrador
- **Tiempo**: est. 2h · real —
- **Previsión IA**: 20k in / 5k out tok · 0.5 €
- **Dependencias**: T-01
- **Archivos**: `app/Config/Email.php`, `.env`

**Criterios de aceptación**
- [ ] A test email is sent correctly over SMTP.

**Subtareas**
- [ ] Fill in the SMTP credentials in `.env`
- [ ] Adjust the default sender and `mailType`

---

## F2 — Contact form + notification email

**Estado**: borrador · **Estimado**: 6h · **Real**: — · **Coste est.**: 300 € · **Tokens est.**: 102k

### T-03 — Contact form view and route

- **Descripción**: `contact/form` view (name, email, message) with CSRF + honeypot, and `GET /contacto` route.
- **Estado**: borrador
- **Tiempo**: est. 2h · real —
- **Previsión IA**: 25k in / 7k out tok · 0.7 €
- **Dependencias**: T-01
- **Archivos**: `app/Views/contact/form.php`, `app/Config/Routes.php`

**Criterios de aceptación**
- [ ] `GET /contacto` responds 200 and shows the fields.

**Subtareas**
- [ ] Lay out the form with a CSRF token
- [ ] Add a hidden honeypot field

### T-04 — Submission controller and validation

- **Descripción**: `ContactController::submit()` with Validation rules and the PRG pattern.
- **Estado**: borrador
- **Tiempo**: est. 2h · real —
- **Previsión IA**: 30k in / 8k out tok · 0.8 €
- **Dependencias**: T-03
- **Archivos**: `app/Controllers/ContactController.php`

**Criterios de aceptación**
- [ ] An invalid submission returns to the form with errors and sends no email.

**Subtareas**
- [ ] Define validation rules
- [ ] Redirect with a flash message (PRG)

### T-05 — Notification email to the team

- **Descripción**: `emails/contact_notify` template and sending to the team mailbox (`CONTACT_TO`).
- **Estado**: borrador
- **Tiempo**: est. 2h · real —
- **Previsión IA**: 25k in / 7k out tok · 0.7 €
- **Dependencias**: T-02, T-04
- **Archivos**: `app/Views/emails/contact_notify.php`

**Criterios de aceptación**
- [ ] Valid submission → email received in the team mailbox.

**Subtareas**
- [ ] HTML email template
- [ ] Sending with `service('email')`

---

## F3 — Request form + confirmation email

**Estado**: borrador · **Estimado**: 7h · **Real**: — · **Coste est.**: 350 € · **Tokens est.**: 115k

### T-06 — Request form view and route

- **Descripción**: `quote/form` view (name, email, company, details) with CSRF + honeypot, `GET /solicitud` route.
- **Estado**: borrador
- **Tiempo**: est. 2h · real —
- **Previsión IA**: 25k in / 7k out tok · 0.7 €
- **Dependencias**: T-01
- **Archivos**: `app/Views/quote/form.php`, `app/Config/Routes.php`

**Criterios de aceptación**
- [ ] `GET /solicitud` responds 200 and shows the fields.

**Subtareas**
- [ ] Lay out the form
- [ ] Add the honeypot

### T-07 — Request controller and validation

- **Descripción**: `QuoteController::submit()` with Validation and PRG.
- **Estado**: borrador
- **Tiempo**: est. 2.5h · real —
- **Previsión IA**: 35k in / 9k out tok · 0.9 €
- **Dependencias**: T-06
- **Archivos**: `app/Controllers/QuoteController.php`

**Criterios de aceptación**
- [ ] An invalid submission returns with errors and sends no email.

**Subtareas**
- [ ] Validation rules
- [ ] Redirect with a flash message

### T-08 — Confirmation email to the user

- **Descripción**: `emails/quote_confirm` template (acknowledgement with the data) and sending to the user's email.
- **Estado**: borrador
- **Tiempo**: est. 2.5h · real —
- **Previsión IA**: 30k in / 9k out tok · 0.9 €
- **Dependencias**: T-02, T-07
- **Archivos**: `app/Views/emails/quote_confirm.php`

**Criterios de aceptación**
- [ ] Valid submission → the user receives the acknowledgement with their request.

**Subtareas**
- [ ] HTML acknowledgement template
- [ ] Sending with `service('email')`

---

## F4 — Anti-spam + UX

**Estado**: borrador · **Estimado**: 2h · **Real**: — · **Coste est.**: 100 € · **Tokens est.**: 40k

### T-09 — CSRF + honeypot on the POST routes

- **Descripción**: enable CSRF and the honeypot filter on `/contacto` and `/solicitud`.
- **Estado**: borrador
- **Tiempo**: est. 1h · real —
- **Previsión IA**: 15k in / 5k out tok · 0.5 €
- **Dependencias**: T-04, T-07
- **Archivos**: `app/Config/Filters.php`, `app/Config/Honeypot.php`

**Criterios de aceptación**
- [ ] Honeypot filled in → submission discarded without revealing that it detected a bot.

**Subtareas**
- [ ] Enable CSRF
- [ ] Register the honeypot filter

### T-10 — Rate limit and UX messages

- **Descripción**: per-IP throttler on the POST routes + success/error flash messages.
- **Estado**: borrador
- **Tiempo**: est. 1h · real —
- **Previsión IA**: 15k in / 5k out tok · 0.5 €
- **Dependencias**: T-09
- **Archivos**: `app/Controllers/*`, views

**Criterios de aceptación**
- [ ] Exceeding the submission limit → temporary block with a message.

**Subtareas**
- [ ] Apply `throttler`
- [ ] Messages in Spanish

---

## F5 — Tests

**Estado**: borrador · **Estimado**: 3h · **Real**: — · **Coste est.**: 150 € · **Tokens est.**: 75k

### T-11 — Feature tests for the contact form

- **Descripción**: GET/POST tests (valid and invalid) with email in mock mode.
- **Estado**: borrador
- **Tiempo**: est. 1.5h · real —
- **Previsión IA**: 28k in / 10k out tok · 0.9 €
- **Dependencias**: T-05
- **Archivos**: `tests/Feature/ContactTest.php`

**Criterios de aceptación**
- [ ] Valid POST → success redirect and email sent (mock).
- [ ] Invalid POST → no email, with errors.

**Subtareas**
- [ ] Configure the email mock
- [ ] Valid/invalid/honeypot cases

### T-12 — Feature tests for the request form

- **Descripción**: equivalent tests for `/solicitud`.
- **Estado**: borrador
- **Tiempo**: est. 1.5h · real —
- **Previsión IA**: 27k in / 10k out tok · 0.9 €
- **Dependencias**: T-08
- **Archivos**: `tests/Feature/QuoteTest.php`

**Criterios de aceptación**
- [ ] Valid POST → acknowledgement sent (mock) to the user.

**Subtareas**
- [ ] Valid/invalid/honeypot cases

---

## F6 — Documentation

**Estado**: borrador · **Estimado**: 1h · **Real**: — · **Coste est.**: 50 € · **Tokens est.**: 20k

### T-13 — Usage and configuration README

- **Descripción**: document the routes, the SMTP `.env` variables and how to test.
- **Estado**: borrador
- **Tiempo**: est. 1h · real —
- **Previsión IA**: 15k in / 5k out tok · 0.5 €
- **Dependencias**: T-10
- **Archivos**: `README.md`

**Criterios de aceptación**
- [ ] A new dev configures SMTP and tests both forms by following the README.

**Subtareas**
- [ ] Document `.env` and the routes
- [ ] Test steps

---

## Implementation notes

_To be completed during execution. Record decisions, deviations from the estimate and lessons learned._
