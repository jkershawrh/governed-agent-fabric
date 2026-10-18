"""Player leaderboard for the arcade."""


class Leaderboard:
    def __init__(self):
        self._scores = []

    def add_score(self, player, score):
        self._scores.append((score, player))
        return len(self._scores)

    def top_k(self, k):
        """Return the k highest (player, score) pairs, best first.

        Ties are broken by player name in ascending order.
        """
        ranked = sorted(self._scores, key=lambda pair: (-pair[0], pair[1]))
        return [(player, score) for score, player in ranked[:k]]
