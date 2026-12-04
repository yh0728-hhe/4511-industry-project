"""Narrow opt-in static YC profile layout; not ownership or claim truth."""
from dataclasses import dataclass,field
from html.parser import HTMLParser
import re
from urllib.parse import urlparse

_ROOT=re.compile(r'ycdc_new/pages/Companies/ShowPage-react-component-[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',re.I)
_VOID=frozenset('area base br col embed hr img input link meta param source track wbr'.split())
_HIDDEN=frozenset('script style noscript template svg nav footer'.split())

def _normalize(text):return ' '.join(text.split())
def _phrase(text,name):
    return re.search(r'(?<!\w)'+re.escape(_normalize(name))+r'(?!\w)',text,re.I) is not None

@dataclass(eq=False)
class _Node:
    tag:str
    attrs:dict
    parent:object=None
    hidden:bool=False
    children:list=field(default_factory=list)
    closed:bool=False

class _ProfileParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack=[];self.roots=[];self.nodes=0
    def handle_starttag(self,tag,attrs):
        self.nodes+=1
        if self.nodes>4096 or len(self.stack)>=64:raise ValueError('bound')
        parent=self.stack[-1] if self.stack else None
        values=dict(attrs)
        hidden=(bool(parent and parent.hidden) or tag in _HIDDEN or 'hidden' in values or
                str(values.get('aria-hidden','')).lower()=='true' or
                re.search(r'(?:^|;)\s*(?:display\s*:\s*none|visibility\s*:\s*hidden)\b',values.get('style') or '',re.I) is not None)
        node=_Node(tag,values,parent,hidden)
        if self.roots and self.roots[-1] in self.stack and len(values)!=len(attrs):raise ValueError('duplicate')
        if not hidden and tag=='div' and _ROOT.fullmatch(values.get('id') or ''):
            if len(values)!=len(attrs):raise ValueError('duplicate')
            self.roots.append(node)
        if parent:parent.children.append(node)
        if tag not in _VOID:self.stack.append(node)
        else:node.closed=True
    def handle_startendtag(self,tag,attrs):
        self.handle_starttag(tag,attrs)
        if tag not in _VOID:self.handle_endtag(tag)
    def handle_endtag(self,tag):
        in_root=any(root in self.stack for root in self.roots)
        if in_root and (not self.stack or self.stack[-1].tag!=tag):raise ValueError('nesting')
        for index in range(len(self.stack)-1,-1,-1):
            if self.stack[index].tag==tag:
                for node in self.stack[index:]:node.closed=True
                del self.stack[index:];return
    def handle_data(self,data):
        if self.stack and not self.stack[-1].hidden:self.stack[-1].children.append(data)

def _walk(node):
    if node.hidden:return
    yield node
    for child in node.children:
        if isinstance(child,_Node):yield from _walk(child)

def _text(node):
    if node.hidden:return ''
    return _normalize(' '.join(_text(child) if isinstance(child,_Node) else child for child in node.children))

def _within_section(node,root):
    parent=node.parent
    while parent is not None and parent is not root:
        if parent.tag=='section' and not parent.hidden:return True
        parent=parent.parent
    return False

def _official_link(node,name,domain):
    href=node.attrs.get('href')
    if not isinstance(href,str) or len(href)>1024 or any(c.isspace() or ord(c)<32 for c in href):return False
    try:
        parsed=urlparse(href);port=parsed.port
    except ValueError:return False
    if (parsed.scheme not in ('http','https') or parsed.hostname!=domain.lower() or
        parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment or
        port not in (None,443 if parsed.scheme=='https' else 80)):return False
    label=_text(node)
    return _phrase(label,name) or domain.lower() in label.lower()

def extract_profile_context(body,company_name,company_domain):
    """Return bounded visible profile prose and a fixed diagnostic code."""
    if (type(body) is not bytes or len(body)>524288 or not isinstance(company_name,str) or
        not _normalize(company_name) or not isinstance(company_domain,str) or not company_domain or
        any(c.isspace() for c in company_domain)):
        return None,'PROFILE_LAYOUT_INVALID'
    try:
        parser=_ProfileParser();parser.feed(body.decode('utf-8',errors='strict'));parser.close()
        if not parser.roots:return None,'PROFILE_ROOT_MISSING'
        if len(parser.roots)!=1 or not parser.roots[0].closed:return None,'PROFILE_LAYOUT_INVALID'
        root=parser.roots[0];nodes=list(_walk(root))
        headings=[node for node in nodes if node.tag=='h1']
        if len(headings)!=1 or _text(headings[0]).casefold()!=_normalize(company_name).casefold():
            return None,'PROFILE_HEADLINE_MISMATCH'
        if not any(_official_link(node,company_name,company_domain) for node in nodes if node.tag=='a'):
            return None,'PROFILE_OFFICIAL_LINK_MISSING'
        prose=[node for node in nodes if node.tag=='div' and 'prose' in (node.attrs.get('class') or '').split() and _within_section(node,root)]
        for node in prose:
            parent=node.parent
            while parent is not None and parent is not root:
                if parent in prose:return None,'PROFILE_PROSE_AMBIGUOUS'
                parent=parent.parent
        eligible=[_text(node) for node in prose if len(_text(node))>=80 and _phrase(_text(node),company_name)]
        if not eligible:return None,'PROFILE_PROSE_MISSING'
        if len(eligible)!=1:
            # Known description/founder/launch scopes may coexist. Do not pick
            # the first matching block or concatenate arbitrary page prose.
            from .yc_profile_sections import typed_context
            context,reason=typed_context(root,company_name)
            if context is not None:return context,reason
            return None,reason if reason!='PROFILE_TYPED_LAYOUT_UNSUPPORTED' else 'PROFILE_PROSE_AMBIGUOUS'
        if len(eligible[0])>12000:return None,'PROFILE_LAYOUT_INVALID'
        return eligible[0],'PROFILE_CONTEXT_SELECTED'
    except (ValueError,UnicodeError,RecursionError):
        return None,'PROFILE_LAYOUT_INVALID'
