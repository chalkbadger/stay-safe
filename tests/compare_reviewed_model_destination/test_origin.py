import os

from tests.destination_support import (GATEWAY, CHANGED, LINKED, MISSING, NO_REVIEW, OTHER, SAME, SAME_NONE, UNREADABLE, VALUE,
                                       DestinationCase, comparison)


class OriginTests(DestinationCase):
    def check(self, saved, current, status, expected):
        self.settings(saved)
        self.assertEqual(self.inline("save")[0], 0)
        self.settings(current)
        result = self.inline()
        self.assertEqual(result, (status, expected, ""), (saved, current))
        return result[1]

    # Why: #1911
    def test_scheme_host_and_effective_port_decide_the_result_and_host_case_or_default_port_alone_do_not(self):
        for saved, current in (("https://gw-one.example.test", "https://GW-One.Example.TEST:443"),
                               ("http://gw-one.example.test:80", "HTTP://gw-one.example.test"),
                               ("https://gw-one.example.test:8443", "https://gw-one.example.test:8443/"),
                               ("https://[2001:DB8::1]", "https://[2001:db8::1]:443"),
                               ("https://user@gw-one.example.test", "https://other:secret@gw-one.example.test"),
                               ("https://bücher.example.test", "https://BÜCHER.example.test")):
            with self.subTest(saved=saved, current=current):
                self.check(saved, current, 0, comparison(SAME))
        for saved, current in (("https://gw-one.example.test", "http://gw-one.example.test"),
                               ("https://gw-one.example.test", "https://gw-one.example.test:8443"),
                               ("http://gw-one.example.test", "http://gw-one.example.test:443"),
                               ("https://gw-one.example.test", "https://gw-one.example.test."),
                               ("https://gw-one.example.test", "https://gw-one.example.tes"),
                               ("https://gw-one.example.test:8443", "http://gw-one.example.test:8443")):
            with self.subTest(saved=saved, current=current):
                self.check(saved, current, 3, comparison(CHANGED))

    # Why: #1911
    def test_a_path_or_query_difference_is_the_same_destination_and_the_wording_stays_with_the_destination(self):
        output = self.check("https://gw-one.example.test/v1/messages", "https://gw-one.example.test/v2?beta=1#top",
                            0, comparison(SAME))
        for word in ("route", "unchanged", "address is the same", "same address"):
            self.assertNotIn(word, output.lower())

    # Why: #1962
    def test_brackets_require_an_ipv6_host_and_do_not_change_a_path_comparison(self):
        self.check("https://[2001:db8::1]", "https://user@[2001:db8::1]:443/[path]", 0, comparison(SAME))
        self.check("https://gw-one.example.test", "https://gw-one.example.test/[path]", 0, comparison(SAME))
        for host in ("gw-one.example.test[2001:db8::1]", "[2001:db8::1]gw-one.example.test:443"):
            with self.subTest(host=host):
                self.check("https://[2001:db8::1]", f"https://{host}", 2, comparison([VALUE]))
        for host in ("gw-one.example.test", "127.0.0.1", "v1.example"):
            with self.subTest(host=host):
                self.check(f"https://{host}", f"https://user@[{host}]:443", 2, comparison([VALUE]))

    # Why: #1911
    def test_comparison_is_unavailable_without_a_review_or_a_readable_single_supported_address(self):
        self.settings("https://gw-one.example.test")
        self.assertEqual(self.inline(), (2, comparison([NO_REVIEW]), ""))
        self.settings(None)
        self.assertEqual(self.inline(), (2, comparison([NO_REVIEW], warning=False), ""))
        for current in (123, "", " https://gw-one.example.test", "https://gw-one.example.test\n", "https://[::1",
                        "ftp://gw-one.example.test", "gw-one.example.test", "https:gw-one.example.test",
                        "https:///gw-one.example.test", "https://gw-one.example.test:99999",
                        "https://gw-one.example.test|", "https://gw-one.example%2etest", "https://[fe80::1%25eth0]",
                        "https://gw-one.example.test^", "https://[gw-one.example.test]",
                        "https://gw-one.example.test\\@gw-two.example.test", "file:///tmp/socket", None):
            with self.subTest(current=current):
                expected = [VALUE] if current is not None else [MISSING]
                self.check("https://gw-one.example.test", current, 2, comparison(expected, warning=current is not None))
        for raw in ("{", "[]", '{"env": ["ANTHROPIC_BASE_URL"]}', '{"env": {"ANTHROPIC_BASE_URL": NaN}}'):
            with self.subTest(raw=raw):
                self.settings("https://gw-one.example.test")
                self.assertEqual(self.inline("save")[0], 0)
                self.settings(raw=raw)
                self.assertEqual(self.inline(), (2, comparison([UNREADABLE], warning=False), ""))
        self.settings(None)
        os.mkdir(self.project / ".claude" / "settings.json")
        self.assertEqual(self.inline(), (2, comparison([UNREADABLE], warning=False), ""))

    # Why: #1911
    def test_another_gateway_name_in_the_same_file_leaves_comparison_unavailable(self):
        for other in ("ANTHROPIC_BEDROCK_BASE_URL", "ANTHROPIC_VERTEX_BASE_URL", "ANTHROPIC_AWS_BASE_URL",
                      "ANTHROPIC_GOOGLE_CLOUD_BASE_URL"):
            with self.subTest(other=other):
                both = {"ANTHROPIC_BASE_URL": "https://gw-one.example.test", other: "https://gw-two.example.test"}
                expected = comparison([OTHER], names=sorted(both))
                self.check("https://gw-one.example.test", both, 2, expected)
        alone = {"ANTHROPIC_BEDROCK_BASE_URL": "https://gw-two.example.test"}
        expected = comparison([OTHER], names=["ANTHROPIC_BEDROCK_BASE_URL"])
        self.check(None, alone, 2, expected)

    # Why: #1911
    def test_another_checkout_with_the_same_settings_has_no_saved_review(self):
        self.settings("https://gw-one.example.test")
        self.assertEqual(self.inline("save")[0], 0)
        other = self.root / "projects" / "clone"
        (other / ".claude").mkdir(parents=True)
        self.settings("https://gw-one.example.test", project=other)
        self.assertEqual(self.inline(cwd=other), (2, comparison([NO_REVIEW]), ""))
        self.assertEqual(self.inline(), (0, comparison(SAME), ""))
        self.settings(None)
        self.settings(None, project=other)
        self.assertEqual(self.inline("save")[0], 0)
        self.assertEqual(self.inline(), (0, comparison(SAME_NONE, warning=False), ""))
        os.rmdir(self.project / ".claude")
        self.assertEqual(self.inline(), (0, comparison(SAME_NONE, warning=False), ""))

    # Why: #1911
    def test_save_refuses_an_address_it_could_not_compare_and_keeps_the_earlier_review(self):
        self.settings("https://gw-one.example.test")
        self.assertEqual(self.inline("save")[0], 0)
        for current, reason in (("ftp://gw-two.example.test", VALUE[len("Comparison unavailable: "):]),
                                ("https://gw-two.example.test|", VALUE[len("Comparison unavailable: "):]),
                                ({"ANTHROPIC_BASE_URL": "https://gw-two.example.test",
                                  "ANTHROPIC_VERTEX_BASE_URL": "https://gw-two.example.test"},
                                 OTHER[len("Comparison unavailable: "):])):
            with self.subTest(current=current):
                self.settings(current)
                self.assertEqual(self.inline("save"), (1, "", f"Not saved: {reason}\n"))
                self.settings("https://GW-ONE.example.test/other")
                self.assertEqual(self.inline(), (0, comparison(SAME), ""))

    # Why: #1911
    def test_duplicate_keys_are_read_as_the_ordinary_scan_reads_them_and_keep_the_gateway_warning(self):
        for raw, status, result in (
                ('{"includeCoAuthoredBy": true, "includeCoAuthoredBy": false, '
                 '"env": {"ANTHROPIC_BASE_URL": "https://gw-one.example.test"}}', 0, SAME),
                ('{"env": {"ANTHROPIC_BASE_URL": "https://gw-two.example.test", '
                 '"ANTHROPIC_BASE_URL": "https://gw-one.example.test"}}', 0, SAME),
                ('{"env": {"ANTHROPIC_BASE_URL": "https://gw-one.example.test", '
                 '"ANTHROPIC_BASE_URL": "https://gw-two.example.test"}}', 3, CHANGED)):
            with self.subTest(raw=raw):
                self.settings("https://gw-one.example.test")
                self.assertEqual(self.inline("save")[0], 0)
                self.settings(raw=raw)
                self.assertEqual(self.inline(), (status, comparison(result), ""))
                self.assertEqual(self.scan("--agent", "claude").stdout.splitlines()[:len(GATEWAY)], GATEWAY)

    # Why: #1911
    def test_a_linked_settings_folder_leaves_comparison_unavailable_and_keeps_the_review(self):
        self.settings("https://gw-one.example.test")
        self.assertEqual(self.inline("save")[0], 0)
        outside = self.root / "outside"
        os.rename(self.project / ".claude", outside)
        (self.project / ".claude").symlink_to(outside)
        (outside / "settings.json").write_text('{"env": {"ANTHROPIC_BASE_URL": "https://gw-two.example.test"}}',
                                               encoding="utf-8")
        expected = comparison([LINKED])
        self.assertEqual(self.inline(), (2, expected, ""))
        self.assertEqual(self.inline("save"), (1, "", f"Not saved: {LINKED[len('Comparison unavailable: '):]}\n"))
        self.assertEqual(self.scan("--agent", "claude").stdout.splitlines()[:len(GATEWAY)], GATEWAY)
        (self.project / ".claude").unlink()
        os.rename(outside, self.project / ".claude")
        self.assertEqual(self.inline(), (3, comparison(CHANGED), ""))
