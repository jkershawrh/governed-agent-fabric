"""Read-only Cascade construction runner (evidence/cascade-construction-v1).

Consumes the raw read-only capture directory (state files, frozen
classifier-evidence spools, /stats and /health snapshots, anchor-proposal
files captured from the anchor-proposals PVC) and produces the sanitized
construction artifacts through cascade_reference_v1. Deterministic by
construction: no clock reads, no randomness, canonical sorting everywhere;
two processes over the same capture must produce byte-identical output.

Usage:
  python scripts/run_cascade_construction_v1.py <raw-capture-dir> <output-dir> \
      --frozen-at <iso8601> --captured-at <iso8601> --label <run-label>
"""
import argparse
import gzip
import hashlib
import json
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import cascade_reference_v1 as cr  # noqa: E402

SPOOL_INSTANCES = ('cascade-aap', 'cascade-k8s')
GENERATION = 'classifier-evidence-gen1-frozen-20260908'
ENVIRONMENT = 'cascade-compression/ocpv-infra01'
# Declared candidate boundaries for the leakage-safe split attempt, fixed
# before running: one every ten minutes across the retained window.
SPLIT_BOUNDARIES = ('2026-09-08T00:50:00+00:00', '2026-09-08T01:00:00+00:00',
                    '2026-09-08T01:10:00+00:00', '2026-09-08T01:20:00+00:00',
                    '2026-09-08T01:30:00+00:00', '2026-09-08T01:40:00+00:00',
                    '2026-09-08T01:50:00+00:00')
PREFERENCE_RANKS = {'builtin-nano-rules': 0, 'semantic-classifier-service': 1,
                    'generative-micro': 2, 'generative-macro': 3}


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, 'rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''):
            digest.update(block)
    return digest.hexdigest()


def load_json(path):
    with open(path, encoding='utf-8') as handle:
        return json.load(handle)


def load_spool(path):
    inputs, comparisons = [], []
    with open(path, encoding='utf-8') as handle:
        for line in handle:
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if record.get('event_type') == 'input':
                inputs.append(record)
            elif record.get('event_type') == 'comparison':
                comparisons.append(record)
    return inputs, comparisons


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int((len(ordered) - 1) * fraction))]


def latency_measurements(comparisons):
    semantic, by_model = [], {}
    for comparison in comparisons:
        semantic_backend = comparison.get('semantic') or {}
        if isinstance(semantic_backend.get('latency_ms'), (int, float)):
            semantic.append(float(semantic_backend['latency_ms']))
        generative = comparison.get('generative') or {}
        model = generative.get('model_revision')
        if model and isinstance(generative.get('latency_ms'), (int, float)):
            by_model.setdefault(model, []).append(float(generative['latency_ms']))
    measured = {'semantic': {'count': len(semantic),
                             'p50_ms': percentile(semantic, 0.5),
                             'p95_ms': percentile(semantic, 0.95)}}
    for model, values in sorted(by_model.items()):
        measured['generative:' + model] = {'count': len(values),
                                           'p50_ms': percentile(values, 0.5),
                                           'p95_ms': percentile(values, 0.95)}
    return measured


def sustained_rates(inputs, comparisons):
    times = [record['timestamp'] for record in inputs if record.get('timestamp')]
    if len(times) < 2:
        return {}
    span_seconds = (cr._parse_time(max(times)) - cr._parse_time(min(times))).total_seconds()
    if span_seconds <= 0:
        return {}
    cmp_times = [record['timestamp'] for record in comparisons if record.get('timestamp')]
    return {'window_seconds': span_seconds, 'inputs_per_second': round(len(inputs) / span_seconds, 3),
            'classifications_per_second': round(len(cmp_times) / span_seconds, 3)}


def sampling_snapshot(stats_path):
    inner = (load_json(stats_path).get('stats') or {})
    return {'shadow_sample_rate': inner.get('shadow_sample_rate'),
            'shadow_checks': inner.get('shadow_checks'),
            'shadow_demotions': inner.get('shadow_demotions'),
            'shadow_disagreement_rate': inner.get('shadow_disagreement_rate'),
            'shadow_status': inner.get('shadow_status'),
            'note': 'aggregate counters only; per-signal shadow outcomes are not retained'}


