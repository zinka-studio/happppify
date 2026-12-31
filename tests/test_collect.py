import os
import types
import unittest
from unittest import mock

from happppify import cli, config, posts

ARGS = types.SimpleNamespace(dry_run=False, limit=None)
KEYS = {"META_GRAPH_TOKEN": "t", "META_IG_USER_ID": "1", "APIFY_API_TOKEN": "a"}


def post(author):
    return posts.from_apify({"ownerUsername": author, "likesCount": 5})


class CollectTests(unittest.TestCase):
    def run_collect(self, settings, env=KEYS):
        src = config.parse_sources("[accounts]\none\ntwo\n[settings]\n" + settings)
        with mock.patch.dict(os.environ, env, clear=True), \
             mock.patch("happppify.meta.scan", return_value=([post("one")], ["two"], [])) as m, \
             mock.patch("happppify.apify.scan_accounts", return_value=[post("two")]) as a:
            found, notes = cli.collect(src, ARGS)
        return found, notes, m, a

    def test_auto_sends_only_unreadable_accounts_to_apify(self):
        found, _, _, a = self.run_collect("source: auto")
        self.assertEqual(a.call_args[0][1], ["two"])
        self.assertEqual(len(found), 2)

    def test_official_never_calls_apify(self):
        _, notes, _, a = self.run_collect("source: official")
        a.assert_not_called()
        self.assertTrue(any("two" in n for n in notes))

    def test_apify_never_calls_meta(self):
        _, _, m, a = self.run_collect("source: apify")
        m.assert_not_called()
        self.assertEqual(a.call_args[0][1], ["one", "two"])

    def test_budget_blocks_the_paid_run(self):
        _, notes, _, a = self.run_collect("source: apify\nbudget_usd: 0.001")
        a.assert_not_called()
        self.assertTrue(any("budget" in n for n in notes))

    def test_no_keys_stops_with_a_message(self):
        with self.assertRaises(SystemExit):
            self.run_collect("source: auto", env={})


if __name__ == "__main__":
    unittest.main()
