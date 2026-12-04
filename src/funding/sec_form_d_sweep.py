"""Harvest SEC Form D notices for the W24 cohort from EDGAR, free and keyless.

Why this source. Regulation D requires an issuer selling unregistered securities
to file a Form D within 15 days of the FIRST SALE. The notice is filed by the
issuer itself, carries the issuer's exact legal name, the names of its executive
officers and directors, the DATE OF FIRST SALE, the total offering amount and
the total amount sold. For a US seed-stage company that is the closest thing to
a primary, dated, first-party record of a financing that exists in public.

What it is not. A Form D is evidence that securities were sold, not that a named
venture round closed, and the amount sold is not a round size. Many issuers
never file, file late, or file one notice covering a rolling offering. So:

  * absence of a Form D is NOT absence of financing -- missing != 0;
  * presence is admitted at SEC_FORM_D_SUPPLEMENTARY tier, never promoted to a
    named VC round;
  * the first-sale date is the dated fact. The filing date is not, and a notice
    signed inside the window may report a first sale before the cutoff, which is
    exactly what disqualified Veles.

Two traps this script is built to avoid.

  1. SPV NOTICES. A fund that raises a vehicle to invest in one startup files its
     own Form D, often naming the startup: "Zaymo Apr 2024 a Series of CoBuild
     Partners I GP LLC". The issuer there is the fund, not the startup, and its
     first-sale date is the vehicle's. These are classified SPV_VEHICLE and held
     separately -- they corroborate that an investment was being assembled, they
     do not establish the company's own sale.
  2. NAMESAKES. "Lumina", "Titan", "Forge" and "Million" are all ordinary English
     words with unrelated issuers. A hit is only accepted when a related person
     named in the notice matches a known founder of the cohort company, or the
     legal name is an exact distinctive match. Everything else is held for review.

Stages. `search` queries EDGAR full-text search, which finds a name anywhere in
the document but is capped at 100 rows per query -- useless on its own for a
cohort containing Titan, Forge, Million, Dawn and Alex, where the real issuer can
sit behind two thousand namesakes. `companies` therefore also runs EDGAR's
company-name search, which is a name-PREFIX lookup over issuer names and is not
truncated the same way, and then lists that issuer's Form D filings directly.
`notices` fetches each candidate notice. All stages cache to a gitignored folder,
so re-runs cost nothing and the classifier can be re-run offline. No API key, no
account, no billing, no credentials.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

FTS = "https://efts.sec.gov/LATEST/search-index?q=%s&forms=D"
UA = "columbia-ieor4511-academic-research"
PAUSE = 0.25


def is_form_d(form: str | None) -> bool:
    """EDGAR's type=D browse can also return DRS/DRSLTR prefix matches."""
    return (form or "").strip().upper() in {"D", "D/A"}


def fetch(url: str, cache: Path) -> tuple[int, str]:
    """Return (status, body), serving from cache when present."""
    if cache.exists():
        payload = json.loads(cache.read_text(encoding="utf-8"))
        return payload["status"], payload["body"]
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "text/html,application/xhtml+xml,application/json,*/*",
        "Accept-Encoding": "identity",
    })
    try:
        with urllib.request.urlopen(req, timeout=90) as resp:
            status, body = resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status, body = exc.code, exc.read().decode("utf-8", "replace")
    except Exception as exc:  # network failure must not look like "no filings"
        status, body = -1, repr(exc)
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps({"url": url, "status": status, "body": body}),
                     encoding="utf-8")
    time.sleep(PAUSE)
    return status, body


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def search(name: str, cache_dir: Path) -> dict:
    """Full-text search EDGAR for Form D notices mentioning this exact phrase."""
    url = FTS % urllib.parse.quote('"%s"' % name)
    status, body = fetch(url, cache_dir / ("fts-%s.json" % slug(name)))
    if status != 200:
        return {"query": name, "status": status, "error": body[:300], "hits": None}
    try:
        data = json.loads(body)
    except ValueError:
        return {"query": name, "status": status, "error": "unparseable", "hits": None}
    hits = []
    for hit in data.get("hits", {}).get("hits", []):
        src = hit.get("_source", {})
        accession = (hit.get("_id") or "").split(":")[0]
        hits.append({
            "accession": accession,
            "ciks": src.get("ciks") or [],
            "display_names": src.get("display_names") or [],
            "file_date": src.get("file_date"),
            "form": src.get("root_form") or src.get("file_type"),
        })
    return {"query": name, "status": status,
            "total": data.get("hits", {}).get("total", {}).get("value"),
            "hits": hits}


BROWSE = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&company=%s"
          "&type=D&dateb=&owner=include&count=100&start=%d")