def build_instance_rows(raw_dir):
    rows = []
    for instance in SPOOL_INSTANCES:
        state = load_json(os.path.join(raw_dir, f'{instance}.json'))
        inputs, comparisons = load_spool(os.path.join(raw_dir, f'classifier-evidence-{instance.split("-")[1]}.jsonl'))
        rows.append({'instance': instance, 'generation': GENERATION,
                     'quarantined_types': state.get('quarantined_types') or {},
                     'sampling': sampling_snapshot(os.path.join(raw_dir, f'stats-{instance}.json')),
                     'inputs': inputs, 'comparisons': comparisons})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw_dir')
    parser.add_argument('output_dir')
    parser.add_argument('--frozen-at', required=True)
    parser.add_argument('--captured-at', required=True)
    parser.add_argument('--label', required=True)
    args = parser.parse_args()
    raw_dir, output_dir = args.raw_dir, args.output_dir
    os.makedirs(output_dir, exist_ok=True)

    def write_json(name, payload):
        cr.scan_object_values(payload)
        text = json.dumps(payload, sort_keys=True, indent=1, default=str) + '\n'
        with open(os.path.join(output_dir, name), 'w', encoding='utf-8') as handle:
            handle.write(text)

    # 1. Corpus construction over the frozen spools.
    instance_rows = build_instance_rows(raw_dir)
    corpus = cr.build_corpus(instance_rows)
    cases = sorted(corpus['cases'],
                   key=lambda case: (case['lineage']['classification_time'],
                                     case['lineage']['signal_id'],
                                     case['lineage']['instance']))
    corpus_lines = ''.join(json.dumps(case, sort_keys=True, separators=(',', ':'),
                                      default=str) + '\n' for case in cases)
    corpus_bytes = corpus_lines.encode('utf-8')
    for case in cases:
        cr.scan_object_values(case)
    with open(os.path.join(output_dir, 'corpus.jsonl.gz'), 'wb') as handle:
        handle.write(gzip.compress(corpus_bytes, compresslevel=9, mtime=0))
    corpus_manifest = {'case_count': len(cases),
                       'uncompressed_sha256': hashlib.sha256(corpus_bytes).hexdigest(),
                       'uncompressed_bytes': len(corpus_bytes),
                       'line_format': 'one JSON case per line, sort_keys, compact separators',
                       'ordering': 'classification_time, signal_id, instance'}
    write_json('corpus-manifest.json', corpus_manifest)

    stats = dict(corpus['stats'])
    stats['rejection_count'] = len(corpus['rejections'])
    stats['rejection_reasons'] = dict(Counter(row.get('reason') for row in corpus['rejections']))
    stats['sample_cases'] = {stratum: next((case for case in cases if case['stratum'] == stratum), None)
                             for stratum in cr.STRATA}
    write_json('corpus-stats.json', stats)

    # 2. Leakage-safe split attempt against the declared candidate boundaries.
    split_attempts = []
    for boundary in SPLIT_BOUNDARIES:
        try:
            split = cr.split_cohorts(cases, boundary)
            split_attempts.append({'boundary': boundary, 'result': 'split',
                                   'development': len(split['development']),
                                   'fresh': len(split['fresh'])})
        except ValueError as exc:
            split_attempts.append({'boundary': boundary, 'result': 'refused', 'error': str(exc)})
    write_json('split-attempts.json', {'boundaries': list(SPLIT_BOUNDARIES),
                                       'attempts': split_attempts,
                                       'corpus_retained_undivided': all(a['result'] == 'refused'
                                                                        for a in split_attempts)})

    # 3. Measurements and capability records.
    records, evidence = [], {'version': cr.VERSION, 'frozen_at': args.frozen_at,
                             'thresholds': {'min_dual_per_type': cr.MIN_DUAL_PER_TYPE,
                                            'pass_rate': cr.PASS_RATE},
                             'instances': {}, 'live_stats_context': {}, 'notes': []}
    for rows in instance_rows:
        instance = rows['instance']
        state = load_json(os.path.join(raw_dir, f'{instance}.json'))
        comparisons = rows['comparisons']
        type_volumes = cr.measure_type_volumes(comparisons)
        latencies = latency_measurements(comparisons)
        rates = sustained_rates(rows['inputs'], comparisons)
        max_message = max((len((record.get('signal', {}).get('content') or {}).get('message') or '')
                           for record in rows['inputs']), default=0)
        window_start = min((record['timestamp'] for record in rows['inputs'] if record.get('timestamp')),
                           default=None)
        evidence['instances'][instance] = {
            'generation': GENERATION,
            'window_start': window_start,
            'input_events': len(rows['inputs']),
            'comparison_events': len(comparisons),
            'type_volumes': type_volumes,
            'latencies': latencies,
            'sustained_rates': rates,
            'max_payload_message_chars': max_message,
            'quarantined_types': sorted((state.get('quarantined_types') or {}).keys()),
            'state_version': state.get('version'),
            'known_patterns': len(state.get('known_patterns') or []),
            'candidate_agents': len(state.get('candidate_agents') or []),
            'activated_agents': len(state.get('activated_agents') or {})}
        inner = (load_json(os.path.join(raw_dir, f'stats-{instance}.json')).get('stats') or {})
        evidence['live_stats_context'][instance] = {
            'note': 'current generation (pod restart 2026-10-13/14), not the frozen spool window',
            'started_at': inner.get('started_at'), 'last_updated': inner.get('last_updated'),
            'signals_processed': inner.get('signals_processed'),
            'llm_classified': inner.get('llm_classified'),
            'compression_ratio': inner.get('compression_ratio'),
            'classifier': inner.get('classifier'),
            'shadow': {key: inner.get(key) for key in
                       ('shadow_checks', 'shadow_demotions', 'shadow_disagreement_rate',
                        'shadow_sample_rate', 'shadow_status')}}

        def add_record(record_id, profile_id, profile_config, task_kind, rubric_revision,
                       quality_volumes, load_points):
            records.append(cr.build_capability_record(
                record_id=record_id, profile_id=profile_id, profile_config=profile_config,
                task_kind=task_kind, rubric_revision=rubric_revision, environment=ENVIRONMENT,
                sensitivities=['private'], input_unit='items',
                observed_at=window_start or args.frozen_at, expires_at=args.frozen_at,
                quality_evidence={'type_volumes': quality_volumes},
                load_points=load_points,
                preference_rank=PREFERENCE_RANKS[profile_config['path']]))

        semantic_identity = next((comparison.get('semantic') or {} for comparison in comparisons
                                  if isinstance(comparison.get('semantic'), dict)
                                  and comparison['semantic'].get('taxonomy_revision')), {})
        generative_identity = next((comparison.get('generative') or {} for comparison in comparisons
                                    if isinstance(comparison.get('generative'), dict)
                                    and comparison['generative'].get('prompt_revision')), {})
        prompt_revision = generative_identity.get('prompt_revision') or 'unattributed'
        taxonomy_revision = semantic_identity.get('taxonomy_revision') or 'unattributed'
        semantic_p95 = latencies.get('semantic', {}).get('p95_ms')
        add_record(f'rec-{instance}-builtin-nano-rules-v1', f'{instance}:builtin-nano-rules',
                   {'path': 'builtin-nano-rules', 'instance': instance,
                    'state_version': state.get('version'),
                    'activated_agents': sorted((state.get('activated_agents') or {}).keys()),
                    'candidate_agents_sha256': cr.digest(state.get('candidate_agents') or []),
                    'known_patterns_sha256': cr.digest(state.get('known_patterns') or [])},
                   'signal-classification', f'nano-agents-state-v{state.get("version")}', {}, [])
        add_record(f'rec-{instance}-semantic-classifier-v1', f'{instance}:semantic-classifier-service',
                   {'path': 'semantic-classifier-service', 'instance': instance,
                    'classifier_id': semantic_identity.get('classifier_id'),
                    'model_revision': semantic_identity.get('model_revision'),
                    'taxonomy_revision': taxonomy_revision,
                    'serializer_revision': comparisons[0].get('serializer_revision')
                    if comparisons else 'unattributed'},
                   'signal-classification', taxonomy_revision, type_volumes,
                   [{'concurrency': 1, 'input_size_max': 1,
                     'response_p95_ms': int(round(semantic_p95))}] if semantic_p95 else [])
        for model, tier in (('granite-2b-cpu', 'generative-micro'),
                            ('granite-3-2-8b-instruct', 'generative-macro')):
            model_p95 = latencies.get('generative:' + model, {}).get('p95_ms')
            add_record(f'rec-{instance}-{tier.replace("generative-", "")}-v1',
                       f'{instance}:{tier}:{model}',
                       {'path': tier, 'instance': instance, 'model': model,
                        'prompt_revision': prompt_revision,
                        'severity_routing': 'high/critical' if tier == 'generative-macro'
                        else 'medium-and-below'},
                       'signal-classification', prompt_revision, {},
                       [{'concurrency': 1, 'input_size_max': 1,
                         'response_p95_ms': int(round(model_p95))}] if model_p95 else [])
        for signal_type in sorted(type_volumes):
            add_record(f'rec-{instance}-semantic-{signal_type}-v1',
                       f'{instance}:semantic-classifier-service:{signal_type}',
                       {'path': 'semantic-classifier-service', 'instance': instance,
                        'classifier_id': semantic_identity.get('classifier_id'),
                        'model_revision': semantic_identity.get('model_revision'),
                        'taxonomy_revision': taxonomy_revision,
                        'signal_type_scope': signal_type},
                       f'signal-classification/{signal_type}', taxonomy_revision,
                       {signal_type: type_volumes[signal_type]},
                       [{'concurrency': 1, 'input_size_max': 1,
                         'response_p95_ms': int(round(semantic_p95))}] if semantic_p95 else [])
    problems = cr.verify_record_set(records)
    if problems:
        raise SystemExit('Capability record set refused: ' + '; '.join(problems))
    write_json('capability-records.json', {'record_count': len(records), 'records': records,
                                           'contract_problems': problems})
    evidence['notes'].extend([
        'The builtin rule path has no per-signal shadow-verified records: the 5% suppression '
        'shadow sample retains aggregates only, so its records stay quality=unknown with no '
        'measured load point.',
        'The micro and macro generative models are the uncompressed reference side of the dual '
        'comparison; pair agreement is circular evidence for them, so their records stay '
        'quality=unknown with measured latency load points only.',
        'Records carry a real-evidence origin the consumer draft contract refuses by design; '
        'admission requires the consumer-side contract bump declared in its roadmap.',
        'expires_at is the construction freeze time: the records are historical measurements '
        'and are not current qualification for any later selection.'])
    write_json('record-evidence.json', evidence)

    # 4. Retention ground truth summary (formation/eviction history).
    retention = {'version': cr.VERSION, 'instances': {}}
    for instance in ('cascade-aap', 'cascade-k8s', 'cascade-knowledge', 'cascade-memory'):
        state = load_json(os.path.join(raw_dir, f'{instance}.json'))
        archive = state.get('memory_archive') or {}
        memories = archive.get('memories') or []
        classifications = Counter(memory.get('classification') for memory in memories)
        capacity = archive.get('capacity_rejections') or {}
        rejection_times = sorted(value for value in capacity.values() if isinstance(value, str))
        retention['instances'][instance] = {
            'live_memories': len(memories),
            'formed_total': (archive.get('stats') or {}).get('formed_total'),
            'evictions_total': (archive.get('stats') or {}).get('evictions_total'),
            'max_capacity': (archive.get('stats') or {}).get('max_capacity'),
            'rejection_set_size': len(archive.get('rejection_set') or []),
            'capacity_rejections': len(capacity),
            'capacity_rejection_window': [rejection_times[0], rejection_times[-1]]
            if rejection_times else None,
            'live_classifications': dict(sorted(classifications.items())),
            'memory_archive_sha256': cr.digest(archive)}
    digest_records = load_json(os.path.join(raw_dir, 'memory-digest.json'))
    retention['memory_digest'] = {'record_count': len(digest_records),
                                  'classifications': dict(sorted(Counter(
                                      record.get('classification') for record in digest_records
                                  ).items())),
                                  'memory_digest_sha256': cr.digest(digest_records)}
    write_json('retention-summary.json', retention)

    # 5. Anchor freeze: current proposals, supporting reports, accumulated pattern set.
    proposals, reports = [], []
    for instance, slug in (('cascade-aap', 'aap'), ('cascade-k8s', 'k8s')):
        proposal_path = os.path.join(raw_dir, f'anchor-{slug}-proposal.json')
        if os.path.exists(proposal_path):
            proposals.append({'instance': instance,
                              'file': f'{instance}-proposed-latest.json',
                              'content': load_json(proposal_path)})
        report_path = os.path.join(raw_dir, f'anchor-{slug}-report.json')
        if os.path.exists(report_path):
            reports.append({'instance': instance,
                            'file': f'{instance}-report-latest.json',
                            'content': load_json(report_path)})
        matching_path = os.path.join(raw_dir, f'anchor-{slug}-proposal-report.json')
        if os.path.exists(matching_path):
            reports.append({'instance': instance,
                            'file': f'{instance}-report-proposal-run.json',
                            'content': load_json(matching_path)})
    pattern_sets = {instance: load_json(os.path.join(raw_dir, f'{instance}.json'))
                    .get('known_patterns') or []
                    for instance in ('cascade-aap', 'cascade-k8s', 'cascade-knowledge')}
    source_digests = {}
    for name in sorted(os.listdir(raw_dir)):
        path = os.path.join(raw_dir, name)
        if os.path.isfile(path):
            source_digests[name] = sha256_file(path)
    anchor_freeze = cr.build_anchor_freeze(
        proposals, reports, pattern_sets,
        {'captured_at': args.captured_at, 'source_digests': source_digests,
         'quarantined_types': {instance: load_json(os.path.join(raw_dir, f'{instance}.json'))
                               .get('quarantined_types') or {}
                               for instance in ('cascade-aap', 'cascade-k8s')}})
    write_json('anchor-freeze.json', anchor_freeze)
    write_json('source-freeze.json', {'captured_at': args.captured_at,
                                      'frozen_at': args.frozen_at,
                                      'source_digests': source_digests,
                                      'extraction_module_sha256': sha256_file(
                                          os.path.join(os.path.dirname(os.path.dirname(
                                              os.path.abspath(__file__))), 'cascade_reference_v1.py'))})

    # 6. Run record with artifact digests.
    artifacts = {}
    for name in ('corpus.jsonl.gz', 'corpus-manifest.json', 'corpus-stats.json',
                 'split-attempts.json', 'capability-records.json', 'record-evidence.json',
                 'retention-summary.json', 'anchor-freeze.json', 'source-freeze.json'):
        artifacts[name] = sha256_file(os.path.join(output_dir, name))
    write_json('construction-run.json', {'label': args.label, 'frozen_at': args.frozen_at,
                                         'captured_at': args.captured_at,
                                         'module_version': cr.VERSION,
                                         'artifact_sha256': artifacts})
    print(json.dumps({'label': args.label, 'cases': len(cases),
                      'strata': stats['strata'], 'records': len(records),
                      'split_refusals': sum(1 for a in split_attempts if a['result'] == 'refused'),
                      'artifacts': sorted(artifacts)}, sort_keys=True, indent=1))


if __name__ == '__main__':
    main()
