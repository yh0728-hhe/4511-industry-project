"""Typed fallback for an already identity-bound static YC profile tree.
No network, model, date inference, ownership assertion or full-page fallback.
"""
import re
from .yc_profile_context import _Node,_walk,_text,_phrase,_normalize


def _ancestor(node, ancestor):
    current=node.parent
    while current is not None:
        if current is ancestor:return True
        current=current.parent
    return False

def _nearest_section(node,root):
    current=node.parent
    while current is not None and current is not root:
        if current.tag=='section' and not current.hidden:return current
        current=current.parent
    return None

def _headings(section):
    return [n for n in _walk(section) if n.tag in ('h1','h2','h3')]

def _prose(section,name):
    nodes=[n for n in _walk(section) if n.tag=='div' and 'prose' in (n.attrs.get('class') or '').split()]
    if any(_ancestor(child,parent) for child in nodes for parent in nodes if child is not parent):
        raise ValueError('TYPED_PROSE_NESTED')
    return [n for n in nodes if len(_text(n))>=80 and _phrase(_text(n),name)]

def select_typed_sections(root,company_name):
    """Select known visible sections, not arbitrary prose containing the name.
    Caller must separately establish exact profile headline/official-domain link
    and archived capture provenance. This returns text scopes, never evidence.
    """
    if not isinstance(root,_Node) or root.hidden or not root.closed:
        return [],'PROFILE_TYPED_LAYOUT_UNSUPPORTED'
    nodes=list(_walk(root));headers=[n for n in nodes if n.tag=='h1']
    if len(headers)!=1 or _text(headers[0]).casefold()!=_normalize(company_name).casefold():
        return [],'PROFILE_HEADLINE_MISMATCH'
    hero=_nearest_section(headers[0],root)
    if hero is None:return [],'PROFILE_TYPED_LAYOUT_UNSUPPORTED'
    try:
        main=_prose(hero,company_name)
        if len(main)!=1:return [],'PROFILE_TYPED_PROSE_AMBIGUOUS'
        blocks=[dict(kind='PROFILE_DESCRIPTION',text=_text(main[0]))]
        for label,kind in (('Active Founders','FOUNDER_BIOS'),('Company Launches','COMPANY_LAUNCH')):
            sections=[]
            for node in nodes:
                if node.tag!='section' or node is hero or _ancestor(hero,node):continue
                headings=_headings(node)
                if headings and _text(headings[0])==label:sections.append(node)
            if len(sections)>1:return [],'PROFILE_TYPED_SECTION_AMBIGUOUS'
            if not sections:continue
            section=sections[0];headings=_headings(section)
            if kind=='FOUNDER_BIOS':
                names=[h for h in headings[1:] if h.tag=='h3' and 2<=len(_text(h))<=120]
                if not names or len(_text(section))<80:return [],'PROFILE_TYPED_FOUNDERS_UNSUPPORTED'
                blocks.append(dict(kind=kind,text=_text(section)))
            else:
                # Named publisher heading variants only: optional launch rocket,
                # exact company name, then dash or colon. Never substring matching.
                title=re.compile(r'^(?:\U0001f680\s+)?'+re.escape(_normalize(company_name))+r'(?:\s+[-–—]\s+|:\s+)\S',re.I)
                titles=[h for h in headings if h.tag=='h3' and title.search(_text(h))]
                if len(titles)!=1:return [],'PROFILE_TYPED_LAUNCH_AMBIGUOUS'
                prose=_prose(section,company_name)
                prose=[n for n in prose if not any(_ancestor(h,n) or h is n for h in titles)]
                if len(prose)!=1:return [],'PROFILE_TYPED_LAUNCH_AMBIGUOUS'
                blocks.append(dict(kind=kind,text=_text(prose[0])))
        if any(len(b['text'])>12000 for b in blocks) or sum(len(b['text']) for b in blocks)>12000:
            return [],'PROFILE_LAYOUT_INVALID'
        return blocks,'PROFILE_TYPED_SECTIONS_SELECTED'
    except ValueError:
        return [],'PROFILE_TYPED_PROSE_AMBIGUOUS'

def typed_context(root,company_name):
    blocks,reason=select_typed_sections(root,company_name)
    if not blocks:return None,reason
    context='\n\n'.join('['+b['kind']+'; publisher-associated text, claims not independently verified]\n'+b['text'] for b in blocks)
    if len(context)>12000:return None,'PROFILE_LAYOUT_INVALID'
    return context,'PROFILE_CONTEXT_SELECTED_TYPED_SECTIONS'
