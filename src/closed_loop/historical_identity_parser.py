"""Historical identity-only CSV projection; never returns outcome/analysis fields."""
import csv
import io
import re

_MAX_BYTES = 1024 * 1024
_MAX_ROWS = 1000
_REQUIRED_HEADERS = ("Company Name", "Company Website", "YC Link")
_SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,79}")
_HOSTNAME_LABEL_RE = re.compile(r"[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


def _err(code):
    return ValueError(code)


def _check_no_control(s):
    if _CONTROL_RE.search(s):
        raise _err("ERR_CONTROL_CHAR")


def _parse_name(raw):
    if raw is None:
        raise _err("ERR_MISSING_CELL")
    s = raw.strip()
    if not s:
        raise _err("ERR_EMPTY_NAME")
    if len(s) > 200:
        raise _err("ERR_NAME_TOO_LONG")
    _check_no_control(raw)
    _check_no_control(s)
    return s


def _validate_hostname(hostname):
    if not hostname:
        raise _err("ERR_BAD_HOSTNAME")
    if hostname != hostname.strip():
        raise _err("ERR_BAD_HOSTNAME")
    _check_no_control(hostname)
    for ch in hostname:
        if ord(ch) > 127:
            raise _err("ERR_BAD_HOSTNAME")
    if hostname != hostname.lower():
        raise _err("ERR_BAD_HOSTNAME")
    if len(hostname)>253:
        raise _err("ERR_BAD_HOSTNAME")
    labels = hostname.split(".")
    if not re.fullmatch(r"[a-z]{2,63}", labels[-1]):
        raise _err("ERR_BAD_HOSTNAME")
    if len(labels) < 2:
        raise _err("ERR_BAD_HOSTNAME")
    for label in labels:
        if not label:
            raise _err("ERR_BAD_HOSTNAME")
        if not _HOSTNAME_LABEL_RE.fullmatch(label):
            raise _err("ERR_BAD_HOSTNAME")
    return hostname


def _parse_website(raw):
    if raw is None:
        raise _err("ERR_MISSING_CELL")
    s = raw.strip()
    if not s or s != raw:
        if raw is None:
            raise _err("ERR_MISSING_CELL")
    if not s:
        raise _err("ERR_EMPTY_WEBSITE")
    _check_no_control(raw)
    if raw != raw.strip():
        raise _err("ERR_WEBSITE_WHITESPACE")
    s = raw
    for ch in s:
        if ch.isspace():
            raise _err("ERR_WEBSITE_WHITESPACE")
    m = re.fullmatch(r"(https?)://([^/?#]+)(/[^?#]*)?(\?[^#]*)?(#.*)?", s)
    if not m:
        raise _err("ERR_BAD_WEBSITE")
    scheme, authority, path, query, fragment = m.groups()
    if fragment is not None:
        raise _err("ERR_BAD_WEBSITE")
    if "@" in authority:
        raise _err("ERR_WEBSITE_CREDENTIALS")
    if ":" in authority:
        raise _err("ERR_WEBSITE_PORT")
    hostname = authority
    _validate_hostname(hostname)
    return hostname


def _parse_yc_link(raw):
    if raw is None:
        raise _err("ERR_MISSING_CELL")
    s = raw
    if s != s.strip():
        raise _err("ERR_YC_WHITESPACE")
    if not s:
        raise _err("ERR_EMPTY_YC_LINK")
    _check_no_control(s)
    for ch in s:
        if ch.isspace():
            raise _err("ERR_YC_WHITESPACE")

    trailing_slash = False
    body = s
    if body.endswith("/"):
        trailing_slash = True
        body = body[:-1]

    prefix = "https://www.ycombinator.com/companies/"
    if not body.startswith(prefix):
        raise _err("ERR_BAD_YC_LINK")
    remainder = body[len(prefix):]

    if "@" in remainder:
        raise _err("ERR_YC_CREDENTIALS")
    if "?" in remainder or "#" in remainder:
        raise _err("ERR_YC_QUERY_FRAGMENT")
    if ":" in remainder:
        raise _err("ERR_YC_PORT")
    if "/" in remainder:
        raise _err("ERR_BAD_YC_LINK")

    if not _SLUG_RE.fullmatch(remainder):
        raise _err("ERR_BAD_YC_SLUG")

    canonical = prefix + remainder
    return remainder, canonical, trailing_slash


def parse_historical_identities(raw):
    if not isinstance(raw, bytes):
        raise _err("ERR_INPUT_TYPE")
    if len(raw) == 0:
        raise _err("ERR_EMPTY_INPUT")
    if len(raw) > _MAX_BYTES:
        raise _err("ERR_INPUT_TOO_LARGE")

    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]

    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise _err("ERR_BAD_ENCODING")

    try:
        reader = csv.reader(io.StringIO(text), strict=True)
        rows = list(reader)
    except csv.Error:
        raise _err("ERR_CSV_PARSE")

    if not rows:
        raise _err("ERR_NO_HEADER")

    header = rows[0]
    if len(header) == 0:
        raise _err("ERR_NO_HEADER")

    seen_headers = set()
    for h in header:
        if h is None or h.strip() == "" or h != h.strip():
            raise _err("ERR_BAD_HEADER")
        if h in seen_headers:
            raise _err("ERR_DUPLICATE_HEADER")
        seen_headers.add(h)

    for required in _REQUIRED_HEADERS:
        if required not in seen_headers:
            raise _err("ERR_MISSING_REQUIRED_HEADER")

    data_rows = rows[1:]
    if len(data_rows) == 0:
        raise _err("ERR_NO_DATA_ROWS")
    if len(data_rows) > _MAX_ROWS:
        raise _err("ERR_TOO_MANY_ROWS")

    ncols = len(header)
    name_idx = header.index("Company Name")
    web_idx = header.index("Company Website")
    yc_idx = header.index("YC Link")

    results = []
    seen_refs = set()

    for row in data_rows:
        if len(row) != ncols:
            raise _err("ERR_MALFORMED_ROW")

        name_cell = row[name_idx]
        web_cell = row[web_idx]
        yc_cell = row[yc_idx]

        name = _parse_name(name_cell)
        domain = _parse_website(web_cell)
        slug, canonical, _ = _parse_yc_link(yc_cell)

        if slug in seen_refs:
            raise _err("ERR_DUPLICATE_COMPANY_REF")
        seen_refs.add(slug)

        results.append({
            "company_ref": slug,
            "name": name,
            "domain": domain,
            "website_url": web_cell,
            "yc_url": canonical,
        })

    return results
