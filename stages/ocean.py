import requests
from config import OCEAN_API_KEY

def get_lookalike_companies(seed_domain, limit=10):
    """Stage 1: Take a seed domain, return list of lookalike company domains"""
    print(f"\n[Stage 1] Finding lookalike companies for: {seed_domain}")

    url = "https://api.ocean.io/v3/search/companies"
    headers = {
        "Content-Type": "application/json",
        "X-Api-Token": OCEAN_API_KEY
    }
    payload = {
        "size": limit,
        "companiesFilters": {
            "lookalikeDomains": [seed_domain]
        }
    }

    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()
        data = response.json()

        companies = data.get("companies", [])
        domains = []

        for c in companies:
            company_data = c.get("company", {})
            # try multiple possible domain fields
            domain = (company_data.get("domain") or
                      company_data.get("website") or
                      company_data.get("primaryDomain") or "")
            name = company_data.get("name", "Unknown")
            if domain:
                domains.append({"domain": domain, "name": name})
                print(f"  [+] {name} -> {domain}")

        print(f"  Found {len(domains)} lookalike companies")
        return domains

    except requests.exceptions.HTTPError as e:
        print(f"  [-] Ocean.io error: {e.response.status_code} - {e.response.text}")
        return []
    except Exception as e:
        print(f"  [-] Ocean.io error: {e}")
        return []