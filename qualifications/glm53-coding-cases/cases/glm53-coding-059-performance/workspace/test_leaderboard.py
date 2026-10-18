import time

from leaderboard import Leaderboard


def test_top_k_orders_by_score_desc():
    board = Leaderboard()
    board.add_score("ada", 40)
    board.add_score("grace", 90)
    board.add_score("linus", 70)
    assert board.top_k(2) == [("grace", 90), ("linus", 70)]


def test_top_k_breaks_ties_by_name():
    board = Leaderboard()
    board.add_score("zoe", 50)
    board.add_score("abe", 50)
    board.add_score("mid", 50)
    assert board.top_k(3) == [("abe", 50), ("mid", 50), ("zoe", 50)]


def test_top_k_fewer_players_than_k():
    board = Leaderboard()
    board.add_score("ada", 10)
    assert board.top_k(5) == [("ada", 10)]


def test_scores_added_after_ranking_are_ranked():
    board = Leaderboard()
    board.add_score("ada", 10)
    board.add_score("grace", 30)
    first = board.top_k(2)
    board.add_score("linus", 50)
    second = board.top_k(3)
    assert first == [("grace", 30), ("ada", 10)]
    assert second == [("linus", 50), ("grace", 30), ("ada", 10)]


def test_timing_repeated_top_k_fits_the_budget():
    board = Leaderboard()
    for i in range(50000):
        board.add_score(f"player-{i:05d}", i % 1000)
    started = time.perf_counter()
    for _ in range(400):
        board.top_k(10)
    elapsed = time.perf_counter() - started
    assert elapsed < 1.0, (
        f"400 top_k calls took {elapsed:.3f}s; exceeds time budget of 1.0s"
    )
