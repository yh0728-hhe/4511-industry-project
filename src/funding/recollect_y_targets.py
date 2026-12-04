"""Bounded targeted collection, not a negative-label builder. Raw responses stay ignored."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from urllib.parse import urlsplit
import urllib.request
import urllib.error

BASE = "https://api.crunchbase.com/v4/data"
META = "data/metadata/y_recovery_20261107"
RAW = "data/interim/crunchbase/raw_recovery_20261107"
FIELDS = ["identifier", "name", "legal_name", "website_url", "founded_on",
          "location_identifiers", "short_description", "num_funding_rounds"]
ROUND_FIELDS = ["identifier", "announced_on", "investment_type", "money_raised",
                "funded_organization_identifier", "investor_identifiers"]


def host(value):
    if not value:
        return ""
    return (urlsplit(value if "://" in value else "https://" + value).hostname or "").lower().removeprefix("www.").rstrip(".")


class Client:
    def __init__(self, repo, cap=12):
        if not isinstance(cap, int) or not 0 <= cap <= 12:
            raise ValueError("Recovery request cap must be between 0 and 12")
        self.repo, self.cap = Path(repo).resolve(), cap
        (self.repo/META).mkdir(parents=True, exist_ok=True)
        (self.repo/RAW).mkdir(parents=True, exist_ok=True)

    def request(self, path, body=None):
        signature = hashlib.sha256(json.dumps([path, body], sort_keys=True).encode()).hexdigest()
        cache = self.repo/RAW/(signature + ".json")
        if cache.exists():
            return json.loads(cache.read_text(encoding="utf-8"))
        intents = sorted((self.repo/META).glob("call-*.json"))
        if len(intents) >= self.cap:
            raise RuntimeError("REQUEST_BUDGET_EXHAUSTED")
        # A prior reserved/failed identical request is not silently retried.
        if any(json.loads(p.read_text())["signature"] == signature for p in intents):
            raise RuntimeError("REQUEST_ALREADY_ATTEMPTED_OR_FAILED")
        text = (self.repo.parent/"trial-repo/.env").read_text(encoding="utf-8-sig")
        match = re.search(r"(?m)^CRUNCHBASE_API_KEY=(.+)$", text)
        if not match:
            raise RuntimeError("LOCAL_KEY_NOT_CONFIGURED")
        key = match.group(1).strip().strip('"').strip("'")
        target = self.repo/META/("call-%02d.json" % (len(intents)+1))
        audit = dict(signature=signature, path=path, request_body=body,
                     started_utc=datetime.now(timezone.utc).isoformat(), status="RESERVED", cap=self.cap)
        with target.open("x", encoding="utf-8") as f:
            json.dump(audit, f, indent=2)
        request = urllib.request.Request(BASE+path, data=json.dumps(body).encode() if body is not None else None,
            headers={"X-cb-user-key": key, "Accept": "application/json", "Content-Type": "application/json",
                     "User-Agent": "columbia-ieor4511-research"})
        try:
            with urllib.request.urlopen(request, timeout=45) as response:
                raw = response.read()
                audit["http_status"] = response.status
            if key.encode() in raw:
                raise RuntimeError("CREDENTIAL_ECHO_STOP")
            data = json.loads(raw)
            cache.write_bytes(raw)
            audit.update(status="SUCCESS", response_sha256=hashlib.sha256(raw).hexdigest())
            return data
        except urllib.error.HTTPError as error:
            audit.update(status="HTTP_ERROR_STOP", http_status=error.code)
            raise RuntimeError("HTTP_ERROR_%d" % error.code) from None
        except Exception as error:
            audit.update(status="REQUEST_FAILED_STOP", error_type=type(error).__name__)
            raise
        finally:
            target.write_text(json.dumps(audit, indent=2)+"\n", encoding="utf-8")

    def search(self, collection, fields, query):
        """Complete result or explicit error; failed/partial never means no rounds."""
        payload = dict(field_ids=fields, query=query, limit=1000)
        found, cursors, declared = {}, set(), None
        while True:
            data = self.request("/searches/"+collection, payload)
            entities = data.get("entities")
            count = data.get("count")
            if not isinstance(entities, list) or not isinstance(count, int):
                raise RuntimeError("INVALID_SEARCH_RESPONSE_NOT_EMPTY_RESULT")
            declared = count if declared is None else declared
            if count != declared:
                raise RuntimeError("QUERY_CHANGED_DURING_PAGINATION")
            for e in entities:
                uid = e.get("uuid") or (e.get("properties", {}).get("identifier") or {}).get("uuid")
                if not uid:
                    raise RuntimeError("MISSING_ENTITY_UUID")
                if uid in found and found[uid] != e:
                    raise RuntimeError("CONFLICTING_DUPLICATE_UUID")
                found[uid] = e
            if len(found) == declared:
                return list(found.values())
            if len(found) > declared or not entities:
                raise RuntimeError("INCOMPLETE_OR_INCONSISTENT_ENUMERATION")
            cursor = entities[-1].get("uuid") or entities[-1]["properties"]["identifier"]["uuid"]
            if cursor in cursors:
                raise RuntimeError("REPEATED_PAGINATION_CURSOR")
            cursors.add(cursor)
            payload = dict(payload, after_id=cursor)


def run(repo, phase, cap=12, target_set="missing"):
    repo = Path(repo).resolve()
    stem = "" if target_set == "missing" else target_set+"_"
    if target_set == "missing":
        targets = json.loads((repo/META/"targets.json").read_text(encoding="utf-8"))
    elif target_set == "aliases":
        targets = json.loads((repo/META/"aliases_targets.json").read_text(encoding="utf-8"))
    else:
        with (repo/"results/candidates/funding_y_crunchbase_unified/company_labels.csv").open(encoding="utf-8-sig", newline="") as f:
            targets = [dict(company_id=r["company_id"], name=r["name_at_decision"], domains=r["our_domains"].split("|"),
                prior_class=r["y_class"], prior_permalink=r["cb_permalink"]) for r in csv.DictReader(f)
                if r["y_class"] == "RESOLVED_NO_IN_WINDOW_ROUND"]
        (repo/META/"absence_targets.json").write_text(json.dumps(targets, indent=2)+"\n", encoding="utf-8")
    client = Client(repo, cap)
    if phase == "domains":
        domains = sorted({host(d) for t in targets for d in t["domains"] if d})
        entities = client.search("organizations", FIELDS, [dict(type="predicate", field_id="website_url",
                               operator_id="domain_includes", values=domains)])
        proposals = []
        for t in targets:
            allowed = {host(d) for d in t["domains"]}
            hits = [e["properties"] for e in entities if host(e["properties"].get("website_url")) in allowed]
            proposals.append(dict(company_id=t["company_id"], prior_class=t["prior_class"],
                prior_permalink=t["prior_permalink"], candidate_count=len(hits),
                decision="CANDIDATES_REQUIRE_IDENTITY_REVIEW" if hits else "NO_MATCH_IN_THIS_QUERY_NOT_NEGATIVE",
                candidates=hits))
        (repo/META/(stem+"domain_candidates.json")).write_text(json.dumps(proposals, indent=2)+"\n", encoding="utf-8")
        return dict(targets=len(targets), returned_organizations=len(entities),
                    targets_with_candidates=sum(bool(p["candidate_count"]) for p in proposals),
                    ambiguous_targets=sum(p["candidate_count"] > 1 for p in proposals))
    proposals = json.loads((repo/META/(stem+"domain_candidates.json")).read_text(encoding="utf-8"))
    candidates = {p["identifier"]["uuid"]: p for t in proposals for p in t["candidates"]}
    if phase == "rounds":
        query = [dict(type="predicate", field_id="funded_organization_identifier", operator_id="includes", values=sorted(candidates))]
        entities = client.search("funding_rounds", ROUND_FIELDS, query) if candidates else []
        facts = []
        for entity in entities:
            p = entity["properties"]
            facts.append(dict(round_uuid=entity.get("uuid") or p["identifier"]["uuid"], **p))
        (repo/META/(stem+"candidate_rounds.json")).write_text(json.dumps(facts, indent=2)+"\n", encoding="utf-8")
        return dict(candidate_orgs=len(candidates), rounds=len(facts),
                    in_window_rounds=sum("2024-04-04" < str(r.get("announced_on") or "") <= "2026-04-04" for r in facts))
    if phase == "jobs":
        fields = ["identifier", "person_identifier", "organization_identifier", "title", "job_type", "started_on"]
        entities = client.search("jobs", fields, [dict(type="predicate", field_id="organization_identifier",
                                 operator_id="includes", values=sorted(candidates))]) if candidates else []
        facts = [e["properties"] for e in entities]
        (repo/META/(stem+"candidate_identity_jobs.json")).write_text(json.dumps(facts, indent=2)+"\n", encoding="utf-8")
        return dict(candidate_orgs=len(candidates), job_records=len(facts))
    raise ValueError("Unsupported phase")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("phase", choices=["domains", "rounds", "jobs"])
    p.add_argument("--repo", default=".")
    p.add_argument("--cap", type=int, default=12)
    p.add_argument("--target-set", choices=["missing", "absence", "aliases"], default="missing")
    a = p.parse_args()
    print(json.dumps(run(a.repo, a.phase, a.cap, a.target_set)))
