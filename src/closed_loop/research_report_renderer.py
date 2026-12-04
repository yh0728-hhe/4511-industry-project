"""Claude completed draft manually reviewed/revised by Codex; deterministic rendering only."""

import html
import re
import math
import urllib.parse

MD_ESCAPE_CHARS = r"\`*_{}[]()#+-.!|<>\""

def _is_missing(v):
    return v is None or v == "" or (isinstance(v, (list, dict)) and len(v) == 0)

def _disp(v):
    if v is None:
        return "Unknown"
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(v)
    if isinstance(v, str):
        return v if v.strip() != "" else "Unknown"
    return "Unknown"

def _num_disp(v):
    if v is None:
        return "Unknown"
    if isinstance(v, bool):
        return "Unknown"
    if isinstance(v, (int, float)) and math.isfinite(v):
        return str(v)
    return "Unknown"

def _valid_url(u):
    if not isinstance(u, str):
        return None
    if len(u) == 0 or len(u) > 4096:
        return None
    if any(ord(c) < 0x20 or ord(c) in (0x7f, 92) for c in u):
        return None
    if re.search(r"\s", u):
        return None
    for bad in ("<", ">", "`", '"'):
        if bad in u:
            return None
    try:
        parts = urllib.parse.urlsplit(u)
    except Exception:
        return None
    if parts.scheme not in ("http", "https"):
        return None
    if not parts.hostname:
        return None
    if parts.username or parts.password:
        return None
    try:
        port = parts.port
        if port == 0:
            return None
    except ValueError:
        return None
    if "@" in parts.netloc:
        return None
    return u

def _md_escape(text):
    s = str(text)
    out = []
    for ch in s:
        if ch in "\\`*_{}[]()#+-.!|":
            out.append("\\" + ch)
        elif ch == "<":
            out.append("\\<")
        elif ch == ">":
            out.append("\\>")
        else:
            out.append(ch)
    return "".join(out)

def _md_text(v):
    return _md_escape(_disp(v))

def _get(d, k, default=None):
    if not isinstance(d, dict):
        return default
    v = d.get(k, default)
    return v if v is not None else default

def _safe_list(v):
    return v if isinstance(v, list) else []

def _decision_label(v):
    if isinstance(v, str) and v.strip().upper() == "MORE_DILIGENCE":
        return "Further research needed"
    return _disp(v)

def _execution_label(value):
    if not isinstance(value,str):return _disp(value)
    return {'DISCOVERY_RUNTIME_EXECUTED':'Run completed',
            'DISCOVERY_RUNTIME_STOPPED':'Run stopped before completion',
            'DISCOVERY_RUNTIME_FAILED':'Run stopped after an execution error'}.get(value,_disp(value))

def _stop_label(value):
    if not isinstance(value,str):return _disp(value)
    return {'NO_NEW_EVIDENCE':'No additional evidence passed verification',
            'RESEARCH_PASS_CAP':'Configured research-pass limit reached',
            'EVIDENCE_REVIEW_COMPLETE':'Evidence review completed',
            'NO_ADMITTED_FACTS':'No source context passed this run\'s checks',
            'CALL_CAP':'Configured call limit reached',
            'STOP_OR_DEADLINE':'Run stopped or time limit reached',
            'ARCHIVE_REQUEST_TIMEOUT':'Historical source request timed out'}.get(value,_disp(value))

LIMITS_MANDATORY = "Evidence consistency is not independent verification of business claims or model accuracy."

def _build_limits(report):
    lim = _safe_list(_get(report, "limitations", []))
    out = [str(x) for x in lim if isinstance(x, str) and x.strip() != ""]
    if LIMITS_MANDATORY not in out:
        out.append(LIMITS_MANDATORY)
    if 'Evidence availability dates are not fundraising transaction dates.' not in out:
        out.append('Evidence availability dates are not fundraising transaction dates.')
    return out

