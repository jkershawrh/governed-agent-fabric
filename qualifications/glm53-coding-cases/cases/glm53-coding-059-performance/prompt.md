The repository contains `leaderboard.py`, the leaderboard behind the
arcade, and its test suite in `test_leaderboard.py`.

Rankings are correct but too slow: the suite's timing test fails because
`top_k` re-sorts the entire score list on every call, and the arcade
refreshes the top list hundreds of times against tens of thousands of
scores.

Make `top_k` fast — the timing test requires 400 calls against 50,000
scores to finish well inside its budget — while keeping the ranking
contract exactly as pinned, including scores added after an earlier
ranking. Do not modify `test_leaderboard.py` or any other file. Run
`python3 -m pytest -q` to verify.
