"""Pure Common Crawl index request building. No networking."""
from urllib.parse import urlencode
from .commoncrawl_index import _homepage, _COLLECTION, CapturePointer, parse_commoncrawl_index
from datetime import datetime, timezone
import json


def build_index_request(requested_url, collection):
    try:
        homepage = _homepage(requested_url)
        if not isinstance(collection, str) or _COLLECTION.fullmatch(collection) is None:
            raise ValueError()
        url = f'https://index.commoncrawl.org/{collection}-index'
        query = urlencode([
            ('url', homepage),
            ('matchType', 'exact'),
            ('output', 'json'),
            ('filter', 'status:200'),
            ('filter', 'mime:text/html'),
        ])
        headers = {'Accept-Encoding': 'identity'}
        return f'{url}?{query}', headers
    except ValueError:
        raise ValueError('INVALID_COMMONCRAWL_REQUEST') from None


def build_record_request(pointer, collection):
    """Build one validated Range request; a pointer is not source proof."""
    try:
        if type(pointer) is not CapturePointer:raise ValueError()
        if (type(pointer.offset) is not int or type(pointer.length) is not int or
                not 0<=pointer.offset<=2**63-1 or not 1<=pointer.length<=262144 or
                pointer.offset+pointer.length-1>2**63-1):raise ValueError()
        stamp=pointer.captured_at
        if not isinstance(stamp,datetime) or stamp.tzinfo is None or stamp.utcoffset() is None:
            raise ValueError()
        row=dict(url=pointer.url,timestamp=stamp.astimezone(timezone.utc).strftime('%Y%m%d%H%M%S'),
            digest=pointer.digest_sha1_base32,filename=pointer.filename,offset=str(pointer.offset),
            length=str(pointer.length),status='200',mime='text/html')
        scan=parse_commoncrawl_index(json.dumps(row).encode(),requested_url=pointer.url,
            as_of=stamp,collection=collection)
        if len(scan.pointers)!=1 or scan.pointers[0]!=pointer:raise ValueError()
        return pointer.data_url,{'Accept-Encoding':'identity','Range':pointer.range_header}
    except (ValueError,TypeError,AttributeError,OverflowError):
        raise ValueError('INVALID_COMMONCRAWL_REQUEST') from None
