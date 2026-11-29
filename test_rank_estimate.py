import unittest
from rank_estimate import estimate


class RankEstimateTests(unittest.TestCase):
    def test_first_and_competition_ties(self):
        board = {'updated_at': 'today', 'entries': [
            {'nickname': 'other', 'user_id': 'aaaa', 'score': 50},
            {'nickname': 'other2', 'user_id': 'bbbb', 'score': 40}]}
        self.assertEqual(estimate(board, 40, 'me', 'cccc1234')['rank'], 2)
        self.assertEqual(estimate(board, 60, 'me', 'cccc1234')['rank'], 1)

    def test_existing_person_retains_best(self):
        board = {'entries': [{'nickname': 'me', 'user_id': 'aaaa', 'score': 55},
                             {'nickname': 'other', 'user_id': 'bbbb', 'score': 50}]}
        result = estimate(board, 40, 'me', 'aaaa1234')
        self.assertEqual((result['rank'], result['count'], result['score']), (1, 2, 55))

    def test_negative_score_and_invalid_data(self):
        self.assertEqual(estimate({'entries': []}, -42, 'me', 'aaaa1234')['rank'], 1)
        with self.assertRaises(ValueError): estimate({'entries': []}, float('nan'), 'me', 'aaaa')
        with self.assertRaises(ValueError): estimate({}, 1, 'me', 'aaaa')


if __name__ == '__main__':
    unittest.main()

