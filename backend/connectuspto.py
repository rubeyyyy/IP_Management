import httpx
import re
from config import USPTO_API_KEY


USPTO_BASE = "https://search.patentsview.org/api/v1"
USPTO_HEADERS = {
    "X-Api-Key": USPTO_API_KEY,
    "Accept": "application/json"
}


async def search_uspto(patent_number: str) -> dict | None:
    """
    Query USPTO Open Data Portal patent API.
    Endpoint: https://developer.uspto.gov/ibd-api/v1/patent/application
    Docs: https://developer.uspto.gov/api-catalog/ief-query-api
    """
    clean = re.sub(r'[^a-zA-Z0-9]', '', patent_number).upper()

    # The ODP patent API accepts patentNumber or applicationNumberText
    params = {
        "patentNumber": clean,
        "_pageCount": 1,
        "_pageOffset": 0,
        "f": "json"
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(
                "https://developer.uspto.gov/ibd-api/v1/patent/grant",
                params=params,
                headers={
                    "X-Api-Key": USPTO_API_KEY,
                    "Accept": "application/json"
                }
            )

            if resp.status_code == 503:
                print("USPTO API: 503 Service Temporarily Unavailable (possible migration/maintenance)")
                return None 

            elif resp.status_code == 403:
                print("USPTO API: 403 Key not authorized — check ODP subscription")
                return None
            
            if resp.status_code == 200:
                body = resp.json()
                results = body.get("results", [])
                
                if not results:
                    # Fall back: try searching by application number
                    resp2 = await client.get(
                        "https://developer.uspto.gov/ibd-api/v1/patent/application",
                        params={
                            "applicationNumberText": clean,
                            "_pageCount": 1,
                            "_pageOffset": 0,
                            "f": "json"
                        },
                        headers={
                            "X-Api-Key": USPTO_API_KEY,
                            "Accept": "application/json"
                        }
                    )
                    if resp2.status_code == 200:
                        body = resp2.json()
                        results = body.get("results", [])

                if results:
                    p = results[0]

                    # Inventors: ODP uses inventorNameArrayText (list of strings)
                    inventors = p.get("inventorNameArrayText", [])

                    # Assignee
                    assignees = p.get("assigneeEntityNameText", [])
                    assignee = assignees[0] if assignees else ""

                    return {
                        "source": "uspto",
                        "patent_number": p.get("patentNumber", clean),
                        "application_number": p.get("applicationNumberText", ""),
                        "title": p.get("inventionTitle", ""),
                        "filing_date": p.get("filingDate", ""),
                        "grant_date": p.get("grantDate", ""),
                        "inventors": inventors,
                        "assignee": assignee,
                        "status": "Granted",
                        "abstract": (p.get("abstractText") or "")[:500]
                    }

            elif resp.status_code == 401:
                print("USPTO ODP API: Invalid or missing API key")
            elif resp.status_code == 403:
                print("USPTO ODP API: Key lacks permission — check your ODP subscription tier")
            elif resp.status_code == 429:
                print("USPTO ODP API: Rate limited")
            else:
                print(f"USPTO ODP API error: {resp.status_code} — {resp.text[:200]}")

    except httpx.TimeoutException:
        print("USPTO ODP API: Request timed out")
    except httpx.RequestError as e:
        print(f"USPTO ODP API: Request failed — {e}")

    return None