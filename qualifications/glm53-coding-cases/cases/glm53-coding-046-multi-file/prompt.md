The repository contains `models.py` and `store.py` from the membership
service, and their shared test suite in `test_userstore.py`.

The service needs to rebuild users from saved JSON, and the two modules
must change together: add a `User.from_dict(data)` classmethod to
`models.py` that accepts exactly the `to_dict` fields (rejecting missing
or unknown fields with `ValueError`), and add `UserStore.load(path)` to
`store.py` that reads the saved JSON and rebuilds each user through
`User.from_dict` — the load path must go through `from_dict`, not
construct users directly. Both changes are required for the suite to
pass. Do not modify `test_userstore.py` or any other file. Run
`python3 -m pytest -q` to verify.
