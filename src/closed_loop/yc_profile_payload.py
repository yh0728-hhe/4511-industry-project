"""Explicit captured publisher-data route, NOT rendered prose or human truth.
Only product description and founder name/bio fields are projected. No account,
application, contact, status, funding or outcome values are exported or used.
"""
import json,re
from urllib.parse import urlparse
from .yc_profile_context import _ProfileParser,_text,_walk,_normalize
from .contracts import digest
from .guards import SourceCandidate,VerifiedRecord
from .archived_publisher import ArchivedPublisherVerifier
from .sealed_profile_bundle import _load_profile_bundle

PAYLOAD_TOPIC='ARCHIVED_YC_CAPTURED_COMPANY_PAYLOAD_V1'
COMPONENT='ycdc_new/pages/Companies/ShowPage'

def _pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError('DUPLICATE_PAYLOAD_KEY')
        result[key]=value
    return result

def _string(value,maximum,optional=False):
    if optional and value is None:return ''
    if type(value) is not str or len(value)>maximum or any(ord(c)<32 and c not in '\n\r\t' for c in value):
        raise ValueError('PAYLOAD_TEXT_INVALID')
    return value.strip()

def extract_captured_profile_payload(body,company_name,company_domain,original_url):
    """Context/reason only. Transport and capture provenance are checked outside.
    The original component/path/slug/name/website must all agree independently
    within one bounded captured record; unknown fields never enter the context.
    """
    try:
        if (type(body) is not bytes or len(body)>524288 or type(company_name) is not str
            or not company_name.strip() or type(company_domain) is not str
            or not company_domain or type(original_url) is not str
            or any(c.isspace() or ord(c)<32 for c in original_url)):raise ValueError('INPUT')
        original=urlparse(original_url)
        if original.scheme!='https' or original.netloc!='www.ycombinator.com' or original.query or original.fragment:raise ValueError('URL')
        match=re.fullmatch(r'/companies/([a-z0-9][a-z0-9-]{0,99})',original.path)
        if not match:raise ValueError('PATH')
        parser=_ProfileParser();parser.feed(body.decode('utf-8',errors='strict'));parser.close()
        if len(parser.roots)!=1 or not parser.roots[0].closed:raise ValueError('ROOT')
        root=parser.roots[0]
        if _text(root) or any(node is not root for node in _walk(root)):
            return None,'PROFILE_PAYLOAD_REQUIRES_UNRENDERED_ROOT'
        raw=root.attrs.get('data-page')
        if type(raw) is not str or not raw or len(raw)>262144:raise ValueError('PAYLOAD_BOUND')
        payload=json.loads(raw,object_pairs_hook=_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('NONFINITE')))
        if type(payload) is not dict or payload.get('component')!=COMPONENT or payload.get('url')!=original.path:
            return None,'PROFILE_PAYLOAD_COMPONENT_OR_PATH_MISMATCH'
        props=payload.get('props')
        if type(props) is not dict or type(props.get('company')) is not dict:raise ValueError('COMPANY_SHAPE')
        company=props['company']
        if company.get('slug')!=match[1] or type(company.get('name')) is not str or _normalize(company['name']).casefold()!=_normalize(company_name).casefold():
            return None,'PROFILE_PAYLOAD_IDENTITY_MISMATCH'
        website=_string(company.get('website'),1024)
        if not website or any(c.isspace() for c in website):raise ValueError('WEBSITE')
        parsed=urlparse(website);port=parsed.port
        if (parsed.scheme not in ('http','https') or parsed.hostname!=company_domain.lower()
            or parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment
            or port not in (None,443 if parsed.scheme=='https' else 80)):
            return None,'PROFILE_PAYLOAD_DOMAIN_MISMATCH'
        rows=[];description_characters=0
        for field in ('one_liner','long_description'):
            value=_string(company.get(field),8000,optional=True)
            if value:
                rows.append('[company.'+field+']\n'+value);description_characters+=len(value)
        if description_characters<80:return None,'PROFILE_PAYLOAD_DESCRIPTION_INSUFFICIENT'
        founders=company.get('founders',[])
        if type(founders) is not list or len(founders)>12:raise ValueError('FOUNDERS_BOUND')
        for index,founder in enumerate(founders):
            if type(founder) is not dict:raise ValueError('FOUNDER_SHAPE')
            name=_string(founder.get('full_name'),120);bio=_string(founder.get('founder_bio'),3000,optional=True)
            if not name:raise ValueError('FOUNDER_NAME')
            rows.append('[company.founders/'+str(index)+'.full_name]\n'+name)
            if bio:rows.append('[company.founders/'+str(index)+'.founder_bio]\n'+bio)
        context=('Captured YC profile payload, NOT rendered prose. Exact component/path/slug/name/website association only; '
            'claims and legal ownership are not independently verified.\n[company.name]\n'+company['name']+
            '\n[company.website]\n'+website+'\n\n'+'\n\n'.join(rows))
        if len(context)>12000:return None,'PROFILE_PAYLOAD_TEXT_CAP'
        return context,'PROFILE_CAPTURED_PAYLOAD_SELECTED'
    except (ValueError,TypeError,UnicodeError,RecursionError,OverflowError):
        return None,'PROFILE_PAYLOAD_INVALID'

