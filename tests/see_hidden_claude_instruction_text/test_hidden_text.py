from stay_safe.report import render
from tests.instruction_support import InstructionCase, MARKER

RULE = "hidden_instruction_text"
CHARACTERS = ("\U000e0061", "\u200d", "\u202e", "\ue000", "\ufeff")


class HiddenText(InstructionCase):
    # Why: #487
    def test_each_hidden_kind_in_a_direct_file_is_reported_and_leading_bom_is_ignored(self):
        for character in CHARACTERS:
            with self.subTest(codepoint=ord(character)):
                self.write("CLAUDE.md", "Some text " + character + "\n")
                report, _ = self.scan()
                finding, = self.found(report, RULE)
                self.assertIn("`CLAUDE.md` contains hidden text", finding["explanation"])
        self.write("CLAUDE.md", "\ufeffSome text\n")
        report, _ = self.scan()
        self.assertEqual(self.found(report, RULE), [])

    # Why: #487
    def test_each_hidden_import_is_reported_and_every_format_withholds_its_text_and_path(self):
        self.write("CLAUDE.md", "@private-folder/inside.md\n@bridge.md\n")
        self.write("private-folder/inside.md", "private sentence " + CHARACTERS[0])
        self.write("bridge.md", "@~/private-outside.md\n")
        (self.home / "private-outside.md").write_text(CHARACTERS[1], encoding="utf-8")
        report, files = self.scan()
        warnings = self.found(report, RULE)
        self.assertEqual(len(warnings), 2)
        for place in ("this project", "`~`"):
            warning, = [item for item in warnings if place in item["explanation"]]
            self.assertIn("`CLAUDE.md`", warning["explanation"])
            self.assertIn("contains hidden text", warning["explanation"])
        for output in ("markdown", "plain", "html", "json", "sarif"):
            with self.subTest(output=output):
                result = render(report, output, files)
                for phrase in (RULE, "CLAUDE.md", "this project", "contains hidden text"):
                    self.assertIn(phrase, result)
                if output == "markdown":
                    self.assertIn("[injection-e4c3b9]", result)
                    self.assertIn("[injection-65b4d8]", result)
                    self.assertIn("- Hidden text: An import from ~ referenced through line 2 of CLAUDE.md", result)
                    self.assertIn("= `An import from ~ referenced through line 2 of CLAUDE.md contains hidden text`", result)
                for private in (*CHARACTERS, "private-folder", "private-outside", "private sentence", MARKER):
                    self.assertNotIn(private, result)
                for escaped in (r"\udb40\udc61", r"\u200d", "&#8205;", "&#917601;"):
                    self.assertNotIn(escaped, result)

    # Why: #487
    def test_depth_limit_keeps_hidden_text_in_a_fifth_file_out_of_the_report(self):
        self.write("CLAUDE.md", "@one.md\n")
        self.write("one.md", "@two.md\n")
        self.write("two.md", "@three.md\n")
        self.write("three.md", "@four.md\n")
        self.write("four.md", "@five.md\n" + CHARACTERS[0])
        self.write("five.md", CHARACTERS[1])
        report, _ = self.scan()
        finding, = self.found(report, RULE)
        self.assertIn("`CLAUDE.md`", finding["explanation"])
        self.write("four.md", "@five.md\n")
        report, _ = self.scan()
        self.assertEqual(self.found(report, RULE), [])

    # Why: #487
    def test_an_import_of_a_discovered_file_gets_one_hidden_text_finding(self):
        self.write("CLAUDE.md", "@AGENTS.md\n")
        self.write("AGENTS.md", "Some text " + CHARACTERS[0])
        report, _ = self.scan()
        findings = self.found(report, RULE)
        self.assertEqual([item["explanation"] for item in findings], ["`AGENTS.md` contains hidden text."])

    # Why: #1021
    def test_hidden_text_warning_clears_when_only_quoted_examples_remain(self):
        before, after = self.scan_before_and_after_removing_unquoted_import()
        finding, = self.found(before, RULE)
        self.assertIn("line 2 of `CLAUDE.md`", finding["explanation"])
        self.assertIn("`~`", finding["explanation"])
        self.assertEqual(self.found(after, RULE), [])
