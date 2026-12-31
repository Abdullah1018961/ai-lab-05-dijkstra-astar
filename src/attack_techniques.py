"""MITRE ATT&CK technique IDs for the attack steps.

The IDs and names were checked on https://attack.mitre.org (Enterprise matrix, pages read
on 1 January 2027). Which ID fits which step is a JUDGEMENT made from the short technique
text only: another analyst could choose a different ID, and MITRE has not reviewed it.
"""

import re

# ID -> name. For a sub-technique (with a dot) this is the name of the sub-technique.
TECHNIQUE_NAMES = {
    "T1003": "OS Credential Dumping",
    "T1005": "Data from Local System",
    "T1021.001": "Remote Desktop Protocol",
    "T1021.002": "SMB/Windows Admin Shares",
    "T1078": "Valid Accounts",
    "T1078.001": "Default Accounts",
    "T1078.002": "Domain Accounts",
    "T1110.004": "Credential Stuffing",
    "T1190": "Exploit Public-Facing Application",
    "T1534": "Internal Spearphishing",
    "T1552.001": "Credentials In Files",
    "T1566": "Phishing",
}

# Technique text printed in the lab notebook -> ID. None = no ID fits well, so none is given.
LAB_TECHNIQUES = {
    "Phishing email": "T1566",
    "Credential stuffing": "T1110.004",
    "RDP with reused password": "T1021.001",
    "Hard-coded credentials in code": "T1552.001",
    "Default database password": "T1078.001",
    "Reused admin password": "T1078",
    "Admin login": "T1078",
    "Admin access": "T1078",
    "Admin access to SIEM": "T1078",
    "Domain admin rights": "T1078.002",
    "Unencrypted database backup": "T1005",
    "Reporting database link": None,
}


def is_attack_id(text: str) -> bool:
    """True for the ATT&CK format: T1566 or T1021.001."""
    return re.fullmatch(r"T\d{4}(\.\d{3})?", text) is not None


def find_attack_id(technique: str) -> str | None:
    """The ID for a technique text from the lab, None if the text is unknown."""
    return LAB_TECHNIQUES.get(technique)


def describe(attack_id: str | None) -> str:
    """ID and name for printing, for example 'T1566 Phishing'."""
    if attack_id is None:
        return "no ATT&CK ID"
    return f"{attack_id} {TECHNIQUE_NAMES.get(attack_id, '(name not in my table)')}"
