import sys
from stages.ocean import get_lookalike_companies
from stages.hunter import get_decision_makers_and_emails
from stages.brevo import send_emails

def main():
    # Get seed domain from command line
    if len(sys.argv) < 2:
        print("Usage: python main.py company.domain")
        print("Example: python main.py stripe.com")
        sys.exit(1)

    seed_domain = sys.argv[1].strip().lower()
    print(f"\n{'='*50}")
    print(f"  OUTREACH PIPELINE")
    print(f"  Seed domain: {seed_domain}")
    print(f"{'='*50}")

    # Stage 1 — Find lookalike companies
    companies = get_lookalike_companies(seed_domain, limit=3)
    if not companies:
        print("\n[-] No lookalike companies found. Exiting.")
        sys.exit(1)

    # Stage 2+3 — Find decision makers + emails via Hunter
    contacts = get_decision_makers_and_emails(companies)
    if not contacts:
        print("\n[-] No contacts with emails found. Exiting.")
        sys.exit(1)

    # Safety checkpoint before sending
    print(f"\n{'='*50}")
    print(f"  READY TO SEND")
    print(f"{'='*50}")
    print(f"  About to send emails to {len(contacts)} contacts:\n")
    for c in contacts:
        print(f"  • {c['full_name']} ({c['title']}) at {c['company']} → {c['email']}")

    print(f"\n  Proceed? (y/n): ", end="")
    confirm = input().strip().lower()

    if confirm != "y":
        print("\n  Aborted. No emails sent.")
        sys.exit(0)

    # Stage 4 — Send emails via Brevo
    send_emails(contacts)

    print(f"\n{'='*50}")
    print(f"  PIPELINE COMPLETE")
    print(f"{'='*50}\n")

if __name__ == "__main__":
    main()