"""Operator-sealed, read-only WARC bundle import; no network or ledger writes.

Trusted SHA256 values must come from an independently reviewed acquisition.
This loader rechecks consistency, identity and historical policy; it cannot
independently authenticate saved HTTP metadata or certify business claims.
"""
import hashlib
import json
from pathlib import Path
import re
from datetime import datetime

from .archive_transport import HTTPResponse
from .commoncrawl_index import parse_commoncrawl_index
from .commoncrawl_record import verify_commoncrawl_record
from .contracts import CompanySeed, RunRequest

FILES={'manifest.json':65536,'selected_index.jsonl':65536,'record.gz':262144}
MANIFEST_KEYS={'company','as_of','collection','original_url','capture_timestamp',
    'response_status','response_url','response_headers','acquisition_note'}
ERROR='INVALID_SEALED_WARC_BUNDLE'


def _pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError(ERROR)
        result[key]=value
    return result


def _reject(_):raise ValueError(ERROR)


def _json(raw):
    return json.loads(raw.decode('utf-8'),object_pairs_hook=_pairs,
        parse_constant=_reject,parse_float=_reject)



def validate_sealed_warc_config(value):
    """Pure validation and copy; no filesystem, auth, model or HTTP access."""
    if value is None:return None
    if type(value) is not dict or set(value)!={'bundle_dir','trusted_sha256'}:raise ValueError(ERROR)
    folder=value['bundle_dir'];hashes=value['trusted_sha256']
    if type(folder) is not str or not folder.strip() or len(folder)>4096 or chr(0) in folder:raise ValueError(ERROR)
    if (type(hashes) is not dict or set(hashes)!=set(FILES) or
            any(type(v) is not str or re.fullmatch('[a-f0-9]{64}',v) is None for v in hashes.values())):
        raise ValueError(ERROR)
    return dict(bundle_dir=folder,trusted_sha256=dict(hashes))


def load_sealed_warc_bundle(bundle_dir,*,request,trusted_sha256):
    """Return candidate/record/receipt, never an admitted fact or model input.

    Fixed basenames only. Each bounded raw file is read once, hashed before
    parsing, and verified from those same bytes. No implicit fallback or retry.
    """
    try:
        if not isinstance(request,RunRequest):raise ValueError(ERROR)
        if (type(trusted_sha256) is not dict or set(trusted_sha256)!=set(FILES) or
                any(type(value) is not str or re.fullmatch('[a-f0-9]{64}',value) is None
                    for value in trusted_sha256.values())):raise ValueError(ERROR)
        folder=Path(bundle_dir)
        if folder.is_symlink() or not folder.is_dir():raise ValueError(ERROR)
        root=folder.resolve(strict=True);raws={};hashes={}
        for name,limit in FILES.items():
            path=root/name
            if path.is_symlink() or not path.is_file() or path.resolve().parent!=root:
                raise ValueError(ERROR)
            with path.open('rb') as stream:raw=stream.read(limit+1)
            if len(raw)>limit:raise ValueError(ERROR)
            value=hashlib.sha256(raw).hexdigest()
            if value!=trusted_sha256[name]:raise ValueError(ERROR)
            raws[name]=raw;hashes[name]=value
        manifest=_json(raws['manifest.json'])
        if type(manifest) is not dict or set(manifest)!=MANIFEST_KEYS:raise ValueError(ERROR)
        if CompanySeed.from_dict(manifest['company'])!=request.company:raise ValueError(ERROR)
        if type(manifest['as_of']) is not str:raise ValueError(ERROR)
        cutoff=datetime.fromisoformat(manifest['as_of'].replace('Z','+00:00'))
        if cutoff.tzinfo is None or cutoff.utcoffset() is None or cutoff!=request.as_of:
            raise ValueError(ERROR)
        note=manifest['acquisition_note']
        if type(note) is not str or not 1<=len(note.strip())<=2000:raise ValueError(ERROR)
        stamp=manifest['capture_timestamp']
        if type(stamp) is not str or re.fullmatch('[0-9]{14}',stamp) is None:raise ValueError(ERROR)
        headers=manifest['response_headers']
        if (type(manifest['response_status']) is not int or
                type(manifest['response_url']) is not str or type(headers) is not dict or len(headers)>100 or
                any(type(k) is not str or type(v) is not str for k,v in headers.items())):raise ValueError(ERROR)
        scan=parse_commoncrawl_index(raws['selected_index.jsonl'],requested_url=manifest['original_url'],
            as_of=request.as_of,collection=manifest['collection'])
        selected=[p for p in scan.pointers if p.captured_at.strftime('%Y%m%d%H%M%S')==stamp]
        if len(selected)!=1:raise ValueError(ERROR)
        response=HTTPResponse(manifest['response_status'],manifest['response_url'],dict(headers),raws['record.gz'])
        candidate,record,receipt=verify_commoncrawl_record(selected[0],response,
            request=request,collection=manifest['collection'])
        receipt=dict(receipt,bundle_input_sha256=hashes,
            transport_independently_authenticated=False,model_input_released=False,
            ledger_registration_allowed=False,
            provenance='operator-sealed saved transport metadata; not transport authenticated by loader')
        return candidate,record,receipt
    except (ValueError,TypeError,KeyError,AttributeError,OSError,OverflowError,UnicodeError,RecursionError):
        raise ValueError(ERROR) from None
