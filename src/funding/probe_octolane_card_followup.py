"""Single card-vs-search followup; ignored cache, no credential output."""
from pathlib import Path
import datetime as dt,json,re,urllib.request,urllib.error
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'data/metadata/y_followup_octolane_20261107';OUT.mkdir(parents=True,exist_ok=True)
intent=OUT/'intent.json'
if intent.exists():raise SystemExit('Existing request reservation: no retry')
text=(ROOT.parent/'trial-repo/.env').read_text(encoding='utf-8-sig')
match=re.search(r'(?m)^CRUNCHBASE_API_KEY=(.+)$',text)
if not match:raise SystemExit('LOCAL_KEY_NOT_CONFIGURED')
key=match.group(1).strip().strip('\"').strip("'")
url='https://api.crunchbase.com/v4/data/entities/organizations/octolane-ai?field_ids=identifier,website_url,num_funding_rounds&card_ids=raised_funding_rounds'
audit={'company_id':'octolane-ai','request_cap':1,'request_url_without_key':url,'reserved_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'status':'RESERVED'}
intent.write_text(json.dumps(audit,indent=2)+'\n',encoding='utf-8')
req=urllib.request.Request(url,headers={'X-cb-user-key':key,'Accept':'application/json','User-Agent':'columbia-ieor4511-research'})
try:
 with urllib.request.urlopen(req,timeout=30) as r:raw=r.read();status=r.status
 if key.encode() in raw:raise ValueError('CREDENTIAL_ECHO_STOP')
 data=json.loads(raw);cache=ROOT/'data/interim/crunchbase/raw_followup';cache.mkdir(parents=True,exist_ok=True);(cache/'octolane_entity_20261107.json').write_bytes(raw)
 p=data.get('properties',{});card=data.get('cards',{}).get('raised_funding_rounds',[])
 audit.update(status='HTTP_SUCCESS',http_status=status,company_uuid=(p.get('identifier') or {}).get('uuid'),company_name=(p.get('identifier') or {}).get('value'),website_url=p.get('website_url'),declared_num_funding_rounds=p.get('num_funding_rounds'),card_count=len(card),round_observations=[{'round_uuid':(v.get('identifier') or {}).get('uuid'),'round_permalink':(v.get('identifier') or {}).get('permalink'),'announced_on':v.get('announced_on'),'investment_type':v.get('investment_type'),'money_raised':v.get('money_raised')} for v in card],interpretation='Compare this company card with earlier search results; no label changed.')
except urllib.error.HTTPError as e:audit.update(status='HTTP_ERROR_STOP',http_status=e.code)
except Exception as e:audit.update(status='REQUEST_FAILED_STOP',error_type=type(e).__name__)
safe=json.dumps(audit,indent=2)
if key in safe:raise SystemExit('REDACTION_CHECK_FAILED')
(OUT/'result.json').write_text(safe+'\n',encoding='utf-8');print(safe)
