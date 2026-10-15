import copy
import hashlib
import itertools
import unittest

import source_disjoint_sampling_v1 as sampling


def h(value):
    return hashlib.sha256(value.encode()).hexdigest()


def row(group, source, suffix=''):
    return {'identity': group + '/' + source + suffix, 'group': group,
            'source': source, 'excerpt_sha256': h(source + suffix)}


def flatten(result):
    return [r for cohort in sampling.COHORTS for r in result['cohorts'][cohort]]


class SourceDisjointSamplingTests(unittest.TestCase):
    def select(self, rows, groups=('a', 'b'), **kwargs):
        options = dict(per_group=1, seed='synthetic-component-v1')
        options.update(kwargs)
        return sampling.select(rows, groups, **options)

    def test_full_eighty_slots_balanced_with_global_source_and_hash_uniqueness(self):
        groups = ('law-positive', 'law-negative', 'renewal-positive', 'renewal-negative')
        rows = [row(group, 'source-%03d' % i) for group in groups for i in range(100)]
        result = self.select(rows, groups, per_group=10)
        all_rows = flatten(result)
        self.assertEqual(80, result['planned_cases'])
        self.assertEqual(80, len(all_rows))
        self.assertEqual(80, len({r['source'] for r in all_rows}))
        self.assertEqual(80, len({r['excerpt_sha256'] for r in all_rows}))
        for selected in result['cohorts'].values():
            self.assertEqual({g: 10 for g in groups}, {g: sum(r['group'] == g for r in selected) for g in groups})
        self.assertEqual(0, result['model_calls'])
        self.assertIs(False, result['authorizes_execution'])

    def test_reassigns_common_sources_to_preserve_scarce_group(self):
        rows = [row('a', s) for s in 'abcd'] + [row('b', s) for s in 'ab']
        result = self.select(rows)
        self.assertEqual({'c', 'd'}, {r['source'] for r in flatten(result) if r['group'] == 'a'})
        self.assertEqual({'a', 'b'}, {r['source'] for r in flatten(result) if r['group'] == 'b'})

    def test_union_shortage_refused_despite_individual_group_counts(self):
        rows = [row(g, s) for g in ('a', 'b') for s in 'abc']
        with self.assertRaisesRegex(ValueError, 'capacity'):
            self.select(rows)

    def test_duplicate_excerpt_has_one_global_source_owner(self):
        rows = [row('a', 'a'), row('a', 'b')]
        rows[1]['excerpt_sha256'] = rows[0]['excerpt_sha256']
        with self.assertRaisesRegex(ValueError, 'capacity'):
            self.select(rows, ('a',))

    def test_excluded_sources_and_hashes_removed_before_ownership(self):
        rows = [row('a', s) for s in 'abcde']
        rows[1]['excerpt_sha256'] = rows[0]['excerpt_sha256']
        result = self.select(rows, ('a',), excluded_sources=('a', 'e'), excluded_hashes=(h('c'),))
        self.assertEqual({'b', 'd'}, {r['source'] for r in flatten(result)})

    def test_reordering_all_inputs_does_not_change_result(self):
        rows = [row(g, s, suffix) for g in ('a', 'b') for s in 'abcdefgh' for suffix in ('x', 'y')]
        one = self.select(rows, excluded_sources=('z', 'y'), excluded_hashes=(h('x'), h('y')))
        two = self.select(list(reversed(rows)), ('b', 'a'), excluded_sources=('y', 'z'), excluded_hashes=(h('y'), h('x')))
        self.assertEqual(one, two)

    def test_input_not_mutated_or_aliased(self):
        rows = [row('a', s) for s in 'abc']
        before = copy.deepcopy(rows)
        result = self.select(rows, ('a',))
        flatten(result)[0]['source'] = 'changed'
        self.assertEqual(before, rows)

    def test_parameters_are_strict(self):
        rows = [row('a', s) for s in 'abc']
        for value in (True, 0, -1, 1.5, 101):
            with self.subTest(demand=value), self.assertRaises(ValueError):
                self.select(rows, ('a',), per_group=value)
        for value in ('', 'x' * 129, 1, None):
            with self.subTest(seed=value), self.assertRaises(ValueError):
                self.select(rows, ('a',), seed=value)
        for groups in ((), ('a', 'a'), ('a', ''), 'a'):
            with self.subTest(groups=groups), self.assertRaises(ValueError):
                self.select(rows, groups)

    def test_metadata_contract_and_identity_collisions_refused(self):
        rows = [row('a', s) for s in 'abc']
        variants = []
        for key, value in (('identity', ''), ('group', 'unknown'), ('source', 1),
                           ('excerpt_sha256', 'invalid'), ('excerpt', 'text must not enter metadata')):
            changed = copy.deepcopy(rows)
            changed[0][key] = value
            variants.append(changed)
        variants.append(rows + [copy.deepcopy(rows[0])])
        variants.append([None])
        for values in variants:
            with self.subTest(values=values), self.assertRaises(ValueError):
                self.select(values, ('a',))

    def test_missing_group_refused_and_exclusion_types_checked(self):
        rows = [row('a', s) for s in 'abcde']
        with self.assertRaisesRegex(ValueError, 'capacity'):
            self.select(rows)
        for options in ({'excluded_sources': 'abc'}, {'excluded_sources': (None,)},
                        {'excluded_hashes': ('invalid',)}, {'excluded_hashes': h('a')}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                self.select(rows, ('a',), **options)

    def test_seed_changes_unconstrained_selection(self):
        rows = [row('a', 'source-%03d' % i) for i in range(100)]
        one = self.select(rows, ('a',), seed='seed-one')
        two = self.select(rows, ('a',), seed='seed-two')
        self.assertNotEqual(one['cohorts'], two['cohorts'])

    def test_metadata_and_selection_bindings_are_complete(self):
        rows = [row('a', s) for s in 'abc']
        one = self.select(rows, ('a',))
        changed = rows + [row('a', 'd')]
        two = self.select(changed, ('a',))
        self.assertNotEqual(one['input_sha256'], two['input_sha256'])
        self.assertEqual(sampling.digest(one['cohorts']), one['selection_sha256'])
        self.assertEqual(sampling.digest([]), one['excluded_sources_sha256'])
        self.assertEqual(sampling.digest([]), one['excluded_hashes_sha256'])

    def test_all_two_group_four_source_graphs_match_independent_brute_force(self):
        edges = [(g, s) for g in ('a', 'b') for s in 'abcd']
        for mask in range(1 << len(edges)):
            included = [edge for i, edge in enumerate(edges) if mask & (1 << i)]
            pools = {g: {s for current, s in included if current == g} for g in ('a', 'b')}
            possible = any(set(left).isdisjoint(right)
                           for left in itertools.combinations(pools['a'], 2)
                           for right in itertools.combinations(pools['b'], 2))
            rows = [row(g, s) for g, s in included]
            try:
                result = self.select(rows)
            except ValueError:
                actual = False
            else:
                chosen = flatten(result)
                self.assertEqual(4, len(chosen))
                self.assertEqual(4, len({r['source'] for r in chosen}))
                actual = True
            self.assertEqual(possible, actual, 'graph mask %s' % mask)


if __name__ == '__main__':
    unittest.main()
