"""Operator-owned presets from historical identity only; no labels/crosswalks."""
from pathlib import Path
from urllib.parse import urlsplit
from .historical_identity_parser import parse_historical_identities
from .discovery_workflow import _parse_config

DEFAULT_MANDATE='Assess the company as of the historical cutoff. Identify evidence-backed considerations, essential unknowns, and the next diligence questions. Do not infer negative outcomes from unavailable evidence.'

def load_company_catalog(csv_path,*,mandate=DEFAULT_MANDATE,model='claude-sonnet-5',max_seconds=480,max_model_calls=24,max_search_reservations=12):
    path=Path(csv_path)
    if path.is_symlink():raise ValueError('IDENTITY_INPUT_SYMLINK')
    with path.open('rb') as stream:raw=stream.read(1048577)
    identities=parse_historical_identities(raw)
    presets={};held=[]
    for row in identities:
        if urlsplit(row['website_url']).path not in ('','/'):
            held.append(dict(company_ref=row['company_ref'],name=row['name'],reason='NON_ROOT_DECLARED_WEBSITE_REQUIRES_DOMAIN_CONFIRMATION'))
            continue
        config=dict(company=dict(company_id=row['company_ref'],name=row['name'],domain=row['domain']),
            mandate=mandate,as_of='2024-04-04T23:59:59Z',model=model,max_model_calls=max_model_calls,
            max_search_reservations=max_search_reservations,max_seconds=max_seconds,max_research_passes=2,
            max_specialists=2,max_sources=2,check_argument_support=True,verify_publishers=True,
            publisher_max_body_bytes=524288,enable_yc_profiles=True,
            analysis_cli_stream_output=True,analysis_cli_effort='low')
        _parse_config(config)
        presets[row['company_ref']]=config
    return dict(presets=presets,held=held,identity_count=len(identities))

def load_company_presets(csv_path,**options):
    return load_company_catalog(csv_path,**options)['presets']