def render_report_html(report):
    report = report if isinstance(report, dict) else {}
    e = html.escape
    name = e(_disp(_get(report, "company_name")))
    domain = e(_disp(_get(report, "company_domain")))
    cutoff = e(_disp(_get(report, "historical_cutoff")))
    decision = e(_decision_label(_get(report, "decision")))
    status = e(_execution_label(_get(report, "execution_status")))
    stop_reason = e(_stop_label(_get(report, "stop_reason")))
    summary = e(_disp(_get(report, "summary")))

    questions = _safe_list(_get(report, "questions", []))
    q_html = "".join("<li>%s</li>" % e(_disp(q)) for q in questions) or "<li>Unknown</li>"

    considerations = _safe_list(_get(report, "considerations", []))
    cons_html = ""
    if considerations:
        for c in considerations:
            c = c if isinstance(c, dict) else {}
            side = e(_disp(_get(c, "side")))
            text = e(_disp(_get(c, "text")))
            cits = _safe_list(_get(c, "citations", []))
            cits_str = e(", ".join(str(x) for x in cits)) if cits else "Unknown"
            review = e(_disp(_get(c, "review_note")))
            cons_html += (
                '<div class="card"><p><strong>Side:</strong> %s</p>'
                '<p>%s</p><p><strong>Citations:</strong> %s</p>'
                '<p><strong>Review note:</strong> %s</p></div>'
                % (side, text, cits_str, review)
            )
    else:
        cons_html = "<p>Unknown</p>"

    sources = _safe_list(_get(report, "sources", []))
    src_html = ""
    if sources:
        for s in sources:
            s = s if isinstance(s, dict) else {}
            label = e(_disp(_get(s, "label")))
            url_raw = _get(s, "url")
            valid = _valid_url(url_raw) if isinstance(url_raw, str) else None
            avail = e(_disp(_get(s, "available_by")))
            scope = e(_disp(_get(s, "scope")))
            if valid:
                url_disp = '<a href="%s" rel="nofollow noopener">%s</a>' % (e(valid), e(valid))
            else:
                url_disp = "Unavailable"
            src_html += (
                '<div class="src-card"><p><strong>%s</strong></p><p>%s</p>'
                '<p>Evidence available by: %s</p><p>Scope: %s</p></div>'
                % (label, url_disp, avail, scope)
            )
    else:
        src_html = "<p>Unknown</p>"

    usage = _get(report, "usage", {}) or {}
    calls = e(_num_disp(_get(usage, "model_cli_calls")))
    intents = e(_num_disp(_get(usage, "source_get_intents")))
    newhttp = e(_num_disp(_get(usage, "new_source_http")))
    elapsed = e(_num_disp(_get(usage, "elapsed_seconds")))
    note = e(_disp(_get(usage, "measurement_note")))

    limits = _build_limits(report)
    limits_html = "".join("<li>%s</li>" % e(x) for x in limits)

    integrity = e(_disp(_get(report, "integrity_note")))

    css = """
    body{font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,sans-serif;
    font-size:16px;color:#1a2b4c;background:#f4f7fb;margin:0;padding:0;}
    .wrap{overflow-wrap:anywhere;max-width:980px;margin:0 auto;padding:24px;}
    h1{color:#0b2d66;} h2{color:#123b7a;border-bottom:2px solid #c7d7f0;padding-bottom:6px;margin-top:40px;}
    .card,.src-card{background:#fff;border:1px solid #d6e2f5;border-radius:8px;padding:16px;margin:12px 0;}
    .src-cards{display:flex;flex-wrap:wrap;gap:12px;}
    .src-card{flex:1 1 280px;}
    a{color:#0b5fcc;word-break:break-all;}
    ul{line-height:1.6;}
    @media print{body{background:#fff;}.card,.src-card{border:1px solid #999;}}
    """

    return (
        "<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Research brief</title><style>%s</style></head><body><div class=\"wrap\">"
        "<h1>Research brief</h1>"
        "<p><strong>Company:</strong> %s<br><strong>Domain:</strong> %s<br>"
        "<strong>Historical cutoff:</strong> %s</p>"
        "<p><strong>Decision:</strong> %s</p>"
        "<p>%s</p>"
        "<h2>Research status</h2><p><strong>Status:</strong> %s<br><strong>Stop reason:</strong> %s</p>"
        "<h2>Evidence available</h2><div class=\"src-cards\">%s</div>"
        "<h2>Provisional considerations</h2>"
        "<p><em>Arguments are provisional, automatically generated considerations, never verified facts or investment accuracy.</em></p>%s"
        "<h2>Unresolved questions</h2><ul>%s</ul>"
        "<h2>Run usage</h2><ul><li>Recorded model dispatches: %s</li><li>Recorded source reads: %s</li>"
        "<li>New source requests: %s</li><li>Elapsed seconds: %s</li><li>Note: %s</li></ul>"
        "<h2>Limits and provenance</h2><ul>%s</ul>"
        "<p><strong>Integrity note:</strong> %s</p>"
        "</div></body></html>"
        % (css, name, domain, cutoff, decision, summary, status, stop_reason,
           src_html, cons_html, q_html, calls, intents, newhttp, elapsed, note,
           limits_html, integrity)
    )

