import re

import httpx

from config import USPTO_API_KEY

USPTO_SEARCH_URL = "https://api.uspto.gov/api/v1/patent/applications/search"


async def search_uspto(number: str) -> dict | None:
    clean = re.sub(r"[^a-zA-Z0-9]", "", number).upper()
    if not clean or not USPTO_API_KEY:
        return None

    query = f"applicationMetaData.patentNumber:{clean} OR applicationNumberText:{clean}"
    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.get(
            USPTO_SEARCH_URL,
            params={"q": query, "limit": 1},
            headers={"X-API-KEY": USPTO_API_KEY, "Accept": "application/json"},
        )
        if response.status_code == 404:
            return None
        response.raise_for_status()
        records = response.json().get("patentFileWrapperDataBag") or []
    if not records:
        return None

    record = records[0]
    metadata = record.get("applicationMetaData") or {}
    inventors = metadata.get("inventorBag") or []
    assignees = dict.fromkeys(
        entry["assigneeNameText"]
        for assignment in record.get("assignmentBag") or []
        for entry in assignment.get("assigneeBag") or []
        if entry.get("assigneeNameText")
    )
    return {
        "patent_number": metadata.get("patentNumber"),
        "application_number": record.get("applicationNumberText"),
        "title": metadata.get("inventionTitle"),
        "status": metadata.get("applicationStatusDescriptionText"),
        "filing_date": metadata.get("filingDate"),
        "grant_date": metadata.get("grantDate"),
        "inventors": [item["inventorNameText"] for item in inventors if item.get("inventorNameText")],
        "assignee": ", ".join(assignees) or None,
    }