BY_CIK = ("https://www.sec.gov/cgi-bin/browse-edgar?action=getcompany&CIK=%s"
          "&type=D&dateb=&owner=include&count=100&output=atom")
PAGES = 4  # 400 prefix matches is far past the point of usefulness

ROW = re.compile(
    r'<td[^>]*><a href="[^"]*CIK=(\d{10})[^"]*"[^>]*>[^<]*</a></td>\s*<td[^>]*>(.*?)</td>',
    re.S)


def company_search(name: str, cache_dir: Path) -> dict:
    """EDGAR company-name PREFIX search over Form D filers.

    The atom rendering of a multi-company result is broken upstream -- it emits
    `name="ARRAY(0x...)"` instead of the company name -- so this reads the HTML
    table, which carries CIK and conformed name together, and pages through it.
    """
    out = {"query": name, "status": 200, "companies": [], "truncated": False}
    seen = set()
    for page in range(PAGES):
        url = BROWSE % (urllib.parse.quote(name), page * 100)
        status, body = fetch(url, cache_dir / ("html-%s-%d.json" % (slug(name), page)))
        if status != 200:
            out["status"], out["error"], out["companies"] = status, body[:300], None
            return out
        rows = ROW.findall(body)
        for cik, raw in rows:
            label = re.sub(r"<br\s*/?>.*", "", raw, flags=re.S)
            label = re.sub(r"<[^>]+>", "", label)
            label = label.replace("&amp;", "&").strip()
            if cik not in seen and label:
                seen.add(cik)
                out["companies"].append({"cik": cik, "name": label})
        if len(rows) < 100:
            break
    else:
        out["truncated"] = True
    return out


def filings_for_cik(cik: str, cache_dir: Path) -> dict:
    url = BY_CIK % cik
    status, body = fetch(url, cache_dir / ("cik-%s.xml.json" % cik))
    out = {"cik": cik, "status": status, "name": None, "filings": [],
           "excluded_non_form_d": []}
    if status != 200:
        out["filings"] = None
        out["error"] = body[:300]
        return out
    nm = re.search(r"<conformed-name>(.*?)</conformed-name>", body, re.S)
    out["name"] = nm.group(1).strip() if nm else None
    for block in re.findall(r"<entry>(.*?)</entry>", body, re.S):
        acc = re.search(r"<accession-number>(.*?)</accession-number>", block, re.S)
        dt = re.search(r"<filing-date>(.*?)</filing-date>", block, re.S)
        ft = re.search(r"<filing-type>(.*?)</filing-type>", block, re.S)
        if acc:
            item = {
                "cik": cik, "accession": acc.group(1).strip(),
                "file_date": dt.group(1).strip() if dt else None,
                "form": ft.group(1).strip() if ft else None}
            if is_form_d(item["form"]):
                out["filings"].append(item)
            else:
                out["excluded_non_form_d"].append(item)
    return out


def doc_url(cik: str, accession: str) -> str:
    return "https://www.sec.gov/Archives/edgar/data/%s/%s/primary_doc.xml" % (
        str(int(cik)), accession.replace("-", ""))


def viewer_url(cik: str, accession: str) -> str:
    """The human-readable rendering, used as the citable source_url."""
    return "https://www.sec.gov/Archives/edgar/data/%s/%s/xslFormDX01/primary_doc.xml" % (
        str(int(cik)), accession.replace("-", ""))


def tag(xml: str, name: str) -> str | None:
    m = re.search(r"<%s>(.*?)</%s>" % (name, name), xml, re.S)
    if not m:
        return None
    # Several Form D elements wrap their content in a further <value> element.
    return re.sub(r"<[^>]+>", "", m.group(1)).strip() or None


