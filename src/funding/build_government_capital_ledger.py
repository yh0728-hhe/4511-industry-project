"""Build a separate government-award ledger; never assigns financing labels.

Notice/award date controls this ledger's window, not the project's start date.
Award amounts describe agency awards/obligations, not bank disbursements.
"""
import argparse
import csv
from datetime import date, datetime
import json
from pathlib import Path

START, END = date(2024, 4, 5), date(2026, 4, 4)


def notice_relation(value):
    if not value:
        return "UNKNOWN"
    day = date.fromisoformat(value)
    return "INSIDE" if START <= day <= END else "OUTSIDE"


def records(nsf, nih):
    rows = []
    seen = set()
    for award in nsf["awards"]:
        if award["id"] != "2404668":
            raise ValueError("Unreviewed NSF identity")
        notice = datetime.strptime(award["date"], "%m/%d/%Y").date().isoformat()
        rows.append(dict(company_id="synsorybio", agency="NSF",
                         award_record_id=award["id"], project_number=award["id"],
                         notice_date=notice,
                         project_start_date=datetime.strptime(award["startDate"], "%m/%d/%Y").date().isoformat(),
                         amount_usd=award["fundsObligatedAmt"],
                         amount_semantics="AGENCY_FUNDS_OBLIGATED_NOT_PROVEN_DISBURSEMENT",
                         source_url=nsf["url"]))
    for award in nih["results"]:
        if award["organization"]["org_name"] != "VELORUM THERAPEUTICS INC.":
            raise ValueError("Unreviewed NIH identity")
        key = ("NIH", award["appl_id"])
        if key in seen:
            raise ValueError("Duplicate award application; do not double count")
        seen.add(key)
        rows.append(dict(company_id="velorum-therapeutics", agency="NIH",
                         award_record_id=str(award["appl_id"]), project_number=award["project_num"],
                         notice_date=(award.get("award_notice_date") or "").split("T")[0],
                         project_start_date=(award.get("project_start_date") or "").split("T")[0],
                         amount_usd=award["award_amount"],
                         amount_semantics="AGENCY_AWARD_AMOUNT_NOT_PROVEN_DISBURSEMENT",
                         source_url="https://reporter.nih.gov/project-details/"+str(award["appl_id"])))
    for row in rows:
        row.update(notice_in_window=notice_relation(row["notice_date"]),
                   capital_type="NON_DILUTIVE_GOVERNMENT_AWARD",
                   main_y_label_changed="NO", financing_negative_assigned="NO")
    return sorted(rows, key=lambda row: (row["company_id"], row["notice_date"], row["award_record_id"]))


def build(repo, output):
    meta = repo/"data/metadata/y_continuous_20261109"
    rows = records(json.loads((meta/"synsory_nsf_selected_fields.json").read_text(encoding="utf-8")),
                   json.loads((meta/"nih_selected_fields.json").read_text(encoding="utf-8")))
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    rows = build(Path(__file__).resolve().parents[2], args.output)
    print(json.dumps(dict(records=len(rows), notices_in_window=sum(r["notice_in_window"] == "INSIDE" for r in rows), main_y_changed=False)))
