"""Reconcile locally managed keys. Explicit removal avoids accidental deletion."""

import argparse
import json
import os
import re

from gateway import ROOT, STATE, call

POLICY = ROOT / "governance/teams.json"
KEYS = STATE / "keys"


def store(path, value):
    temp = path.with_suffix(".tmp")
    temp.write_text(value)
    temp.replace(path)


def reconcile(policy):
    current = call("/team/list")
    for slug, p in policy.items():
        if not all(
            re.fullmatch("[a-z0-9_]+", s)
            for s in (slug, p["individual"], p["use_case"])
        ):
            raise ValueError("Invalid policy identifier")
        if not p["models"] or "*" in p["models"] or p["budget"] <= 0 or p["rpm"] < 2:
            raise ValueError("Explicit models and positive limits required")
        alias = "reference-" + slug
        matches = [team for team in current if team["team_alias"] == alias]
        team = {
            "team_alias": alias,
            "max_budget": p["budget"],
            "budget_duration": "30d",
            "rpm_limit": p["rpm"],
            "models": p["models"],
            "metadata": {"name": p["name"], "owner": "reference-demo"},
        }
        if matches:
            if (
                len(matches) != 1
                or (matches[0].get("metadata") or {}).get("owner") != "reference-demo"
            ):
                raise ValueError("Ambiguous or unmanaged team")
            team_id = matches[0]["team_id"]
            call("/team/update", dict(team, team_id=team_id))
        else:
            team_id = call("/team/new", team)["team_id"]
        for owner in ("team", p["individual"]):
            label = f"{slug}-{owner}-{p['use_case']}"
            path = KEYS / label
            if path.with_suffix(".revoked").exists():
                continue
            params = {
                "team_id": team_id,
                "key_alias": label,
                "models": p["models"],
                "max_budget": p["budget"] / 2,
                "rpm_limit": p["rpm"] // 2,
                "budget_duration": "30d",
                "metadata": {"owner": owner, "use_case": p["use_case"]},
                "allowed_routes": ["/v1/chat/completions", "/v1/models"],
            }
            if path.exists():
                call("/key/update", dict(params, key=path.read_text()))
            else:
                store(path, call("/key/generate", params)["key"])
            print("Applied", label)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["apply", "rotate", "revoke"])
    parser.add_argument("alias", nargs="?")
    args = parser.parse_args()
    os.umask(0o077)
    KEYS.mkdir(exist_ok=True, mode=0o700)
    if args.action == "apply":
        return reconcile(json.loads(POLICY.read_text()))
    if not re.fullmatch("[a-z0-9_-]+", args.alias or ""):
        parser.error("Pass the exact local key alias")
    path = KEYS / args.alias
    if not path.exists():
        known = ", ".join(sorted(p.name for p in KEYS.iterdir() if not p.suffix))
        parser.error(f"No active local key {args.alias}. Known: {known or 'none'}")
    # OSS rotation is revoke-first. Allow a short outage and preserve team spend.
    call("/key/delete", {"keys": [path.read_text()]})
    if args.action == "revoke":
        path.with_suffix(".revoked").touch()
    path.unlink()
    if args.action == "rotate":
        reconcile(json.loads(POLICY.read_text()))
        if not path.exists():
            raise SystemExit("Key removed from policy. Old key revoked.")
    print(args.action, args.alias)


if __name__ == "__main__":
    main()
