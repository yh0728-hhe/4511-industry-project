"""Bounded read-only company-page discovery. Never assigns financing labels.

Current YC identity anchors are leads, not historical entity-chain certification.
Raw HTML stays outside the repository. No login, APIs, retries or form submissions.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import datetime, timezone
import hashlib
from html.parser import HTMLParser
import ipaddress
import json
from pathlib import Path
import re
import socket
import time
from urllib.parse import urljoin, urlsplit, urlunsplit
import urllib.error
import urllib.request

FUNDING = re.compile(r"\b(raised|funding|financing|pre[- ]?seed|seed round|series [a-e]|backed by)\b", re.I)
LINK = re.compile(r"fund|rais|seed|invest|press|news|blog|update|about", re.I)


def safe_public_url(url):
    p = urlsplit(url)
    if p.scheme not in ("http", "https") or not p.hostname or p.username or p.password or p.port not in (None,80,443):
        raise ValueError("Unsupported public URL")
    addresses = {r[4][0] for r in socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))}
    if not addresses or any(not ipaddress.ip_address(a).is_global for a in addresses):
        raise ValueError("Nonpublic destination")
    return urlunsplit((p.scheme,p.netloc,p.path or "/",p.query,""))


class PublicRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        safe_public_url(newurl)
        return super().redirect_request(req,fp,code,msg,headers,newurl)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(); self.hidden=0; self.text=[]; self.links=[]; self.dates=[]; self.current=None
    def handle_starttag(self, tag, attrs):
        a=dict(attrs)
        if tag in ("script","style","noscript"):self.hidden+=1
        if tag=="a" and a.get("href"):self.current=[a["href"],""]
        if tag=="meta" and a.get("property",a.get("name","")) in ("article:published_time","datePublished","date","pubdate"):
            self.dates.append(a.get("content",""))
        if tag=="time" and a.get("datetime"):self.dates.append(a["datetime"])
    def handle_endtag(self, tag):
        if tag in ("script","style","noscript"):self.hidden=max(0,self.hidden-1)
        if tag=="a" and self.current:self.links.append(tuple(self.current));self.current=None
    def handle_data(self, data):
        if not self.hidden:
            self.text.append(data)
            if self.current:self.current[1]+=" "+data


def candidate_links(page, base, limit=3):
    host=urlsplit(base).hostname
    found={}
    for href,text in page.links:
        url=urljoin(base,href); parts=urlsplit(url)
        if parts.scheme not in ("http","https") or parts.hostname!=host or parts.query or parts.fragment or url.rstrip("/")==base.rstrip("/"):
            continue
        if not LINK.search(parts.path+" "+text):continue
        score=0 if re.search(r"fund|rais|seed|financ",parts.path+" "+text,re.I) else (1 if re.search(r"press|news|blog|update",parts.path,re.I) else 2)
        found[url]=min(score,found.get(url,99))
    return sorted(found,key=lambda u:(found[u],len(u),u))[:limit]


def excerpt(text):
    words=text.split()
    for i in range(len(words)):
        if FUNDING.search(" ".join(words[i:i+3])):
            return " ".join(words[max(0,i-5):max(0,i-5)+18])
    return ""


def fetch(url,raw_root,cid,number):
    receipt=dict(requested_url=url,started_utc=datetime.now(timezone.utc).isoformat(),attempts=1)
    try:
        url=safe_public_url(url)
        request=urllib.request.Request(url,headers={"User-Agent":"AcademicFundingResearch/1.0 (read-only; limited pages)"})
        opener=urllib.request.build_opener(PublicRedirect())
        with opener.open(request,timeout=12) as response:
            body=response.read(2_000_001); final_url=response.geturl(); content_type=response.headers.get("Content-Type","")
            receipt.update(http_status=response.status,final_url=final_url,content_type=content_type)
        receipt.update(bytes=len(body),sha256=hashlib.sha256(body).hexdigest(),truncated=len(body)>2_000_000)
        (raw_root/(cid+"_"+str(number)+".html")).write_bytes(body)
        page=Page()
        if not receipt["truncated"] and ("html" in content_type or "text/plain" in content_type):
            page.feed(body.decode("utf-8",errors="replace")); text=" ".join(page.text)
            receipt.update(extracted_words=len(text.split()),funding_candidate_excerpt=excerpt(text),
                page_date_metadata=page.dates[:5],verification="BODY_RETRIEVED_MACHINE_PARSED_NOT_HUMAN_ADJUDICATED")
        else:receipt["verification"]="UNPARSED_OR_TRUNCATED"
        return receipt,page
    except Exception as error:
        receipt.update(http_status=getattr(error,"code",None),error_type=type(error).__name__,verification="FETCH_FAILED_NO_RETRY")
        return receipt,None


def collect_company(row,raw_root,deadline):
    result=dict(row,pages=[],funding_label="UNKNOWN",no_financing_inference_allowed=True)
    url=row.get("website")
    if not url:result["status"]="NO_IDENTITY_ANCHORED_WEBSITE";return result
    if time.time()>=deadline:result["status"]="PENDING_DEADLINE";return result
    receipt,page=fetch(url,raw_root,row["company_id"],0);result["pages"].append(receipt)
    links=candidate_links(page,receipt.get("final_url",url)) if page else []
    for number,link in enumerate(links,1):
        if time.time()>=deadline:break
        r,_=fetch(link,raw_root,row["company_id"],number);result["pages"].append(r)
    result["status"]="BOUNDED_PAGE_PASS_COMPLETE" if page else "HOMEPAGE_UNAVAILABLE"
    result["candidate_pages"]=sum(bool(r.get("funding_candidate_excerpt")) for r in result["pages"])
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-dir",required=True);parser.add_argument("--output-dir",required=True)
    parser.add_argument("--seconds",type=int,default=900);args=parser.parse_args()
    raw=Path(args.raw_dir).resolve();out=Path(args.output_dir);raw.mkdir(parents=True,exist_ok=True);out.mkdir(parents=True,exist_ok=True)
    if raw.is_relative_to(Path.cwd().resolve()):raise SystemExit("Raw HTML must remain outside repository")
    baseline=list(csv.DictReader(Path("results/candidates/funding_y_multisource_v1/company_labels.csv").open(encoding="utf-8-sig")))
    companies={r["company_id"]:r for r in csv.DictReader(Path("data/interim/crunchbase/crunchbase_companies.csv").open(encoding="utf-8-sig"))}
    anchors={r["company_id"]:r for r in json.loads(Path("data/metadata/survival_no_funding_20261107/company_identity_anchors.json").read_text(encoding="utf-8"))}
    queue=[]
    for r in baseline:
        if r["disclosure_in_window"]=="YES":continue
        a=anchors.get(r["company_id"],{});c=companies.get(r["company_id"],{})
        website=a.get("current_website") or c.get("cb_website") or next(iter(c.get("our_domains","").split("|")),"")
        if website and "://" not in website:website="https://"+website
        queue.append(dict(company_id=r["company_id"],name_at_decision=r["name_at_decision"],current_name_lead=a.get("name"),website=website,
            identity_source=a.get("observed_profile_url") or "BASELINE_DOMAIN_ANCHOR",identity_chain_verified=False))
    deadline=time.time()+args.seconds;results=[]
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures=[pool.submit(collect_company,r,raw,deadline) for r in queue]
        for future in as_completed(futures):
            results.append(future.result());results.sort(key=lambda r:r["company_id"])
            (out/"company_page_checks.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
            if len(results)%20==0:print("Completed company page checks:",len(results),flush=True)
    summary=dict(cohort_scope=len(queue),company_rows=len(results),http_attempts=sum(len(r["pages"]) for r in results),
        http_200_pages=sum(p.get("http_status")==200 for r in results for p in r["pages"]),
        companies_with_body=sum(any(p.get("verification","").startswith("BODY_RETRIEVED") for p in r["pages"]) for r in results),
        candidate_pages=sum(r.get("candidate_pages",0) for r in results),new_approved_labels=0,
        scope="Current homepage plus up to3same-host relevant links per baseline nonpositive company; not exhaustive history. Candidate phrases require human/agent review.",
        raw_html_committed=False,api_calls=0,openai_calls=0)
    (out/"manifest.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8");print(json.dumps(summary),flush=True)


if __name__=="__main__":main()
