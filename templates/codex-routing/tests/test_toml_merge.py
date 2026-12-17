import tomllib
import unittest
from unittest import mock

from codex_routing.errors import RoutingConfigError
from codex_routing.spec import GLOBAL_POLICIES
from codex_routing.toml_merge import managed_config_values, merge_global_config


EXISTING = '''
# personal comment
model = "gpt-6-luna"
model_reasoning_effort = "low"

[features]
multi_agent = true

[mcp_servers.internal]
command = "internal-mcp"

[agents]
interrupt_message = false
custom_future_key = "preserve-me"
'''.lstrip()


class TomlMergeTests(unittest.TestCase):
    def test_managed_values_come_from_the_policy(self) -> None:
        self.assertEqual(
            managed_config_values(GLOBAL_POLICIES["windows"]),
            {
                "model": "gpt-6.3-astra",
                "model_reasoning_effort": "high",
                "agents": {
                    "enabled": True,
                    "max_concurrent_threads_per_session": 2,
                    "default_subagent_model": "gpt-6.3-astra",
                    "default_subagent_reasoning_effort": "high",
                    "interrupt_message": True,
                },
            },
        )

    def test_merge_changes_only_owned_values(self) -> None:
        merged = merge_global_config(EXISTING, GLOBAL_POLICIES["windows"])
        payload = tomllib.loads(merged)

        self.assertEqual(payload["model"], "gpt-6.3-astra")
        self.assertEqual(payload["model_reasoning_effort"], "high")
        self.assertTrue(payload["agents"]["enabled"])
        self.assertEqual(payload["agents"]["max_concurrent_threads_per_session"], 2)
        self.assertEqual(
            payload["agents"]["default_subagent_model"], "gpt-6.3-astra"
        )
        self.assertEqual(
            payload["agents"]["default_subagent_reasoning_effort"], "high"
        )
        self.assertTrue(payload["agents"]["interrupt_message"])
        self.assertEqual(payload["agents"]["custom_future_key"], "preserve-me")
        self.assertEqual(payload["mcp_servers"]["internal"]["command"], "internal-mcp")
        self.assertIn("# personal comment", merged)

    def test_merge_is_idempotent(self) -> None:
        first = merge_global_config(EXISTING, GLOBAL_POLICIES["wsl"])
        second = merge_global_config(first, GLOBAL_POLICIES["wsl"])

        self.assertEqual(second, first)

    def test_merge_adds_all_owned_values_to_an_empty_file(self) -> None:
        merged = merge_global_config("", GLOBAL_POLICIES["wsl"])

        self.assertEqual(
            tomllib.loads(merged),
            {
                "model": "gpt-6.3-astra",
                "model_reasoning_effort": "high",
                "agents": {
                    "enabled": True,
                    "max_concurrent_threads_per_session": 2,
                    "default_subagent_model": "gpt-6.3-astra",
                    "default_subagent_reasoning_effort": "high",
                    "interrupt_message": True,
                },
            },
        )
        self.assertTrue(merged.endswith("\n"))

    def test_merge_inserts_top_level_values_before_first_table_and_agents_at_end(
        self,
    ) -> None:
        existing = '# user setting\ncustom = "keep"\n\n[features]\nflag = true\n'

        merged = merge_global_config(existing, GLOBAL_POLICIES["windows"])

        self.assertLess(merged.index('model = "gpt-6.3-astra"'), merged.index("[features]"))
        self.assertLess(
            merged.index('model_reasoning_effort = "high"'), merged.index("[features]")
        )
        self.assertTrue(merged.rstrip().endswith("interrupt_message = true"))
        self.assertEqual(tomllib.loads(merged)["custom"], "keep")
        self.assertTrue(tomllib.loads(merged)["features"]["flag"])

    def test_merge_preserves_crlf_newlines(self) -> None:
        existing = (
            'model = "old" # keep\r\n'
            'model_reasoning_effort = "low"\r\n'
            '\r\n'
            '[agents]\r\n'
            'interrupt_message = false # keep\r\n'
            'custom_future_key = "preserve-me"\r\n'
        )

        merged = merge_global_config(existing, GLOBAL_POLICIES["wsl"])

        self.assertNotIn("\n", merged.replace("\r\n", ""))
        self.assertIn('model = "gpt-6.3-astra" # keep\r\n', merged)
        self.assertIn('interrupt_message = true # keep\r\n', merged)
        self.assertIn('custom_future_key = "preserve-me"\r\n', merged)

    def test_merge_preserves_comments_beside_owned_values(self) -> None:
        existing = (
            'model = "old" # primary comment\n'
            'model_reasoning_effort = "low" # effort comment\n'
            '\n'
            '[agents]\n'
            'max_concurrent_threads_per_session = 9 # cap comment\n'
        )

        merged = merge_global_config(existing, GLOBAL_POLICIES["windows"])

        self.assertIn('model = "gpt-6.3-astra" # primary comment\n', merged)
        self.assertIn('model_reasoning_effort = "high" # effort comment\n', merged)
        self.assertIn('max_concurrent_threads_per_session = 2 # cap comment\n', merged)

    def test_merge_preserves_unrelated_nested_agents_table(self) -> None:
        existing = (
            '[agents]\n'
            'custom_future_key = "preserve-me"\n'
            '\n'
            '[agents.custom]\n'
            'enabled = false\n'
            'notes = "do-not-touch"\n'
        )

        merged = merge_global_config(existing, GLOBAL_POLICIES["windows"])
        payload = tomllib.loads(merged)

        self.assertTrue(payload["agents"]["enabled"])
        self.assertEqual(payload["agents"]["custom_future_key"], "preserve-me")
        self.assertEqual(
            payload["agents"]["custom"],
            {"enabled": False, "notes": "do-not-touch"},
        )
        self.assertIn('[agents.custom]\nenabled = false\nnotes = "do-not-touch"\n', merged)

    def test_duplicate_owned_key_is_rejected(self) -> None:
        with self.assertRaisesRegex(RoutingConfigError, "managed key"):
            merge_global_config('model = "a"\nmodel = "b"\n', GLOBAL_POLICIES["wsl"])

    def test_unmanaged_multiline_examples_are_preserved(self) -> None:
        for quote in ('"""', "'''"):
            for newline in ("\n", "\r\n"):
                for table in ("", "[agents]\n"):
                    with self.subTest(quote=quote, newline=newline, table=table):
                        notes = (
                            f"notes = {quote}\n"
                            'model = "example-model"\n'
                            "[agents]\n"
                            "enabled = false\n"
                            "max_concurrent_threads_per_session = 99\n"
                            f"{quote}\n"
                        ).replace("\n", newline)
                        existing = table.replace("\n", newline) + notes
                        merged = merge_global_config(existing, GLOBAL_POLICIES["wsl"])
                        parsed = tomllib.loads(merged)
                        container = parsed["agents"] if table else parsed
                        before = tomllib.loads(existing)
                        expected = before["agents"] if table else before
                        self.assertEqual(container["notes"], expected["notes"])
                        self.assertIn(notes, merged)
                        self.assertEqual(parsed["model"], "gpt-6.3-astra")
                        self.assertEqual(parsed["agents"]["max_concurrent_threads_per_session"], 2)
                        self.assertEqual(merge_global_config(merged, GLOBAL_POLICIES["wsl"]), merged)

    def test_multiline_quote_boundaries_do_not_hide_following_settings(self) -> None:
        cases = (
            '# Ignore a commented delimiter: """\nnotes = "plain"\n',
            "notes = '\"\"\" is literal text'\n",
            'notes = "\'\'\' is literal text"\n',
            'notes = """same line"""\n',
            "notes = '''same line'''\n",
            'notes = """\nmodel = "example"\nend""""\n',
            "notes = '''\n[agents]\nend'''''\n",
            'notes = """escaped \\"""\nmodel = "example"\nend"""\n',
            'notes = ["""\n[agents]\n""", """\nmodel = "example"\n"""]\n',
        )
        for notes in cases:
            with self.subTest(notes=notes):
                existing = notes + 'model = "old"\n[agents]\nenabled = false\n'
                before = tomllib.loads(existing)
                merged = merge_global_config(existing, GLOBAL_POLICIES["wsl"])
                after = tomllib.loads(merged)
                self.assertEqual(after["notes"], before["notes"])
                self.assertIn(notes, merged)
                self.assertEqual(after["model"], "gpt-6.3-astra")
                self.assertIs(after["agents"]["enabled"], True)

    def test_invalid_toml_is_rejected(self) -> None:
        with self.assertRaisesRegex(RoutingConfigError, "invalid TOML"):
            merge_global_config('model = "unterminated\n', GLOBAL_POLICIES["wsl"])

    def test_unmanaged_nested_arrays_are_not_scanned_as_table_headers(self) -> None:
        values = (
            '[\n ["agents"]\n]',
            '[\n ["model"], # ] is a comment\n ["[", "]", "{", "}"]\n]',
            '[\n [["agents"]],\n [{value = "table-shaped array"}]\n]',
            '[\n """\n[agents]\n""",\n ["another value"]\n]',
        )
        for value in values:
            for table in ("", "[agents]\n"):
                for newline in ("\n", "\r\n"):
                    with self.subTest(value=value, table=table, newline=newline):
                        note = f"notes = {value}\n".replace("\n", newline)
                        existing = table.replace("\n", newline) + note
                        before = tomllib.loads(existing)
                        merged = merge_global_config(existing, GLOBAL_POLICIES["wsl"])
                        after = tomllib.loads(merged)
                        self.assertEqual((after["agents"] if table else after)["notes"],
                                         (before["agents"] if table else before)["notes"])
                        self.assertIn(note, merged)
                        self.assertEqual(after["model"], "gpt-6.3-astra")
                        self.assertEqual(merge_global_config(merged, GLOBAL_POLICIES["wsl"]), merged)

    def test_unmanaged_nan_values_survive_without_masking_other_changes(self) -> None:
        existing = 'custom = nan\nvalues = [nan, +nan, -nan, inf, -inf]\n[other]\nvalue = nan\n'
        merged = merge_global_config(existing, GLOBAL_POLICIES["wsl"])
        self.assertIn('custom = nan\nvalues = [nan, +nan, -nan, inf, -inf]\n', merged)
        self.assertEqual(merge_global_config(merged, GLOBAL_POLICIES["wsl"]), merged)
        with mock.patch('codex_routing.toml_merge.replace_or_insert_owned_assignments',
                        return_value=merged.replace('custom = nan', 'custom = 0')):
            with self.assertRaisesRegex(RoutingConfigError, 'changed an unmanaged setting'):
                merge_global_config(existing, GLOBAL_POLICIES["wsl"])

    def test_unicode_separators_inside_strings_are_preserved(self) -> None:
        for separator in ('\u0085', '\u2028', '\u2029'):
            with self.subTest(separator=separator):
                existing = f'notes = "text{separator}model = example"\n'
                merged = merge_global_config(existing, GLOBAL_POLICIES["wsl"])
                self.assertIn(existing, merged)
                self.assertEqual(tomllib.loads(merged)['notes'], tomllib.loads(existing)['notes'])

    def test_quoted_managed_key_is_rejected(self) -> None:
        with self.assertRaisesRegex(RoutingConfigError, "managed key"):
            merge_global_config('\"model\" = "old"\n', GLOBAL_POLICIES["wsl"])

    def test_multiline_managed_value_is_rejected(self) -> None:
        with self.assertRaisesRegex(RoutingConfigError, "managed key"):
            merge_global_config(
                'model = """old\nvalue"""\n', GLOBAL_POLICIES["wsl"]
            )

    def test_unsupported_owned_assignment_forms_are_rejected(self) -> None:
        cases = {
            "dotted": 'agents.interrupt_message = false\n',
            "array": 'model = ["old"]\n',
            "inline table": 'model = { value = "old" }\n',
            "agent duplicate": (
                '[agents]\ninterrupt_message = false\ninterrupt_message = true\n'
            ),
        }

        for name, existing in cases.items():
            with self.subTest(name=name):
                with self.assertRaisesRegex(RoutingConfigError, "managed key"):
                    merge_global_config(existing, GLOBAL_POLICIES["wsl"])


if __name__ == "__main__":
    unittest.main()
