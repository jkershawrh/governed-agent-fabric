"""Optional, explicitly configured OpenAI-compatible proxy comparison adapter."""
import json
import os
import re
import stat
import time
import urllib.error
import urllib.parse
import urllib.request


class ProxyIdentityChanged(ValueError):
    """The catalog or reported response identity no longer matches the plan."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError('Proxy inference redirects are forbidden')


def validate_profile(profile):
    fields = {'id', 'api_base', 'model', 'system_fingerprint', 'max_tokens', 'timeout_seconds'}
    if not isinstance(profile, dict) or set(profile) != fields:
        raise ValueError('Invalid proxy profile fields')
    for key in ('id', 'model', 'system_fingerprint', 'api_base'):
        value = profile[key]
        if not isinstance(value, str) or not value or value != value.strip() or len(value) > 512:
            raise ValueError('Invalid proxy profile identifier')
    url = urllib.parse.urlsplit(profile['api_base'])
    if (url.scheme != 'https' or not url.hostname or url.username is not None
            or url.password is not None or url.port not in (None, 443)
            or url.path != '/v1' or url.query or url.fragment
            or '?' in profile['api_base'] or '#' in profile['api_base']
            or any(c.isspace() or ord(c) < 32 for c in profile['api_base'])):
        raise ValueError('Invalid HTTPS proxy base')
    if (type(profile['max_tokens']) is not int or not 1 <= profile['max_tokens'] <= 128
            or type(profile['timeout_seconds']) is not int
            or not 1 <= profile['timeout_seconds'] <= 30):
        raise ValueError('Invalid bounded proxy budget')


def credentials(profile):
    validate_profile(profile)
    if os.environ.get('FOLSOM_PROXY_API_BASE') != profile['api_base']:
        raise ValueError('Proxy destination does not match runtime configuration')
    path = os.environ.get('FOLSOM_PROXY_KEY_FILE')
    if not path:
        raise ValueError('Private proxy credential file required')
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
        with os.fdopen(fd, 'rb') as stream:
            info = os.fstat(stream.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
                raise ValueError('Proxy credential must be an owner-private regular file')
            raw = stream.read(1025)
    except OSError:
        raise ValueError('Cannot read private proxy credential file') from None
    if len(raw) > 1024:
        raise ValueError('Invalid proxy credential format')
    try:
        key = raw.decode('ascii').strip()
    except UnicodeDecodeError:
        raise ValueError('Invalid proxy credential format') from None
    if not re.fullmatch(r'[A-Za-z0-9_.-]{1,512}', key):
        raise ValueError('Invalid proxy credential format')
    return key


def request(profile, path, body=None):
    if path not in {'/models', '/chat/completions'} or ((path == '/chat/completions') != (body is not None)):
        raise ValueError('Unsupported proxy endpoint or method')
    key = credentials(profile)
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    req = urllib.request.Request(profile['api_base'] + path,
        data=json.dumps(body).encode() if body is not None else None,
        headers={'Content-Type': 'application/json', 'Authorization': 'Bearer ' + key})
    try:
        with opener.open(req, timeout=profile['timeout_seconds']) as response:
            payload = response.read(2_000_001)
    except urllib.error.HTTPError as error:
        raise ValueError('Proxy HTTP status ' + str(error.code)) from None
    except urllib.error.URLError:
        raise ValueError('Proxy transport failed') from None
    if len(payload) > 2_000_000:
        raise ValueError('Response exceeds proxy limit')
    result = json.loads(payload)
    if not isinstance(result, dict):
        raise ValueError('Invalid proxy response object')
    return result


def complete(case, candidate, *, procedure="public-cuad-fewshot-proxy-v1"):
    from local_inference import build_messages
    from public_benchmark import SCHEMA
    profile = candidate['profile']
    validate_profile(profile)
    if procedure == 'public-cuad-fewshot-proxy-v1':
        messages = build_messages(case['input'], 'fewshot-v2')
    elif procedure == 'public-clause-three-way-v1':
        from clause_decision import build_messages as three_way_messages, SCHEMA
        messages = three_way_messages(case['input'])
    elif procedure == 'public-clause-requirements-v2':
        from clause_requirements import build_messages as requirements_messages
        from clause_decision import SCHEMA
        messages = requirements_messages(case['input'])
    elif procedure == 'public-clause-evidence-v3':
        from clause_evidence import build_messages as evidence_messages, SCHEMA
        messages = evidence_messages(case['input'])
    elif procedure == 'public-clause-evidence-context-v4':
        from clause_evidence_context import build_messages as evidence_messages, SCHEMA
        messages = evidence_messages(case['input'])
    elif procedure == 'public-clause-source-alignment-v5':
        from clause_evidence_alignment import build_messages as evidence_messages, SCHEMA
        messages = evidence_messages(case['input'])
    elif procedure == 'public-clause-source-relations-v6':
        from clause_evidence_relations import build_messages as evidence_messages, SCHEMA
        if profile['max_tokens'] != 128 or profile['timeout_seconds'] != 30:
            raise ValueError('Relationship adapter budget changed')
        messages = evidence_messages(case['input'])
    else:
        raise ValueError('Unknown proxy procedure')
    inventory = request(profile, '/models')
    rows = inventory.get('data')
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError('Invalid proxy catalog')
    if sum(row.get('id') == profile['model'] for row in rows) != 1:
        raise ProxyIdentityChanged('Requested model absent or ambiguous in catalog')
    body = {'model': profile['model'], 'messages': messages, 'max_tokens': profile['max_tokens'],
        'temperature': 0, 'seed': 0, 'stream': False,
        'response_format': {'type': 'json_schema', 'json_schema': {
            'name': 'clause_relevance', 'strict': True, 'schema': SCHEMA}}}
    started = time.monotonic()
    response = request(profile, '/chat/completions', body)
    elapsed = time.monotonic() - started
    if (response.get('model') != profile['model']
            or response.get('system_fingerprint') != profile['system_fingerprint']):
        raise ProxyIdentityChanged('Reported proxy model or runtime identity changed')
    choices = response.get('choices')
    if (not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict)
            or choices[0].get('index') != 0 or choices[0].get('finish_reason') != 'stop'):
        raise ValueError('Proxy response completion or truncation failed')
    content = choices[0].get('message', {}).get('content')
    if not isinstance(content, str):
        raise ValueError('Missing proxy response content')
    usage = response.get('usage') or {}
    metrics = {key: usage.get(key) for key in ('prompt_tokens', 'completion_tokens', 'total_tokens')}
    if any(value is not None and (type(value) is not int or value < 0) for value in metrics.values()):
        raise ValueError('Invalid reported token usage')
    result = {'answer': json.loads(content), 'model_calls': 1, 'reported_model': response['model'],
        'reported_system_fingerprint': response['system_fingerprint'], 'usage': metrics,
        'http_elapsed_seconds': elapsed, 'authorizes_execution': False,
        'identity_scope': 'Reported alias and fingerprint only; weights and physical hardware unverified'}
    if procedure in {'public-clause-evidence-v3','public-clause-evidence-context-v4','public-clause-source-alignment-v5','public-clause-source-relations-v6'}:
        from clause_evidence import check
        if procedure == 'public-clause-evidence-context-v4':
            from clause_evidence_context import check
        if procedure == 'public-clause-source-alignment-v5':
            from clause_evidence_alignment import check
        if procedure == 'public-clause-source-relations-v6':
            from clause_evidence_relations import check
        values=[metrics[k] for k in ('prompt_tokens','completion_tokens','total_tokens')]
        if (not all(type(v) is int and v>=0 for v in values)
                or not 1<=values[2]<=4096 or values[0]+values[1]!=values[2]
                or values[1]>profile['max_tokens']):
            raise ValueError('Evidence response token budget unverified or exceeded')
        result.update(check(case['input'], result['answer']))
    return result
