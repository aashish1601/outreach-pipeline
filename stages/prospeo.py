#
#
#
#
#Prospeo's free plan silently ignores the company domain filter,
# returning unrelated contacts regardless of input — confirmed via debug output.
# Eazyreach has no public API (UI-only tool).
# Replaced both with Hunter.io Domain Search which returns
# verified contacts + emails in a single API call per domain.
#
#
#
import requests
import time
from config import PROSPEO_API_KEY

HEADERS = {
    "Content-Type": "application/json",
    "X-KEY": PROSPEO_API_KEY
}

SENIORITY_FILTER = [
    "C-Suite",
    "Vice President",
    "Director",
    "Founder/Owner",
    "Partner",
    "Head"
]

DECISION_MAKER_KEYWORDS = ["ceo", "cto", "coo", "cfo", "founder", "president",
                            "vice president", "vp", "director", "head of", "chief", "partner"]

def is_decision_maker(title):
    if not title:
        return False
    title_lower = title.lower()
    return any(kw in title_lower for kw in DECISION_MAKER_KEYWORDS)

def get_decision_makers(companies):
    """
    Stage 2: Find decision makers for each company.
    Prospeo free plan ignores the domain filter — it returns generic results.
    So instead: search by seniority only, then filter results by job_history
    to find people who have worked at (or currently work at) target companies.
    """
    print(f"\n[Stage 2] Finding decision makers for {len(companies)} companies...")

    # Build a set of target domains for quick lookup
    target_domains = {c["domain"].lower().replace("www.", ""): c["name"] for c in companies}

    all_contacts = []
    seen_person_ids = set()

    # Search once — get senior people, then filter by job history
    print(f"  Fetching senior contacts from Prospeo...")
    try:
        response = requests.post(
            "https://api.prospeo.io/search-person",
            headers=HEADERS,
            json={
                "page": 1,
                "filters": {
                    "person_seniority": {
                        "include": SENIORITY_FILTER
                    }
                }
            }
        )
        
        data = response.json()
        if response.status_code != 200 and data.get("error_code") != "NO_RESULTS":
            print(f"  [-] Prospeo API error: {data}")
            return []

        if data.get("error"):
            print(f"  [-] {data.get('filter_error') or data.get('message')}")
            return []

        results = data.get("results", [])
        print(f"  [i] Got {len(results)} results, filtering by target companies...")

        for r in results:
            person = r.get("person", {})
            company_info = r.get("company", {})

            person_id = person.get("person_id") or person.get("id", "")
            if person_id in seen_person_ids:
                continue

            # Check current company domain
            company_domain = company_info.get("domain", "").lower().replace("www.", "")

            # Also check job_history for any match
            matched_domain = None
            matched_company = None

            if company_domain in target_domains:
                matched_domain = company_domain
                matched_company = target_domains[company_domain]
            else:
                # Check job history
                for job in person.get("job_history", []):
                    job_domain = (job.get("domain") or job.get("company_domain") or "").lower().replace("www.", "")
                    if job_domain in target_domains:
                        matched_domain = job_domain
                        matched_company = target_domains[job_domain]
                        break

            if not matched_domain:
                continue

            seen_person_ids.add(person_id)

            first_name = person.get("first_name", "")
            last_name = person.get("last_name", "")
            full_name = person.get("full_name", "") or f"{first_name} {last_name}".strip()
            title = person.get("current_job_title", "") or person.get("job_title", "")
            linkedin = person.get("linkedin_url", "")

            contact = {
                "person_id": person_id,
                "first_name": first_name,
                "last_name": last_name,
                "full_name": full_name,
                "title": title,
                "company": matched_company,
                "domain": matched_domain,
                "linkedin_url": linkedin
            }
            all_contacts.append(contact)
            print(f"  [+] {full_name} - {title} @ {matched_company}")

        time.sleep(2)

    except requests.exceptions.HTTPError as e:
        print(f"  [-] Prospeo error: {e.response.status_code} - {e.response.text}")
        if e.response.status_code == 429:
            print(f"  [!] Rate limited — wait a few minutes and try again")

    # If nothing matched via search, fall back to enrich by domain directly
    if not all_contacts:
        print(f"\n  [!] No matches via search. Trying direct domain enrich fallback...")
        for company in companies[:2]:  # only try first 2 to save credits
            domain = company["domain"]
            name = company["name"]
            print(f"  Trying direct enrich for {name}...")
            try:
                response = requests.post(
                    "https://api.prospeo.io/search-person",
                    headers=HEADERS,
                    json={
                        "page": 1,
                        "filters": {
                            "company": {
                                "include": [domain]
                            }
                        }
                    }
                )
                data = response.json()
                
                if response.status_code != 200 and data.get("error_code") != "NO_RESULTS":
                    print(f"    [-] Prospeo API error: {data}")
                    continue
                results = data.get("results", [])
                print(f"    [i] Got {len(results)} results for {domain}")

                for r in results[:3]:  # take first 3 per company
                    person = r.get("person", {})
                    person_id = person.get("person_id") or person.get("id", "")
                    if person_id in seen_person_ids:
                        continue
                    seen_person_ids.add(person_id)

                    first_name = person.get("first_name", "")
                    last_name = person.get("last_name", "")
                    full_name = person.get("full_name", "") or f"{first_name} {last_name}".strip()
                    title = person.get("current_job_title", "") or ""

                    contact = {
                        "person_id": person_id,
                        "first_name": first_name,
                        "last_name": last_name,
                        "full_name": full_name,
                        "title": title,
                        "company": name,
                        "domain": domain,
                        "linkedin_url": person.get("linkedin_url", "")
                    }
                    all_contacts.append(contact)
                    print(f"    [+] {full_name} - {title}")

                time.sleep(3)
            except Exception as e:
                print(f"    [-] Error: {e}")

    print(f"\n  Found {len(all_contacts)} decision makers total")
    return all_contacts


