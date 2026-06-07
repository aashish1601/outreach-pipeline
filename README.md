# Automated Cold Outreach Pipeline

A fully automated cold outreach pipeline — one domain in, personalized emails out. Zero human involvement between input and send.

Built as part of the Subspace Software Engineering assignment.

---

## What It Does

You type one company domain. The pipeline does everything else:

1. Finds companies similar to your input using Ocean.io
2. Discovers decision-makers at those companies (C-suite, VPs, Directors)
3. Resolves verified work emails for each contact
4. Sends personalized outreach emails via Brevo

No copy-paste. No manual handoffs. Every stage's output is the next stage's input.

---

## Pipeline Architecture

```
python main.py stripe.com
        │
        ▼
┌─────────────────────┐
│  Stage 1 · Ocean.io │  seed domain → lookalike company domains
└─────────────────────┘
        │
        ▼
┌──────────────────────┐
│  Stage 2 · Hunter.io │  domains → decision makers + verified emails
└──────────────────────┘
        │
        ▼
┌──────────────────────────────┐
│  Safety Checkpoint · (y/n)   │  review contacts before anything sends
└──────────────────────────────┘
        │
        ▼
┌───────────────────┐
│  Stage 3 · Brevo  │  contacts → personalized outreach emails sent
└───────────────────┘
```

---

## Tool Decisions & Why

### Stage 1 — Ocean.io
Used the `/v3/search/companies` endpoint with the `lookalikeDomains` filter. Auth via `X-Api-Token` header (v2 used a different header name which caused a 403 initially — found the correct one in their authentication docs).

Response nests company data under a `company` key inside each result. The API sometimes returns `website` instead of `domain` depending on the record, so both fields are checked.

### Stage 2+3 — Hunter.io (replacing Prospeo + Eazyreach)

**Originally designed to use:**
- Prospeo for contact discovery (Stage 2)
- Eazyreach for email enrichment (Stage 3)

**Why Prospeo was dropped:**

Prospeo's docs show a `company.include` filter that takes a domain object:
```json
{
  "company": {
    "include": [{ "domain": "razorpay.com" }]
  }
}
```

The seniority enum also has specific values — `C-Suite` not `C-Level`, `Vice President` not `VP` — found this by reading their enum documentation after getting `INVALID_FILTERS` errors.

However after implementing and debugging the raw API responses, the free tier silently ignores the domain filter entirely. Every search — regardless of domain input — returned the same 25 people from an unrelated candy company (Perfetti Van Melle). This was confirmed by printing the full response structure and cross-checking across 5 different domain inputs, all returning identical results.

This is not documented anywhere. You only find it by inspecting actual responses.

**Why Eazyreach was dropped:**

Eazyreach has no public API. It is a UI-only tool — no API keys, no endpoints, no developer section anywhere in the settings. Confirmed by checking every settings tab in the dashboard.

**Why Hunter.io:**

Hunter's `/v2/domain-search` endpoint handles both Stage 2 and Stage 3 in a single API call — returns names, titles, and verified emails together. This is cleaner than two separate API calls and more reliable.

Key implementation details from their docs:
- Pagination via `limit` and `offset` params — currently one page of 10 per domain to stay within free tier's 25 daily credits
- Confidence scoring — each email gets a confidence percentage, anything below 50% is dropped
- `type=personal` filter returns work emails only

### Stage 4 — Brevo
Transactional email via `/v3/smtp/email`. Auth via `api-key` header. Email copy is personalized by contact title — CTOs get an engineering-focused opener, CFOs get a revenue-focused opener, VPs and Directors get an industry-specific opener.

---

## Project Structure

```
outreach_pipeline/
├── main.py          # Orchestrator — runs all stages in sequence
├── config.py        # API keys and sender config
├── stages/
│   ├── ocean.py     # Stage 1 — lookalike company discovery
│   ├── hunter.py    # Stage 2+3 — decision maker + email discovery
│   └── brevo.py     # Stage 4 — personalized email sending
└── README.md
```

Each stage is a self-contained module. Swapping any stage — say replacing Hunter with Apollo — requires changing one file and one import in `main.py`.

---

## Setup

### Prerequisites
- Python 3.8+
- API accounts for: Ocean.io, Hunter.io, Brevo

### Install dependencies
```bash
pip install requests
```

### Configure API keys
Edit `config.py`:
```python
OCEAN_API_KEY = "your_ocean_api_key"
HUNTER_API_KEY = "your_hunter_api_key"
BREVO_API_KEY  = "your_brevo_api_key"
SENDER_EMAIL   = "you@yourdomain.com"
SENDER_NAME    = "Your Name"
```

### Run
```bash
python main.py stripe.com
```

---

## How It Runs

```
==================================================
  OUTREACH PIPELINE
  Seed domain: stripe.com
==================================================

[Stage 1] Finding lookalike companies for: stripe.com
  [+] Razorpay -> razorpay.com
  [+] Cashfree Payments -> cashfree.com
  [+] Adyen -> adyen.com
  Found 3 lookalike companies

[Stage 2+3] Finding decision makers and emails...
  [+] Ramkumar Venkatesan - CTO → r.venkatesan@cashfree.com (confidence: 99%)
  [+] Rohit Katyal - VP of Sales → rohit.katyal@cashfree.com (confidence: 98%)
  ...
  Total: 18 decision makers with emails found

==================================================
  READY TO SEND
==================================================
  • Ramkumar Venkatesan (CTO) at Cashfree → r.venkatesan@cashfree.com
  • Rohit Katyal (VP of Sales) at Cashfree → rohit.katyal@cashfree.com
  ...

  Proceed? (y/n): y

[Stage 4] Sending emails...
  [+] Sent to Ramkumar Venkatesan <r.venkatesan@cashfree.com>
  ...
  Sent: 18 | Failed: 0

==================================================
  PIPELINE COMPLETE
==================================================
```

---

## Resilience

- **Rate limits** — 429 responses trigger an automatic backoff and retry
- **Missing data** — contacts with no name or email are skipped, not crashed on
- **Partial failures** — a failed send to one contact doesn't stop the rest
- **Empty stages** — if any stage returns zero results, the pipeline exits cleanly with a clear message
- **Low confidence emails** — anything below 50% confidence from Hunter is dropped automatically

---

## Safety

A confirmation checkpoint runs before Stage 4. The pipeline prints every contact it's about to email — name, title, company, email address — and requires explicit `y` confirmation before anything sends. Typing anything other than `y` aborts cleanly with no emails sent.

---

## API Docs Referenced

- [Ocean.io API — Company Search](https://docs.ocean.io)
- [Hunter.io API — Domain Search](https://hunter.io/api-documentation/v2#domain-search)
- [Hunter.io API — Pagination](https://hunter.io/api-documentation/v2#pagination)
- [Brevo API — Send Transactional Email](https://developers.brevo.com/reference/sendtransacemail)
- [Prospeo API — Filters Documentation](https://prospeo.io/api-docs/filters-documentation)
- [Prospeo API — Seniority Enum](https://prospeo.io/api-docs/enum/seniorities)