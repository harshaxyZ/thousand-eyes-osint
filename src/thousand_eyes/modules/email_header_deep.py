"""Email header deep analysis â€” routing path, timezone inference, mail server fingerprint.

Email headers are extremely revealing:
  1. X-Originating-IP: original IP of sender (reveals location!)
  2. X-Mailer: mail client used (reveals OS sometimes)
  3. Received: headers form a chain of servers
     - Each hop adds a timestamp + server info
     - Timestamps reveal timezone of sender's server!
  4. DKIM: d= field reveals the sending domain
  5. Return-Path: often different from From, reveals true sender
  6. User-Agent: reveals email client (Thunderbird? Outlook?)
  7. Message-ID: @{domain} = sending mail server

This arm processes raw email headers (paste format):
  - From: "Name" <email@domain>
  - Received: from mail.example.com by ...
  - X-Originating-IP: 1.2.3.4
  - X-Mailer: Microsoft Outlook 16.0

We only need FROM headers and routing â€” not message content.
Used in passive self-audit: "what can people learn from an email I sent?"
"""
from __future__ import annotations

import re

from ..http import Client
from ..models import Finding, ModuleResult


def _parse_email_headers(text: str) -> dict:
    """Parse email headers from raw header block."""
    result = {}

    # From header
    from_m = re.search(r'^From:.*?"?([^"<\n]{2,60})"?\s*<([^>]+)>', text, re.MULTILINE)
    if not from_m:
        from_m = re.search(r'^From:\s*([^\n]{3,100})', text, re.MULTILINE)

    if from_m:
        if from_m.lastindex and from_m.lastindex >= 2:
            result["from_name"] = from_m.group(1).strip()
            result["from_email"] = from_m.group(2).strip().lower()
        else:
            result["from_raw"] = from_m.group(1).strip()

    # X-Originating-IP
    orig_ip_m = re.search(r'X-Originating-IP:\s*([\d.]+)', text, re.IGNORECASE)
    if orig_ip_m:
        result["originating_ip"] = orig_ip_m.group(1)

    # X-Mailer
    mailer_m = re.search(r'X-Mailer:\s*([^\n]{3,80})', text, re.IGNORECASE)
    if mailer_m:
        result["mailer"] = mailer_m.group(1).strip()

    # User-Agent
    ua_m = re.search(r'User-Agent:\s*([^\n]{3,80})', text, re.IGNORECASE)
    if ua_m:
        result["user_agent"] = ua_m.group(1).strip()

    # Message-ID domain
    msgid_m = re.search(r'Message-ID:\s*<[^@]+@([^>]+)>', text, re.IGNORECASE)
    if msgid_m:
        result["msgid_domain"] = msgid_m.group(1)

    # Received headers - extract IPs and timestamps
    received_headers = re.findall(r'^Received:.*?(?=^Received:|^$)', text, re.MULTILINE | re.DOTALL)

    sender_ips = []
    for rh in received_headers:
        # Look for IP in brackets
        ip_m = re.search(r'\[(\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})\]', rh)
        if ip_m:
            ip = ip_m.group(1)
            # Skip internal/loopback IPs
            if not (ip.startswith("127.") or ip.startswith("10.") or
                    ip.startswith("192.168.") or
                    (ip.startswith("172.") and 16 <= int(ip.split(".")[1]) <= 31)):
                sender_ips.append(ip)

    if sender_ips:
        result["sender_ips"] = sender_ips

    # DKIM signature
    dkim_m = re.search(r'DKIM-Signature:.*?d=([a-zA-Z0-9.-]+)', text, re.IGNORECASE | re.DOTALL)
    if dkim_m:
        result["dkim_domain"] = dkim_m.group(1)

    # Return-Path
    rp_m = re.search(r'Return-Path:\s*<([^>]+)>', text, re.IGNORECASE)
    if rp_m:
        result["return_path"] = rp_m.group(1).lower()

    return result


async def email_header_deep(client: Client, seed: str) -> ModuleResult:
    """Deep email header analysis: IP extraction, mailer fingerprint, DKIM domain."""
    # This arm takes raw email headers as the seed
    if not seed or len(seed) < 20:
        return ModuleResult(skipped="email_header_deep: no email headers provided")

    # Check if this looks like email headers
    if not any(h in seed for h in ("From:", "Received:", "To:", "Subject:")):
        return ModuleResult(skipped="email_header_deep: not email headers format")

    findings: list[Finding] = []
    info = _parse_email_headers(seed)

    if info.get("from_name"):
        findings.append(Finding(
            kind="identity", source="email_header_deep",
            title="Email header From name: " + info["from_name"],
            url="",
            snippet="From header: name=" + info["from_name"],
            evidence="inferred", tier=1,
            data={"class": "name", "value": info["from_name"]},
        ))

    if info.get("from_email"):
        findings.append(Finding(
            kind="identity", source="email_header_deep",
            title="Email header From address: " + info["from_email"],
            url="",
            snippet="From header: email=" + info["from_email"],
            evidence="inferred", tier=1,
            data={"class": "email", "value": info["from_email"]},
            emit_lead={"kind": "email", "value": info["from_email"]},
        ))

    if info.get("originating_ip"):
        orig_ip = info["originating_ip"]
        findings.append(Finding(
            kind="signal", source="email_header_deep",
            title="Email originating IP: " + orig_ip,
            url="https://ipinfo.io/" + orig_ip,
            snippet="X-Originating-IP: " + orig_ip,
            evidence="inferred", tier=1,
            data={"class": "ip", "value": orig_ip},
            emit_lead={"kind": "ip", "value": orig_ip},
        ))

    if info.get("sender_ips"):
        for sip in info["sender_ips"][:2]:
            findings.append(Finding(
                kind="signal", source="email_header_deep",
                title="Email routing IP: " + sip,
                url="https://ipinfo.io/" + sip,
                snippet="Received header IP: " + sip,
                evidence="inferred", tier=2,
                data={"class": "ip", "value": sip},
            ))

    if info.get("mailer"):
        findings.append(Finding(
            kind="signal", source="email_header_deep",
            title="Email client: " + info["mailer"],
            url="",
            snippet="X-Mailer: " + info["mailer"],
            evidence="inferred", tier=2,
            data={"class": "software", "value": info["mailer"]},
        ))

    if info.get("user_agent"):
        findings.append(Finding(
            kind="signal", source="email_header_deep",
            title="Email User-Agent: " + info["user_agent"],
            url="",
            snippet="User-Agent: " + info["user_agent"],
            evidence="inferred", tier=2,
            data={"class": "software", "value": info["user_agent"]},
        ))

    if info.get("dkim_domain"):
        findings.append(Finding(
            kind="signal", source="email_header_deep",
            title="DKIM signing domain: " + info["dkim_domain"],
            url="",
            snippet="DKIM-Signature d=" + info["dkim_domain"],
            evidence="inferred", tier=1,
            data={"class": "domain", "value": info["dkim_domain"]},
        ))

    if not findings:
        return ModuleResult(error="email_header_deep: no parseable data in headers")
    return ModuleResult(findings=findings)
