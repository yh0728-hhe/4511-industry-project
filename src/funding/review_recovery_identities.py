from pathlib import Path
import csv,json,collections,re,unicodedata,urllib.parse,hashlib
root=Path('data/metadata/y_recovery_20261107')
base={r['company_id']:r for r in csv.DictReader(open('results/candidates/funding_y_crunchbase_unified/company_labels.csv',encoding='utf-8'))}
rep={r['company_id']:r for r in csv.DictReader(open('data/interim/identifier_repair/company_identifiers_repaired.csv',encoding='utf-8-sig'))}
sheet={r['Company Name']:r for r in csv.DictReader(open('data/processed/w24_spreadsheet_2024-03-25.csv',encoding='utf-8-sig'))}
proposals=json.loads((root/'domain_candidates.json').read_text())+json.loads((root/'aliases_domain_candidates.json').read_text())
jobs=json.loads((root/'candidate_identity_jobs.json').read_text())+json.loads((root/'aliases_candidate_identity_jobs.json').read_text())
byorg=collections.defaultdict(list)
for j in jobs:byorg[j['organization_identifier']['uuid']].append(j)
def norm(s):return re.sub('[^a-z0-9]','',unicodedata.normalize('NFKD',s or '').encode('ascii','ignore').decode().lower())
manual={'bitesight':{'permalink':'bitesight','source':'https://www.ycombinator.com/companies/bitesight','reason':'Official YC description matches video-first food-delivery business; current bitesight.com and uniqueBiteSightCorporation. Flowcode is originalsource shortlinkprovider, not same business.'},'gloglo':{'permalink':'markprompt','source':'https://www.ycombinator.com/companies/gloglo','reason':'Official YC lists previousMarkprompt launch and foundersMarieSchneegans/MichaelFester matchinghistoricalLinkedIn links. Crunchbase Markprompt lists same founders and MotifLandInc.'},'diana':{'permalink':'dianahr','source':'https://www.getdianahr.com/blog/dianahr-raises-3-7m-seed-round-to-redefine-hr-for-startups-with-ai-agents','reason':'Company-owned datedannouncement and companyYCW24account identifyUpekaBee, HRplatform and newdomaingetdianahr.com; links to oldcohortDianaHR.'},'RM-just-words':{'permalink':'just-words','source':'https://www.getjust.ai/blog/welcoming-jeff-to-the-founding-team','reason':'Company-owned April1,2024page identifiesJustWordsYCW24andNehaMittal/JeffHara; currentsiteJustAIhasseedannouncement and matchesfounders.'}}
merged={}
for t in proposals:
 cid=t['company_id'];entry=merged.setdefault(cid,{'company_id':cid,'accepted_candidates':[],'rejected_or_unresolved':[]})
 src=sheet[rep[cid]['name_at_decision']]
 for p in t['candidates']:
  evidence=[];pl=p['identifier']['permalink'];uid=p['identifier']['uuid'];old=base[cid]
  if p.get('legal_name') and norm(p['legal_name'])==norm(old['cb_legal_name']):evidence.append({'method':'EXACT_EXISTING_LEGAL_NAME','value':p['legal_name']})
  for j in byorg[uid]:
   name=j['person_identifier'].get('value','');title=j.get('title') or '';n=norm(name)
   if re.search(r'\b(investor|board|advis[oe]r)\b',title,re.I):continue
   for k in ('Founder Link 1','Founder Link 2','Founder Link 3'):
    link=src[k];slug=link.split('/in/')[-1]
    if '/in/' in link and len(n)>=6 and n in norm(slug):evidence.append({'method':'HISTORICAL_FOUNDER_LINK_NAME_AND_MATCHED_DOMAIN','person_name':name,'person_uuid':j['person_identifier']['uuid'],'historical_link':link,'limitation':'Name corroborates historical link; not an assertion API supplied LinkedInaccountID.'})
  if cid in manual and pl==manual[cid]['permalink']:evidence.append(dict(method='MANUALLY_REVIEWED_OFFICIAL_SOURCE',**manual[cid]))
  rec={'org_uuid':uid,'permalink':pl,'website_url':p.get('website_url'),'evidence':evidence}
  if evidence:
   if not any(r['org_uuid']==uid for r in entry['accepted_candidates']):entry['accepted_candidates'].append(rec)
  else:
   if not any(r['org_uuid']==uid for r in entry['rejected_or_unresolved']):entry['rejected_or_unresolved'].append(rec)
(root/'identity_reviews.json').write_text(json.dumps(list(merged.values()),indent=2)+'\n',encoding='utf-8')
print('accepted_targets',[(c,len(r['accepted_candidates'])) for c,r in merged.items() if r['accepted_candidates']])
