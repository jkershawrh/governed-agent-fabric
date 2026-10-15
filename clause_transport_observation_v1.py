"""Optional phase-aware worker; fixed safe diagnostics, one invocation, no retry."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import clause_context_experiment_v9 as candidate

PHASES = ('preflight', 'catalog', 'completion', 'validation')
DELIVERY = {'preflight': 'not_attempted', 'catalog': 'not_attempted',
            'completion': 'indeterminate', 'validation': 'response_received'}
WORKER_CATEGORIES = {'timeout', 'http_status', 'transport_failure', 'invalid_json',
                     'response_validation', 'worker_error', 'invalid_input'}


def diagnostic(phase, category, http_status=None, delivery=None):
    return {'phase': phase, 'category': category, 'http_status': http_status,
            'completion_delivery': delivery if delivery is not None else DELIVERY[phase]}


def failure_category(error, phase):
    if phase == 'validation':
        return 'response_validation', None
    if isinstance(error, TimeoutError):
        return 'timeout', None
    if isinstance(error, json.JSONDecodeError):
        return 'invalid_json', None
    # Only library-generated exact messages may contribute a bounded status code.
    # Never retain arbitrary exception messages or class names.
    if type(error) is ValueError and len(error.args) == 1 and isinstance(error.args[0], str):
        message = error.args[0]
        if len(message) <= 64:
            match = re.fullmatch(r'Proxy HTTP status ([1-5][0-9]{2})', message)
            if match:
                return 'http_status', int(match[1])
            if message == 'Proxy transport failed':
                return 'transport_failure', None
    return 'worker_error', None


def validate_response(response, data, profile, arm, elapsed):
    candidate.require(response.get('model') == profile['model']
                      and response.get('system_fingerprint') == profile['system_fingerprint'],
                      'Reported runtime identity changed')
    choices = response.get('choices')
    candidate.require(isinstance(choices, list) and len(choices) == 1 and isinstance(choices[0], dict)
                      and choices[0].get('index') == 0 and choices[0].get('finish_reason') == 'stop',
                      'Completion or truncation failed')
    message = choices[0].get('message')
    candidate.require(isinstance(message, dict) and isinstance(message.get('content'), str),
                      'Missing response content')
    usage = response.get('usage')
    candidate.require(isinstance(usage, dict), 'Missing provider usage')
    result = candidate.checker.check(data, json.loads(message['content']))
    result.update(model_calls=1, reported_model=response['model'],
                  reported_system_fingerprint=response['system_fingerprint'],
                  usage={k: usage.get(k) for k in ('prompt_tokens', 'completion_tokens', 'total_tokens')},
                  http_elapsed_seconds=elapsed, identity_scope=candidate.IDENTITY_SCOPE,
                  procedure_revision=candidate.PROCEDURES[arm])
    candidate.validate_result(data, profile, arm, result)
    return result


def observe(data, profile, arm, emit):
    phase = 'preflight'
    try:
        emit({'event': 'phase', 'phase': phase})
        candidate.validate_profile(profile)
        messages = candidate.build_messages(data, arm)
        candidate.require(os.environ.get('FOLSOM_PROXY_INFERENCE_ENABLED') == '1', 'Live worker not enabled')
        phase = 'catalog'; emit({'event': 'phase', 'phase': phase})
        rows = candidate.proxy.request(profile, '/models').get('data')
        candidate.require(isinstance(rows, list) and all(isinstance(r, dict) for r in rows)
                          and sum(r.get('id') == profile['model'] for r in rows) == 1,
                          'Model catalog identity failed')
        body = {'model': profile['model'], 'messages': messages, 'max_tokens': profile['max_tokens'],
                'temperature': 0, 'seed': 0, 'stream': False,
                'response_format': {'type': 'json_schema', 'json_schema': {
                    'name': 'clause_relevance', 'strict': True, 'schema': candidate.checker.SCHEMA}}}
        phase = 'completion'; emit({'event': 'phase', 'phase': phase})
        started = time.monotonic()
        response = candidate.proxy.request(profile, '/chat/completions', body)
        elapsed = time.monotonic() - started
        phase = 'validation'; emit({'event': 'phase', 'phase': phase})
        result = validate_response(response, data, profile, arm, elapsed)
        emit({'event': 'result', 'result': result})
        return 0
    except Exception as error:
        category, status = failure_category(error, phase)
        emit({'event': 'failure', 'diagnostics': diagnostic(phase, category, status)})
        return 2


def events_from(stdout, partial=False):
    candidate.require(isinstance(stdout, (str, bytes)) and len(stdout) <= 65536, 'Invalid event stream')
    text = stdout.decode('utf-8') if isinstance(stdout, bytes) else stdout
    lines = text.splitlines()
    if partial and text and not text.endswith('\n'):
        lines = lines[:-1]
    else:
        candidate.require(not text or text.endswith('\n'), 'Truncated event stream')
    candidate.require(len(lines) <= 5, 'Extra events')
    return [json.loads(line) for line in lines]


def observed_phase(stdout):
    try:
        rows = events_from(stdout, partial=True)
        phases = []
        for row in rows:
            if row in ({'event': 'phase', 'phase': p} for p in PHASES):
                candidate.require(len(phases) < len(PHASES)
                                  and row['phase'] == PHASES[len(phases)], 'Phase order changed')
                phases.append(row['phase'])
            else:
                # A terminal event need not be trusted for a deadline observation.
                candidate.require(row is rows[-1] and isinstance(row, dict)
                                  and row.get('event') in {'result', 'failure'}, 'Invalid prefix')
        return phases[-1] if phases else 'unknown'
    except Exception:
        return 'unknown'


def uncertain(category, phase='unknown', outcome='adapter_failure'):
    return {'outcome': outcome, 'result': None,
            'diagnostics': diagnostic(phase, category, delivery='indeterminate')}


def decode_worker(stdout, returncode, data, profile, arm):
    try:
        rows = events_from(stdout)
        candidate.require(2 <= len(rows) <= 5, 'Incomplete event stream')
        prefix, terminal = rows[:-1], rows[-1]
        expected = [{'event': 'phase', 'phase': p} for p in PHASES[:len(prefix)]]
        candidate.require(prefix == expected and isinstance(terminal, dict), 'Phase order changed')
        phase = prefix[-1]['phase']
        if set(terminal) == {'event', 'result'} and terminal['event'] == 'result':
            candidate.require(returncode == 0 and phase == 'validation', 'Invalid successful terminal')
            candidate.validate_result(data, profile, arm, terminal['result'])
            return {'outcome': 'completed', 'result': terminal['result'], 'diagnostics': None}
        candidate.require(returncode == 2 and set(terminal) == {'event', 'diagnostics'}
                          and terminal['event'] == 'failure', 'Invalid failure terminal')
        info = terminal['diagnostics']
        candidate.require(isinstance(info, dict) and set(info) == {
            'phase', 'category', 'http_status', 'completion_delivery'}
            and info['phase'] == phase and info['category'] in WORKER_CATEGORIES
            and info['completion_delivery'] == DELIVERY[phase], 'Invalid failure diagnostic')
        status = info['http_status']
        candidate.require((info['category'] == 'http_status' and type(status) is int and 100 <= status <= 599
                           and phase in {'catalog', 'completion'})
                          or (info['category'] != 'http_status' and status is None), 'Invalid HTTP status')
        candidate.require(info['category'] != 'invalid_input' or phase == 'preflight', 'Invalid input phase')
        candidate.require(info['category'] != 'response_validation' or phase == 'validation', 'Invalid validation phase')
        return {'outcome': 'adapter_failure', 'result': None, 'diagnostics': info}
    except Exception:
        return uncertain('invalid_worker_protocol')


def run_worker(data, profile, arm):
    try:
        process = subprocess.run([sys.executable, str(Path(__file__)), '_invoke'],
            input=json.dumps({'data': data, 'profile': profile, 'arm': arm}), capture_output=True,
            text=True, timeout=40, check=False)
    except subprocess.TimeoutExpired as error:
        return uncertain('worker_deadline', observed_phase(error.stdout or b''), 'deadline_exceeded')
    except Exception:
        return uncertain('worker_launch_error')
    return decode_worker(process.stdout, process.returncode, data, profile, arm)


def main():
    if sys.argv[1:] != ['_invoke']:
        raise SystemExit('This worker requires a separately governed caller.')
    emit = lambda event: print(json.dumps(event), flush=True)
    try:
        payload = json.load(sys.stdin)
        candidate.require(isinstance(payload, dict) and set(payload) == {'data', 'profile', 'arm'},
                          'Invalid worker input')
    except Exception:
        emit({'event': 'phase', 'phase': 'preflight'})
        emit({'event': 'failure', 'diagnostics': diagnostic('preflight', 'invalid_input')})
        return 2
    return observe(payload['data'], payload['profile'], payload['arm'], emit)


if __name__ == '__main__':
    raise SystemExit(main())