def render_report_markdown(report):
    report = report if isinstance(report, dict) else {}
    lines = []
    lines.append("# Research brief\n")
    lines.append("- **Company:** %s" % _md_text(_get(report, "company_name")))
    lines.append("- **Domain:** %s" % _md_text(_get(report, "company_domain")))
    lines.append("- **Historical cutoff:** %s" % _md_text(_get(report, "historical_cutoff")))
    lines.append("- **Decision:** %s" % _md_escape(_decision_label(_get(report, "decision"))))
    lines.append("")
    lines.append(_md_text(_get(report, "summary")))

    lines.append("\n## Research status\n")
    lines.append("- Status: %s" % _md_escape(_execution_label(_get(report, "execution_status"))))
    lines.append("- Stop reason: %s" % _md_escape(_stop_label(_get(report, "stop_reason"))))

    lines.append("\n## Evidence available\n")
    sources = _safe_list(_get(report, "sources", []))
    if sources:
        for s in sources:
            s = s if isinstance(s, dict) else {}
            label = _md_text(_get(s, "label"))
            url_raw = _get(s, "url")
            valid = _valid_url(url_raw) if isinstance(url_raw, str) else None
            avail = _md_text(_get(s, "available_by"))
            scope = _md_text(_get(s, "scope"))
            url_part = "<%s>" % valid if valid else "Unavailable"
            lines.append("- **%s** %s (evidence available by: %s; scope: %s)" % (label, url_part, avail, scope))
    else:
        lines.append("Unknown")

    lines.append("\n## Provisional considerations\n")
    lines.append("_Arguments are provisional, automatically generated considerations, never verified facts or investment accuracy._")
    considerations = _safe_list(_get(report, "considerations", []))
    if considerations:
        for c in considerations:
            c = c if isinstance(c, dict) else {}
            side = _md_text(_get(c, "side"))
            text = _md_text(_get(c, "text"))
            cits = _safe_list(_get(c, "citations", []))
            cits_str = _md_escape(", ".join(str(x) for x in cits)) if cits else "Unknown"
            review = _md_text(_get(c, "review_note"))
            lines.append("- **%s**: %s (citations: %s; review note: %s)" % (side, text, cits_str, review))
    else:
        lines.append("Unknown")

    lines.append("\n## Unresolved questions\n")
    questions = _safe_list(_get(report, "questions", []))
    if questions:
        for q in questions:
            lines.append("- %s" % _md_text(q))
    else:
        lines.append("- Unknown")

    usage = _get(report, "usage", {}) or {}
    lines.append("\n## Run usage\n")
    lines.append("- Recorded model dispatches: %s" % _md_escape(_num_disp(_get(usage, "model_cli_calls"))))
    lines.append("- Recorded source reads: %s" % _md_escape(_num_disp(_get(usage, "source_get_intents"))))
    lines.append("- New source requests: %s" % _md_escape(_num_disp(_get(usage, "new_source_http"))))
    lines.append("- Elapsed seconds: %s" % _md_escape(_num_disp(_get(usage, "elapsed_seconds"))))
    lines.append("- Note: %s" % _md_text(_get(usage, "measurement_note")))

    lines.append("\n## Limits and provenance\n")
    for lim in _build_limits(report):
        lines.append("- %s" % _md_escape(lim))

    lines.append("\n**Integrity note:** %s" % _md_text(_get(report, "integrity_note")))

    return "\n".join(lines) + "\n"
