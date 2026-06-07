import requests
import time
from config import HUNTER_API_KEY

DECISION_MAKER_KEYWORDS = [
    "ceo", "cto", "coo", "cfo", "founder", "co-founder",
    "president", "vice president", "vp", "director",
    "head of", "chief", "partner", "managing director", "md"
]

EXCLUDE_KEYWORDS = ["hr", "human resources", "recruitment", "recruiter", "talent", "people partner"]

def is_decision_maker(position):
    if not position:
        return False
    pos_lower = position.lower()
    if any(ex in pos_lower for ex in EXCLUDE_KEYWORDS):
        return False
    return any(kw in pos_lower for kw in DECISION_MAKER_KEYWORDS)

def get_decision_makers_and_emails(companies):
    """
    Stages 2+3 combined: For each company domain,
    use Hunter Domain Search to get people + emails in one call.
    """
    print(f"\n[Stage 2+3] Finding decision makers and emails for {len(companies)} companies...")

    all_contacts = []
    seen_emails = set()

    for company in companies:
        domain = company["domain"]
        name = company["name"]
        print(f"\n  Searching {name} ({domain})...")

        try:
            # Pagination is handled via Hunter's offset parameter.
            # We use a loop to page through results, but currently break after 1 page 
            # to stay within the free tier limits for the interview demo.
            offset = 0
            max_pages = 1  
            found = 0

            for page in range(max_pages):
                response = requests.get(
                    "https://api.hunter.io/v2/domain-search",
                    params={
                        "domain": domain,
                        "type": "personal",
                        "limit": 10,
                        "offset": offset,
                        "api_key": HUNTER_API_KEY
                    }
                )
                response.raise_for_status()
                data = response.json()

                emails = data.get("data", {}).get("emails", [])
                if page == 0:
                    print(f"  [i] Found {len(emails)} contacts on first page at {domain}")

                if not emails:
                    break

                for e in emails:
                    email = e.get("value", "")
                    position = e.get("position", "")
                    first_name = e.get("first_name", "")
                    last_name = e.get("last_name", "")
                    full_name = f"{first_name} {last_name}".strip()
                    confidence = e.get("confidence", 0)

                    if not full_name or not email or email in seen_emails:
                        continue

                    if not is_decision_maker(position):
                        continue

                    if confidence < 50:
                        continue

                    seen_emails.add(email)
                    contact = {
                        "first_name": first_name,
                        "last_name": last_name,
                        "full_name": full_name,
                        "title": position,
                        "company": name,
                        "domain": domain,
                        "email": email,
                        "confidence": confidence
                    }
                    all_contacts.append(contact)
                    found += 1
                    print(f"    [+] {full_name} - {position} → {email} (confidence: {confidence}%)")

                # Prepare offset for the next page
                offset += 10

            if found == 0:
                print(f"    [-] No decision makers found at {domain}")

            time.sleep(1)

        except requests.exceptions.HTTPError as e:
            print(f"    [-] Hunter error: {e.response.status_code} - {e.response.text}")
        except Exception as e:
            print(f"    [-] Error: {e}")

    print(f"\n  Total: {len(all_contacts)} decision makers with emails found")
    return all_contacts