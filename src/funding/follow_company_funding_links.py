"""Follow up to two same-site financing links per company from a prior page pass.

Candidate text does not assign labels. Requires the private raw HTML directory
created by collect_company_primary_pages.py; saves raw responses outside Git.
"""
from pathlib import Path
import sys,json,re
from concurrent.futures import ThreadPoolExecutor,as_completed
from urllib.parse import urlsplit,urljoin
sys.path.insert(0,str(Path.cwd()))
from src.funding.collect_company_primary_pages import Page,fetch
meta=Path("data/metadata/y_company_pages_20261113")
raw=Path("../runtime-y-primary-pages-20261113/raw_api_cache")
rows=json.loads((meta/"company_page_checks.json").read_text())
queue=[]
for row in rows:
 seen={p.get("final_url",p["requested_url"]).rstrip("/") for p in row["pages"]}; links={}
 for i,receipt in enumerate(row["pages"]):
  path=raw/(row["company_id"]+"_"+str(i)+".html")
  if not path.exists() or not receipt.get("verification","").startswith("BODY_RETRIEVED"):continue
  page=Page();page.feed(path.read_text(encoding="utf-8",errors="replace"));base=receipt.get("final_url",receipt["requested_url"])
  for href,text in page.links:
   url=urljoin(base,href);p=urlsplit(url)
   if p.scheme not in ("http","https") or p.hostname!=urlsplit(base).hostname or p.query or p.fragment or url.rstrip("/") in seen:continue
   if re.search(r"fund|rais|seed|series",p.path+" "+text,re.I):links[url]=text
 for j,url in enumerate(sorted(links,key=lambda u:(len(u),u))[:2]):queue.append((row["company_id"],url,100+j))
print("Concrete funding-link queue:",len(queue),flush=True)
results=[]
with ThreadPoolExecutor(max_workers=6) as pool:
 fs={pool.submit(fetch,url,raw,cid,i):(cid,url) for cid,url,i in queue}
 for future in as_completed(fs):
  cid,url=fs[future];receipt,_=future.result();results.append(dict(company_id=cid,receipt=receipt,review_status="UNADJUDICATED_SOURCE_CANDIDATE",funding_label="UNKNOWN"))
results.sort(key=lambda r:(r["company_id"],r["receipt"]["requested_url"]))
(meta/"funding_link_followup.json").write_text(json.dumps(dict(http_attempts=len(queue),records=results,new_approved_labels=0),indent=2)+"\n",encoding="utf-8")
print(json.dumps(dict(attempts=len(queue),http200=sum(r["receipt"].get("http_status")==200 for r in results),candidate_excerpt_pages=sum(bool(r["receipt"].get("funding_candidate_excerpt")) for r in results))),flush=True)
