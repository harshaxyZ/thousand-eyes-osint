"""Political donation and campaign finance intelligence — FEC (Federal Election Commission).

FEC data is fully public and contains very high-signal identity information:
real name, employer, occupation, home city, zip code, and donation amounts.

This module uses the FEC's keyless EFTS and Open FEC API (DEMO_KEY tier) to look up
political contributions tied to an email address.

Sources (all keyless):
  1. FEC EFTS individual search:
     GET https://efts.fec.gov/legal/search/individuals/?q={email}&limit=5
     Returns: document matches for email in legal filings.

  2. FEC Contributions API:
     GET https://api.open.fec.gov/v1/schedules/schedule_a/?contributor_email={email}&api_key=DEMO_KEY&per_page=5
     Returns: donations with contributor name, employer, occupation, city, state, zip,
              recipient committee name, contribution amount, date.
     DEMO_KEY allows ~1000 req/day — no signup required.

NOTE: Results reveal real name + employer + city — very high signal for US-based targets.
"""
from __future__ import annotations

import re
from urllib.parse import quote
from typing import Any

from ..http import Client
from ..models import Finding, ModuleResult

FEC_DEMO_KEY = "DEMO_KEY"


def _email_or_name(seed: str) -> tuple[str, bool]:
    """Return (value, is_email)."""
    s = seed.strip()
    return (s, "@" in s)


async def political_donation_intel(client: Client, seed: str) -> ModuleResult:
    """Political donation intel: FEC contribution records (name + employer + address!)."""
    seed = seed.strip()
    if not seed:
        return ModuleResult(skipped="political_donation_intel: empty seed")

    value, is_email = _email_or_name(seed)
    findings: list[Finding] = []

    # 1. FEC EFTS legal search (email or name as free text)
    try:
        efts_resp = await client.get(
            "https://efts.fec.gov/legal/search/individuals/",
            params={"q": value, "limit": "5"},
            headers={"User-Agent": "Mozilla/5.0"},
        )
        if efts_resp.status_code == 200:
            html = efts_resp.text
            # Look for JSON in response
            if '"total_count"' in html or '"results"' in html:
                count_m = re.search(r'"total_count"\s*:\s*(\d+)', html)
                count = count_m.group(1) if count_m else "0"
                if count and int(count) > 0:
                    findings.append(Finding(
                        kind="signal", source="political_donation_intel",
                        title="FEC legal filings: " + str(count) + " documents mention " + value,
                        url="https://efts.fec.gov/legal/search/individuals/?q=" + quote(value),
                        snippet="FEC EFTS: query=" + value + " total_count=" + count,
                        evidence="api_check", tier=2,
                        data={"class": "signal", "platform": "fec_efts",
                              "value": value, "count": count},
                    ))
    except Exception:
        pass

    # 2. FEC Schedule A contributions (email-keyed, very high signal)
    if is_email:
        try:
            fec_data: Any = await client.get_json(
                "https://api.open.fec.gov/v1/schedules/schedule_a/",
                params={
                    "contributor_email": value,
                    "api_key": FEC_DEMO_KEY,
                    "per_page": "5",
                    "sort": "-contribution_receipt_date",
                },
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(fec_data, dict):
                results = fec_data.get("results") or []
                pagination = fec_data.get("pagination") or {}
                total = pagination.get("count") or len(results)
                for r in results[:5]:
                    donor_name = r.get("contributor_name") or ""
                    employer = r.get("contributor_employer") or ""
                    occupation = r.get("contributor_occupation") or ""
                    city = r.get("contributor_city") or ""
                    state = r.get("contributor_state") or ""
                    zipcode = r.get("contributor_zip") or ""
                    amount = r.get("contribution_receipt_amount") or ""
                    date = r.get("contribution_receipt_date") or ""
                    committee = r.get("committee", {}).get("name") or r.get("committee_name") or ""
                    if donor_name:
                        findings.append(Finding(
                            kind="identity", source="political_donation_intel",
                            title="FEC donation: " + donor_name
                                  + (" @ " + employer if employer else "")
                                  + (" → " + committee[:40] if committee else ""),
                            url="https://www.fec.gov/data/receipts/?contributor_email=" + quote(value),
                            snippet="FEC: name=" + donor_name
                                    + (" employer=" + employer if employer else "")
                                    + (" occupation=" + occupation if occupation else "")
                                    + (" location=" + city + ("," + state if state else "") if city else "")
                                    + (" zip=" + zipcode if zipcode else "")
                                    + (" amount=$" + str(amount) if amount else "")
                                    + (" date=" + str(date) if date else "")
                                    + (" committee=" + committee[:40] if committee else ""),
                            evidence="api_check", tier=1,
                            data={"class": "identity", "platform": "fec",
                                  "value": value,
                                  "real_name": donor_name,
                                  "employer": employer,
                                  "occupation": occupation,
                                  "city": city, "state": state, "zip": zipcode,
                                  "amount": str(amount),
                                  "committee": committee,
                                  "date": str(date)},
                        ))
                if total and int(total) > 0 and not results:
                    findings.append(Finding(
                        kind="signal", source="political_donation_intel",
                        title="FEC: " + str(total) + " donation records found for " + value,
                        url="https://www.fec.gov/data/receipts/?contributor_email=" + quote(value),
                        snippet="FEC contributions: email=" + value + " total=" + str(total),
                        evidence="api_check", tier=2,
                        data={"class": "signal", "platform": "fec",
                              "value": value, "total": str(total)},
                    ))
        except Exception:
            pass

    # 3. FEC contributions by name (for name seeds)
    if not is_email:
        try:
            fec_name_data: Any = await client.get_json(
                "https://api.open.fec.gov/v1/schedules/schedule_a/",
                params={
                    "contributor_name": value,
                    "api_key": FEC_DEMO_KEY,
                    "per_page": "5",
                    "sort": "-contribution_receipt_date",
                },
                headers={"User-Agent": "Mozilla/5.0"},
            )
            if isinstance(fec_name_data, dict):
                results2 = fec_name_data.get("results") or []
                for r in results2[:3]:
                    donor_name = r.get("contributor_name") or ""
                    employer = r.get("contributor_employer") or ""
                    city = r.get("contributor_city") or ""
                    state = r.get("contributor_state") or ""
                    amount = r.get("contribution_receipt_amount") or ""
                    committee = r.get("committee", {}).get("name") or ""
                    if donor_name:
                        findings.append(Finding(
                            kind="signal", source="political_donation_intel",
                            title="FEC name match: " + donor_name
                                  + (" @ " + employer if employer else ""),
                            url="https://www.fec.gov/data/receipts/?contributor_name=" + quote(value),
                            snippet="FEC name: name=" + donor_name
                                    + (" employer=" + employer if employer else "")
                                    + (" location=" + city + ("," + state if state else "") if city else "")
                                    + (" amount=$" + str(amount) if amount else ""),
                            evidence="api_check", tier=2,
                            data={"class": "signal", "platform": "fec",
                                  "value": value, "real_name": donor_name,
                                  "employer": employer, "amount": str(amount),
                                  "committee": committee},
                        ))
        except Exception:
            pass

    if not findings:
        return ModuleResult(error="political_donation_intel: no FEC records found for " + value)
    return ModuleResult(findings=findings)