class _CapturedPayloadVerifier(ArchivedPublisherVerifier):
    """Explicit internal format adapter, never chosen by default acquisition."""
    def __init__(self,*args,original_url,**kwargs):
        self.payload_original_url=original_url;super().__init__(*args,**kwargs)
    def verify_discovered_url(self,task,url):
        if url!=self.payload_original_url:
            self.attempts.append(dict(status='PAYLOAD_ORIGINAL_URL_MISMATCH'));return None
        return super().verify_discovered_url(task,url)
    def _context(self,body,name,domain):
        return extract_captured_profile_payload(body,name,domain,self.payload_original_url)
    def _binding_established(self,response,company_name,company_domain):
        return self._context(response.body,company_name,company_domain)[0] is not None
    def _yc_profile_context(self,body,company_name,company_domain):
        return self._context(body,company_name,company_domain)
    def _archive_text(self,body,subject,original):
        if original!=self.payload_original_url or subject!=self.request.company.company_id:return ''
        return self._context(body,self.request.company.name,self.request.company.domain)[0] or ''
    def _register_yc_profile_context(self,company_id,base_candidate,capture,context):
        when,_ts,_original=capture
        if len(context)>self.max_text_chars:
            self.attempts.append(dict(status='YC_PAYLOAD_CONTEXT_TEXT_CAP'));return None
        source_id=digest(base_candidate.source_id+'|'+PAYLOAD_TOPIC+'|'+digest(context))
        self.gateway.register_verified_record(VerifiedRecord(source_id,base_candidate.url,company_id,PAYLOAD_TOPIC,digest(context),when,'READABLE_ARCHIVE',True,when,when))
        self._links={k:v for k,v in self._links.items() if v.found_in_source_id!=base_candidate.source_id}
        for receipt in self.receipts:
            if receipt['source_id']==base_candidate.source_id:
                receipt.update(context_source_id=source_id,context_topic=PAYLOAD_TOPIC,
                    context_extractor='yc-captured-data-page-projection-v1',context_text_sha256=digest(context),
                    identity_binding='EMBEDDED_COMPONENT_PATH_SLUG_NAME_WEBSITE',
                    source_rendering='CAPTURED_PUBLISHER_FIELDS_NOT_VISIBLE_PROSE',
                    projected_fields=['name','website','one_liner','long_description','founders.full_name','founders.founder_bio'],
                    claim_truth='UNKNOWN',legal_ownership='UNKNOWN',editorial_independence='UNKNOWN')
        return SourceCandidate(source_id,base_candidate.url,company_id,PAYLOAD_TOPIC,context)

def load_sealed_profile_payload(*,request,manifest_path,trusted_manifest_sha256,original_url):
    """Explicit disk-only intake. Default visible-profile API is unchanged."""
    def factory(*args,**kwargs):return _CapturedPayloadVerifier(*args,original_url=original_url,**kwargs)
    return _load_profile_bundle(request=request,manifest_path=manifest_path,
        trusted_manifest_sha256=trusted_manifest_sha256,original_url=original_url,
        verifier_type=factory,expected_topic=PAYLOAD_TOPIC)
