import unittest
from capacity import pools_for, capacity


class CapacityTests(unittest.TestCase):
    def test_a_source_cannot_fill_two_group_slots(self):
        result=capacity({'a':{'shared'},'b':{'shared'}},1)
        self.assertEqual(1,result['assigned']);self.assertEqual(2,result['required'])

    def test_individual_counts_can_hide_combined_shortage(self):
        result=capacity({'a':{'s1','s2'},'b':{'s1','s2'},'c':{'s1','s2'}},1)
        self.assertEqual(2,result['assigned']);self.assertFalse(all(row['passed'] for row in result['subset_checks']))

    def test_augmenting_paths_can_reassign_a_flexible_slot(self):
        self.assertEqual(2,capacity({'a_flexible':{'s1','s2'},'b_scarce':{'s1'}},1)['assigned'])

    def test_prior_excerpt_hash_is_excluded_in_every_group(self):
        rows=[('a','s1','old'),('b','s2','old'),('a','s3','new')]
        self.assertEqual({'a':{'s3'},'b':set()},pools_for(rows,{'old'},['a','b']))

    def test_duplicate_hash_has_one_global_source_owner(self):
        rows=[('a','s2','duplicate'),('b','s1','duplicate'),('a','s3','different')]
        self.assertEqual({'a':{'s3'},'b':{'s1'}},pools_for(rows,set(),['a','b']))

    def test_one_owner_can_represent_multiple_groups_but_only_one_slot(self):
        rows=[('a','s1','same'),('b','s1','same')]
        result=capacity(pools_for(rows,set(),['a','b']),1);self.assertEqual(1,result['assigned'])

    def test_all_nonempty_subsets_are_checked(self):
        result=capacity({str(i):{str(i)} for i in range(4)},1)
        self.assertEqual(15,len(result['subset_checks']));self.assertTrue(all(row['passed'] for row in result['subset_checks']))

    def test_empty_group_prevents_complete_assignment(self):
        result=capacity({'a':set(),'b':{'s1','s2'}},1)
        self.assertEqual(1,result['assigned']);self.assertTrue(any(not row['passed'] for row in result['subset_checks']))

    def test_input_order_does_not_change_report(self):
        a={'g1':{'b','a'},'g2':{'a'}};b={'g2':{'a'},'g1':{'a','b'}}
        self.assertEqual(capacity(a,1),capacity(b,1))

    def test_matching_agrees_with_exhaustive_small_graph_assignments(self):
        from itertools import product
        groups=['a','b','c'];sources=['s1','s2','s3'];checked=0
        for bits in product((False,True),repeat=9):
            pools={group:{source for j,source in enumerate(sources) if bits[3*i+j]} for i,group in enumerate(groups)}
            for demand in (1,2):
                best=0
                for assignment in product((None,)+tuple(groups),repeat=3):
                    if any(group is not None and sources[i] not in pools[group] for i,group in enumerate(assignment)):continue
                    if any(assignment.count(group)>demand for group in groups):continue
                    best=max(best,sum(group is not None for group in assignment))
                self.assertEqual(best,capacity(pools,demand)['assigned']);checked+=1
        self.assertEqual(1024,checked)


if __name__=='__main__':unittest.main()
