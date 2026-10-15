"""Source/hash capacity only; never select or expose a case window."""
from collections import Counter
import hashlib
from itertools import combinations
import json


def pools_for(rows, excluded_hashes, groups):
    owners={}
    for group,source,excerpt_hash in rows:
        if excerpt_hash not in excluded_hashes:
            owners[excerpt_hash]=min(source,owners.get(excerpt_hash,source))
    return {group:{source for current,source,excerpt_hash in rows
                   if current==group and excerpt_hash not in excluded_hashes
                   and owners[excerpt_hash]==source} for group in groups}


def capacity(pools, per_group):
    if not pools or type(per_group) is not int or per_group<=0:
        raise ValueError('Nonempty groups and a positive integer demand are required')
    groups=sorted(pools)
    slots=[(group,index) for group in groups for index in range(per_group)]
    matched={}
    def augment(slot,seen):
        for source in sorted(pools[slot[0]]):
            if source in seen:continue
            seen.add(source)
            if source not in matched or augment(matched[source],seen):
                matched[source]=slot
                return True
        return False
    for slot in slots:augment(slot,set())
    assert len(set(matched.values()))==len(matched)
    assert all(source in pools[slot[0]] for source,slot in matched.items())
    assigned_by_group=Counter(slot[0] for slot in matched.values())
    assert all(assigned_by_group[group]<=per_group for group in groups)
    checks=[]
    for size in range(1,len(groups)+1):
        for subset in combinations(groups,size):
            available=len(set().union(*(pools[group] for group in subset)))
            required=per_group*size
            checks.append({'groups':list(subset),'available_sources':available,
                           'required_sources':required,'slack':available-required,'passed':available>=required})
    # Bind the temporary metadata witness without retaining source assignments.
    witness=json.dumps(sorted(matched.items()),sort_keys=True,separators=(',',':')).encode()
    return {'assigned':len(matched),'required':len(slots),'subset_checks':checks,
            'assigned_by_group':{group:assigned_by_group[group] for group in groups},
            'temporary_assignment_sha256':hashlib.sha256(witness).hexdigest()}
