#!/usr/bin/env python3
"""L1 check: does every test user get the right company, by both methods?

Reads expected.csv (copy expected.example.csv) and this folder's Terraform
outputs, asks Microsoft Graph through `az rest`, and prints one row per user.
It reads only: users, and their membership of the six lab groups.

Needs: az (signed in to the tenant, with rights to read users and groups),
terraform. Standard library only.

    ./check.py                 # one pass
    ./check.py expected.csv    # another file
"""
import csv
import json
import subprocess
import sys
from urllib.parse import quote

GRAPH = "https://graph.microsoft.com/v1.0"


def run(cmd):
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or "command failed: " + " ".join(cmd))
    return done.stdout


def graph(path):
    return json.loads(run(["az", "rest", "--method", "get", "--url", GRAPH + path]))


def company_from(memberships, groups, method):
    """The companies a user is in by one method. Exactly one is a pass."""
    return sorted(
        key.split("/", 1)[1]
        for key, object_id in groups.items()
        if key.startswith(method + "/") and object_id in memberships
    )


def evaluate(expected, by_dn, by_stamp):
    """Pure function, so it can be tested without a tenant."""
    problems = []
    for method, got in (("by-dn", by_dn), ("by-stamp", by_stamp)):
        if got == [expected]:
            continue
        if not got:
            problems.append(f"{method}: no value")
        elif len(got) > 1:
            problems.append(f"{method}: more than one value {got}")
        else:
            problems.append(f"{method}: got {got[0]}")
    return problems


def main(argv):
    path = argv[1] if len(argv) > 1 else "expected.csv"
    outputs = json.loads(run(["terraform", "output", "-json"]))
    groups = outputs["groups"]["value"]
    attribute = outputs["stamp_attribute"]["value"]

    failed = 0
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))

    print(f"{'user':<40} {'want':<7} {'by-dn':<10} {'by-stamp':<10} {'stamped':<8} result")
    for row in rows:
        upn, expected = row["user_principal_name"].strip(), row["expected"].strip()
        user = graph(
            f"/users/{quote(upn)}?$select=id,onPremisesDistinguishedName,"
            "onPremisesExtensionAttributes,onPremisesSyncEnabled"
        )
        member_of = graph(f"/users/{user['id']}/transitiveMemberOf?$select=id&$top=999")
        memberships = {entry["id"] for entry in member_of.get("value", [])}

        by_dn = company_from(memberships, groups, "by-dn")
        by_stamp = company_from(memberships, groups, "by-stamp")
        stamped = (user.get("onPremisesExtensionAttributes") or {}).get(attribute) or "-"

        problems = evaluate(expected, by_dn, by_stamp)
        if not user.get("onPremisesSyncEnabled"):
            problems.append("not a synchronised account")
        failed += bool(problems)
        print(
            f"{upn:<40} {expected:<7} {','.join(by_dn) or '-':<10} "
            f"{','.join(by_stamp) or '-':<10} {stamped:<8} "
            + ("PASS" if not problems else "FAIL  " + "; ".join(problems))
        )

    print(f"\n{len(rows) - failed} of {len(rows)} users correct by both methods.")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv))
    except (RuntimeError, FileNotFoundError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        sys.exit(2)
