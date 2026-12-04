"""Recognize only completed, bounded child timeout errors; never source data.

This never reads partial output after TimeoutExpired or recovers a failed body.
Caller preserves its transport-specific terminal timeout exception.
"""
import json


def _pairs(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError('DUPLICATE_CHILD_KEY')
        result[key]=value
    return result


def _reject(_):raise ValueError('NONFINITE_CHILD_VALUE')


def completed_source_timeout(returncode,stdout,*,worker):
    if worker not in ('archive','registry','commoncrawl'):raise ValueError('UNKNOWN_SOURCE_WORKER')
    if type(returncode) is not int or returncode!=2 or type(stdout) is not bytes or len(stdout)>512:
        return False
    try:value=json.loads(stdout.decode('utf-8'),object_pairs_hook=_pairs,parse_constant=_reject)
    except (ValueError,UnicodeError,RecursionError):return False
    if worker in ('archive','registry'):
        return value==dict(status='error',error=worker.upper()+'_WORKER_FAILED',diagnostic_code='TIMEOUT')
    if value==dict(error='COMMONCRAWL_WORKER_FAILURE',error_type='TimeoutError'):return True
    return any(value==dict(error='COMMONCRAWL_WORKER_FAILURE',error_type=kind,diagnostic_code='TIMEOUT')
               for kind in ('TimeoutError','URLError'))
