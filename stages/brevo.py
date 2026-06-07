import requests
from config import BREVO_API_KEY, SENDER_EMAIL, SENDER_NAME

def build_email(contact):
    first_name = contact.get("first_name") or contact.get("full_name", "there").split()[0]
    company = contact.get("company", "your company")
    title = contact.get("title", "")
    domain = contact.get("domain", "")

    subject = f"Quick idea for {company}"

    # Personalize opening line based on title
    if any(t in title.lower() for t in ["cto", "engineering", "technical"]):
        opener = f"I've been following {company}'s engineering work and was impressed by the scale you're operating at."
    elif any(t in title.lower() for t in ["cfo", "finance", "financial"]):
        opener = f"I came across {company}'s recent growth and had an idea that could directly impact your revenue operations."
    elif any(t in title.lower() for t in ["vp", "vice president", "director", "head"]):
        opener = f"I've been researching companies in the payments space and {company} stood out for the right reasons."
    else:
        opener = f"I came across {company} and was impressed by what you're building in the payments space."

    body = f"""Hi {first_name},

{opener}

We help fintech and payments companies reduce churn and grow pipeline without adding headcount — and I think there's a specific angle worth exploring for {company}.

Would you be open to a 15-minute call this week? No deck, no pitch — just a focused conversation to see if there's a fit.

Best,
{SENDER_NAME}
"""
    return subject, body


def send_emails(contacts):
    """Stage 4: Send personalized outreach email to each contact"""
    print(f"\n[Stage 4] Sending emails to {len(contacts)} contacts...")

    url = "https://api.brevo.com/v3/smtp/email"
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "api-key": BREVO_API_KEY
    }

    sent = 0
    failed = 0

    for contact in contacts:
        email = contact.get("email")
        full_name = contact.get("full_name", "")
        subject, body = build_email(contact)

        payload = {
            "sender": {"name": SENDER_NAME, "email": SENDER_EMAIL},
            "to": [{"email": email, "name": full_name}],
            "subject": subject,
            "textContent": body
        }

        try:
            response = requests.post(url, json=payload, headers=headers)
            response.raise_for_status()
            print(f"  [+] Sent to {full_name} <{email}>")
            sent += 1

        except requests.exceptions.HTTPError as e:
            print(f"  [-] Failed to send to {email}: {e.response.status_code} - {e.response.text}")
            failed += 1
        except Exception as e:
            print(f"  [-] Error sending to {email}: {e}")
            failed += 1

    print(f"\n  Sent: {sent} | Failed: {failed}")
    