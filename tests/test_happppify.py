import unittest

from happppify import config, posts, report


class ParseTests(unittest.TestCase):
    def test_sources(self):
        s = config.parse_sources("[accounts]\n@One # note\ntwo\n[hashtags]\n#Tag\n[settings]\nsource: official\nbudget_usd: 0\ntop_n: 3\n")
        self.assertEqual(s.accounts, ["one", "two"])
        self.assertEqual(s.hashtags, ["tag"])
        self.assertEqual((s.settings.source, s.settings.budget_usd, s.settings.top_n), ("official", 0.0, 3))

    def test_comment_word(self):
        p = posts.from_apify({"ownerUsername": "a", "caption": "comment GUIDE and I send it", "likesCount": 1})
        self.assertEqual(p.comment_word, "GUIDE")
        p = posts.from_apify({"ownerUsername": "a", "caption": "תגיבו מדריך ואשלח", "likesCount": 1})
        self.assertEqual(p.comment_word, "מדריך")

    def test_apify_skips_non_posts_and_hidden_likes(self):
        self.assertIsNone(posts.from_apify({"error": "x"}))
        self.assertEqual(posts.from_apify({"ownerUsername": "a", "likesCount": -1}).likes, 0)

    def test_rank_uses_author_median(self):
        mk = lambda a, likes: posts.from_apify({"ownerUsername": a, "likesCount": likes, "commentsCount": 0})
        top = report.rank([mk("a", 10), mk("a", 10), mk("a", 100), mk("b", 50), mk("b", 55)], 2)
        self.assertEqual((top[0].author, top[0].outlier), ("a", 10.0))


if __name__ == "__main__":
    unittest.main()
