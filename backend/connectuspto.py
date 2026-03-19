import httpx
import re

USPTO_BASE = "https://developer.uspto.gov/ibd-api/v1"

async def search_uspto(patent_number: str) -> dict | None:
    """Query USPTO Open Data Portal for a patent number."""
    clean = re.sub(r'[^a-zA-Z0-9]', '', patent_number)
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            # Try grants (issued patents)
            resp = await client.get(
                f"{USPTO_BASE}/application/grants",
                params={"patentNumber": clean, "start": 0, "rows": 1}
            )
            if resp.status_code == 200:
                data = resp.json()
                hits = data.get("results", {}).get("hits", {}).get("hits", [])
                if hits:
                    src = hits[0].get("_source", {})
                    return {
                        "source": "uspto",
                        "patent_number": src.get("patentNumber"),
                        "application_number": src.get("applicationNumberText"),
                        "title": src.get("inventionTitle"),
                        "filing_date": src.get("filingDate"),
                        "grant_date": src.get("grantDate"),
                        "inventors": [
                            i.get("inventorNameText", "") 
                            for i in src.get("inventorBag", {}).get("inventor", [])
                        ],
                        "assignee": src.get("assigneeBag", {}).get("assignee", [{}])[0]
                                       .get("assigneeEntityName", "") if src.get("assigneeBag") else "",
                        "status": "Granted",
                        "abstract": src.get("abstractText", "")[:500] if src.get("abstractText") else ""
                    }

            # Try applications (pending patents)
            resp2 = await client.get(
                f"{USPTO_BASE}/application/applications",
                params={"patentApplicationNumber": clean, "start": 0, "rows": 1}
            )
            if resp2.status_code == 200:
                data2 = resp2.json()
                hits2 = data2.get("results", {}).get("hits", {}).get("hits", [])
                if hits2:
                    src = hits2[0].get("_source", {})
                    return {
                        "source": "uspto",
                        "patent_number": src.get("patentNumber", "Pending"),
                        "application_number": src.get("applicationNumberText"),
                        "title": src.get("inventionTitle"),
                        "filing_date": src.get("filingDate"),
                        "grant_date": None,
                        "inventors": [
                            i.get("inventorNameText", "")
                            for i in src.get("inventorBag", {}).get("inventor", [])
                        ],
                        "assignee": src.get("assigneeBag", {}).get("assignee", [{}])[0]
                                       .get("assigneeEntityName", "") if src.get("assigneeBag") else "",
                        "status": src.get("applicationStatusDescriptionText", "Pending"),
                        "abstract": src.get("abstractText", "")[:500] if src.get("abstractText") else ""
                    }
    except httpx.RequestError as e:
        print(f"USPTO API request failed: {e}")
    
    return None