"""Strict bounded CLI event decoding; no I/O, execution or result interpretation."""
import json
import math


class StreamParseError(ValueError):
    pass


class _SemanticError(ValueError):
    pass


def _pairs(items):
    result={}
    for key,value in items:
        if key in result:raise _SemanticError('DUPLICATE_EVENT_KEY')
        result[key]=value
    return result


def _constant(value):
    raise _SemanticError('NONFINITE_EVENT_VALUE')


def _float(value):
    number=float(value)
    if not math.isfinite(number):raise _SemanticError('NONFINITE_EVENT_VALUE')
    return number


def _integer(value):
    if len(value.lstrip('-'))>128:raise _SemanticError('EVENT_INTEGER_DIGIT_CAP')
    return int(value)


def _check_depth(text):
    depth=0;quoted=False;escaped=False
    for char in text:
        if quoted:
            if escaped:escaped=False
            elif char=='\\':escaped=True
            elif char=='"':quoted=False
        elif char=='"':quoted=True
        elif char in '[{':
            depth+=1
            if depth>64:raise _SemanticError('EVENT_DEPTH_CAP')
        elif char in ']}':depth-=1


def _incomplete_json(error,text):
    if error.msg.startswith('Unterminated string') or error.pos>=len(text.rstrip()):return True
    if error.msg.startswith('Invalid \\uXXXX escape'):
        suffix=text[error.pos:]
        return (suffix.startswith('u') and len(suffix)<5 and
                all(c in '0123456789abcdefABCDEF' for c in suffix[1:]))
    return False


def decode_events(raw,*,allow_partial_tail=False,max_bytes=2000000,max_events=2048):
    if (type(raw) is not bytes or type(allow_partial_tail) is not bool or
            type(max_bytes) is not int or not 1<=max_bytes<=8000000 or
            type(max_events) is not int or not 1<=max_events<=4096):
        raise StreamParseError('INVALID_EVENT_STREAM_BOUNDS')
    if len(raw)>max_bytes:raise StreamParseError('EVENT_STREAM_BYTE_CAP')
    lines=raw.split(b'\n');events=[]
    for number,line in enumerate(lines):
        if not line.strip():continue
        may_drop=(allow_partial_tail and number==len(lines)-1 and not raw.endswith(b'\n'))
        try:
            text=line.decode('utf-8')
            _check_depth(text)
            value=json.loads(text,object_pairs_hook=_pairs,parse_constant=_constant,parse_float=_float,parse_int=_integer)
        except _SemanticError:
            raise StreamParseError('INVALID_EVENT_SEMANTICS') from None
        except UnicodeDecodeError as exc:
            if may_drop and exc.reason=='unexpected end of data' and exc.end==len(line):break
            raise StreamParseError('MALFORMED_EVENT_FRAME') from None
        except json.JSONDecodeError as exc:
            if may_drop and _incomplete_json(exc,text):break
            raise StreamParseError('MALFORMED_EVENT_FRAME') from None
        except (ValueError,RecursionError,OverflowError):
            raise StreamParseError('EVENT_NUMBER_OR_NESTING_LIMIT') from None
        if not isinstance(value,dict) or not isinstance(value.get('type'),str) or not value['type'].strip():
            raise StreamParseError('INVALID_EVENT_SHAPE')
        events.append(value)
        if len(events)>max_events:raise StreamParseError('EVENT_COUNT_CAP')
    return tuple(events)