def parse_notice(xml: str) -> dict:
    """Pull only the fields this study needs. No addresses, no phone numbers."""
    persons = []
    for block in re.findall(r"<relatedPersonInfo>(.*?)</relatedPersonInfo>", xml, re.S):
        first = tag(block, "firstName") or ""
        middle = tag(block, "middleName") or ""
        last = tag(block, "lastName") or ""
        name = " ".join(p for p in (first, middle, last) if p)
        roles = re.findall(r"<relationship>(.*?)</relationship>", block)
        if name:
            persons.append({"name": name, "relationships": roles})
    sale = tag(xml, "dateOfFirstSale")
    yet = tag(xml, "yetToOccur")
    return {
        "issuer_name": tag(xml, "entityName"),
        "previous_names": re.findall(r"<previousName>(.*?)</previousName>", xml),
        "jurisdiction": tag(xml, "jurisdictionOfInc"),
        "year_of_inc": (re.search(r"<yearOfInc>.*?<value>(\d{4})</value>", xml, re.S) or [None, None])[1]
                       if "<yearOfInc>" in xml else None,
        "entity_type": tag(xml, "entityType"),
        "state": tag(xml, "stateOrCountry"),
        "city": tag(xml, "city"),
        "industry": tag(xml, "industryGroupType"),
        "date_of_first_sale": sale,
        "first_sale_yet_to_occur": yet,
        "total_offering_usd": tag(xml, "totalOfferingAmount"),
        "total_sold_usd": tag(xml, "totalAmountSold"),
        "total_remaining_usd": tag(xml, "totalRemaining"),
        "investor_count": tag(xml, "totalNumberAlreadyInvested"),
        "signature_date": tag(xml, "signatureDate"),
        "related_persons": persons,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True, help="gitignored cache directory")
    ap.add_argument("--queries", required=True, help="JSON list of search phrases")
    ap.add_argument("--out", required=True, help="where to write the harvest JSON")
    ap.add_argument("--stage", choices=["search", "companies", "filings", "notices"],
                    required=True)
    ap.add_argument("--notices", help="notices stage: JSON list of {cik, accession}")
    ap.add_argument("--ciks", help="filings stage: JSON list of CIK strings")
    args = ap.parse_args()
    cache = Path(args.cache)
    cache.mkdir(parents=True, exist_ok=True)

    if args.stage == "search":
        phrases = json.loads(Path(args.queries).read_text(encoding="utf-8"))
        results = [search(p, cache) for p in phrases]
        Path(args.out).write_text(json.dumps(results, indent=1, sort_keys=True),
                                  encoding="utf-8")
        bad = [r["query"] for r in results if r["hits"] is None]
        print("searched %d phrases, %d failed" % (len(results), len(bad)))
        if bad:
            print("FAILED (not 'no filings'):", bad[:10])
        return 0

    if args.stage == "companies":
        phrases = json.loads(Path(args.queries).read_text(encoding="utf-8"))
        results = [company_search(p, cache) for p in phrases]
        Path(args.out).write_text(json.dumps(results, indent=1, sort_keys=True),
                                  encoding="utf-8")
        bad = [r["query"] for r in results if r["companies"] is None]
        print("company-searched %d phrases, %d failed, %d name matches" % (
            len(results), len(bad),
            sum(len(r["companies"] or []) for r in results)))
        if bad:
            print("FAILED (not 'no filer'):", bad[:10])
        return 0

    if args.stage == "filings":
        ciks = json.loads(Path(args.ciks).read_text(encoding="utf-8"))
        results = [filings_for_cik(c, cache) for c in ciks]
        Path(args.out).write_text(json.dumps(results, indent=1, sort_keys=True),
                                  encoding="utf-8")
        bad = [r["cik"] for r in results if r["filings"] is None]
        print("listed %d CIKs, %d failed, %d filings" % (
            len(results), len(bad), sum(len(r["filings"] or []) for r in results)))
        return 0

    wanted = json.loads(Path(args.notices).read_text(encoding="utf-8"))
    out = []
    for item in wanted:
        cik, accession = item["cik"], item["accession"]
        status, body = fetch(doc_url(cik, accession),
                             cache / ("doc-%s-%s.json" % (cik, accession)))
        url = doc_url(cik, accession)
        if status == 404:
            # A minority of notices are filed under a name other than
            # primary_doc.xml. Ask the filing index which document is the notice
            # rather than recording a missing file as "no filing".
            istat, ibody = fetch(
                "https://www.sec.gov/Archives/edgar/data/%s/%s/index.json" % (
                    str(int(cik)), accession.replace("-", "")),
                cache / ("idx-%s-%s.json" % (cik, accession)))
            if istat == 200:
                try:
                    names = [i["name"] for i in json.loads(ibody)["directory"]["item"]]
                except (ValueError, KeyError):
                    names = []
                for name in names:
                    if name.lower().endswith(".xml") and "primary" in name.lower():
                        url = "https://www.sec.gov/Archives/edgar/data/%s/%s/%s" % (
                            str(int(cik)), accession.replace("-", ""), name)
                        status, body = fetch(
                            url, cache / ("doc2-%s-%s.json" % (cik, accession)))
                        break
        row = {"cik": cik, "accession": accession, "status": status,
               "document_url": url, "source_url": viewer_url(cik, accession)}
        if status == 200:
            row.update(parse_notice(body))
        else:
            row["error"] = body[:200]
        out.append(row)
    Path(args.out).write_text(json.dumps(out, indent=1, sort_keys=True),
                              encoding="utf-8")
    print("fetched %d notices, %d failed" % (
        len(out), sum(r["status"] != 200 for r in out)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
