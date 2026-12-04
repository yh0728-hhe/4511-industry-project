"""Identity-only roster preparation; record-based exposure, never source selection."""
import csv,hashlib,json,re
from pathlib import Path
from urllib.parse import urlparse

BASE=Path('coordination/quality_20261130')
CONVERSATION_NAMES='Wuri|Thorntale|Preloop|Speck|Selera|CoCrafter|Marr Labs|Andon Labs|Attunement|Adapted|Alai|Breez Labs|MathDash|Consul|Swift|Cora|PurplePill AI|Scout|CPGScout|Decipher AI|Deep24|Amber AI|Draftaid|Dragoneye|Crux|Hatchet|Focal|Junction Bioscience|Lucite|GovernGPT|Firebender|Forge Rewards|Ecliptor|Eris Biotech|Edgetrace|Topo|SynsoryBio|Sonia|Kabilah|Centauri AI|Zep|PromptArmor|Lantern|Veles|Tracecat|Fractal Labs|DaLMatian|Tile|Saga AI|Eggnog|Kater AI|Oma Care|Tuesday Labs|Mango Health|Celest|OpenCall|Miden|Andy AI|BetterBasket|Titan|Leaping|Shepherd|PartnerHQ|DryMerge'.split('|')

def normalized(v):return re.sub('[^a-z0-9]','',v.lower().split('(')[0])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def prepare(root):
 root=Path(root).resolve();prior=json.loads((root/BASE/'fresh_retest_selection_intent_20261202.json').read_text(encoding='utf-8'));identity=root/prior['identity_csv']
 if sha(identity)!=prior['identity_csv_sha256']:raise ValueError('IDENTITY_CHANGED')
 old=set(prior['excluded_refs'])|{'marr-labs','drymerge'};conversation={normalized(n) for n in CONVERSATION_NAMES}
 rows=[];excluded=[]
 with identity.open(encoding='utf-8-sig',newline='') as stream:
  for row in csv.DictReader(stream):
   url=row['YC Link'].strip();ref=urlparse(url).path.rstrip('/').split('/')[-1];name=row['Company Name'].strip()
   if not ref:raise ValueError('MISSING_IDENTITY')
   if ref in old or normalized(name) in conversation or normalized(ref.rstrip('-0123456789')) in conversation:
    excluded.append(dict(company_ref=ref,reason='PRIOR_RECORDED_EXPOSURE' if ref in old else 'PRIOR_USER_CONVERSATION_COMPANY_MENTION'));continue
   rows.append(dict(company_ref=ref,name=name,original_declared_url=row['Company Website'].strip(),yc_url=url,rank_sha256=hashlib.sha256((prior['seed']+'|'+ref).encode()).hexdigest()))
 rows.sort(key=lambda row:row['rank_sha256'])
 # Read only execution protocol/config or retained model-input artifacts, not
 # company pages, labels, reference bodies, report outputs or source success.
 files=[]
 for folder in ['coordination','data/metadata/workflow_20261121','results/scratch/workflow_20261130']:
  for path in (root/folder).rglob('*'):
   if not path.is_file() or path.suffix.lower() not in ('.json','.txt','.md'):continue
   name=path.name.lower()
   if any(s in name for s in ('protocol','config','prompt','model_input','request_payload')):files.append(path)
 scanned=[];omitted=[];candidates=[];exposed=[]
 for row in rows:
  matches=[]
  token=re.compile(r'(?<![a-z0-9])'+re.escape(row['company_ref'])+r'(?![a-z0-9])',re.I)
  for path in sorted(set(files)):
   if path.stat().st_size>1_048_576:omitted.append(str(path.relative_to(root)));continue
   try:raw=path.read_bytes();text=raw.decode('utf-8-sig')
   except (OSError,UnicodeError):omitted.append(str(path.relative_to(root)));continue
   rel=str(path.relative_to(root)).replace('\\','/')
   if not any(s['path']==rel for s in scanned):scanned.append(dict(path=rel,sha256=hashlib.sha256(raw).hexdigest()))
   if token.search(text):matches.append(rel)
  if matches:exposed.append(dict(company_ref=row['company_ref'],matched_records=matches));continue
  candidates.append(row)
  if len(candidates)==2:break
 return dict(status='IDENTITY_ONLY_ROSTER_RECORD_CHECKED_WITH_LIMITATIONS',seed=prior['seed'],identity_csv_sha256=sha(identity),case_count=len(candidates),cases=candidates,excluded=excluded,record_matches_excluded=exposed,records_checked=scanned,omitted=sorted(set(omitted)),historical_cutoff='2024-04-04T23:59:59+00:00',candidate_version_frozen=False,sources_inspected=False,source_success_replacement_allowed=False,independent_truth_established=False,dispatch_authorized=False,new_model_calls=0,new_HTTP=0,quality_gate_passed=False,limitations='Record-based audit only; bounded input-file classification and1MB cutoff. Does not prove absence of unrecorded exposure,alias-only references or pretraining. Do not describe it as universally unseen. No source-success or funding-label selection.')
if __name__=='__main__':
 root=Path(__file__).resolve().parents[1];value=prepare(root);out=root/BASE/'next_retest_record_audit_20261203.json'
 with out.open('x',encoding='utf-8') as stream:json.dump(value,stream,ensure_ascii=False,indent=2);stream.write('\n')
 print(json.dumps({k:value[k] for k in ('cases','record_matches_excluded','omitted')},ensure_ascii=False))