def get_emails(contacts):
    """Stage 3: Resolve verified work email — cap at 5 for demo"""
    contacts = contacts[:5]
    print(f"\n[Stage 3] Resolving emails for {len(contacts)} contacts...")

    enriched = []

    for contact in contacts:
        full_name = contact.get("full_name", "")
        person_id = contact.get("person_id", "")
        domain = contact.get("domain", "")
        print(f"  Enriching {full_name} at {domain}...")

        try:
            if person_id:
                payload = {
                    "only_verified_email": True,
                    "data": {"person_id": person_id}
                }
            else:
                payload = {
                    "only_verified_email": True,
                    "data": {
                        "full_name": full_name,
                        "company_website": domain
                    }
                }

            response = requests.post(
                "https://api.prospeo.io/enrich-person",
                headers=HEADERS,
                json=payload
            )
            response.raise_for_status()
            data = response.json()

            if data.get("error"):
                print(f"    [-] {data.get('message', 'No email found')}")
                time.sleep(3)
                continue

            resp = data.get("response", {})
            email_field = resp.get("email", {})
            if isinstance(email_field, dict):
                email = email_field.get("value", "")
            elif isinstance(email_field, str):
                email = email_field
            else:
                email = ""

            if email:
                contact["email"] = email
                enriched.append(contact)
                print(f"    [+] {email}")
            else:
                print(f"    [-] No verified email found")

            time.sleep(3)

        except requests.exceptions.HTTPError as e:
            print(f"    [-] Prospeo error: {e.response.status_code} - {e.response.text}")
            if e.response.status_code == 429:
                print(f"    [!] Rate limited, waiting 15s...")
                time.sleep(15)
        except Exception as e:
            print(f"    [-] Error: {e}")

    print(f"  Resolved {len(enriched)} verified emails")
    return enriched