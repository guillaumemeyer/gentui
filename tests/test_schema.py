import json
import unittest

from support import EXAMPLES_DIR
from gentui_lib.schema import ValidationError, validate_document


def valid_blocks():
    return [
        {"type": "chart", "kind": "bar", "labels": ["a"], "values": [1]},
        {"type": "chart", "kind": "range", "values": [[1, 2]]},
        {"type": "chart", "kind": "waterfall", "items": [{"label": "a", "value": 1}]},
        {"type": "chart", "kind": "histogram", "values": [1, 2], "bins": 2},
        {"type": "chart", "kind": "sparkline", "series": [{"values": [1, 2]}]},
        {
            "type": "table",
            "columns": [{"key": "a", "label": "A", "type": "number"}],
            "rows": [{"a": 1}],
            "totals": {"a": 1},
        },
        {"type": "timeline", "items": [{"date": "2026", "title": "Start"}]},
        {"type": "photos", "items": [{"title": "Photo", "url": "https://example.com"}]},
        {
            "type": "flow",
            "steps": [{"id": "a", "label": "A"}, {"id": "b", "label": "B"}],
            "edges": [{"from": "a", "to": "b", "label": "next"}],
        },
        {"type": "progress", "label": "Build", "value": 10},
        {"type": "progress", "items": [{"label": "Build", "value": 10, "kind": "ring"}]},
        {"type": "tiles", "items": [{"label": "Users", "value": 10, "tone": "up"}]},
        {"type": "sources", "items": [{"title": "Docs", "url": "https://example.com"}]},
        {"type": "mermaid", "source": "graph LR\nA-->B"},
        {"type": "text", "body": "hello", "style": "note"},
    ]


class SchemaTests(unittest.TestCase):
    def test_valid_blocks(self):
        for block in valid_blocks():
            validate_document(block)

    def test_board(self):
        validate_document({"title": "Board", "blocks": valid_blocks()})

    def test_examples_validate(self):
        for name in ("tour.json", "charts.json", "table.json"):
            data = json.loads((EXAMPLES_DIR / name).read_text(encoding="utf-8"))
            validate_document(data)

    def test_input_must_be_object(self):
        with self.assertRaises(ValidationError):
            validate_document([])
        with self.assertRaises(ValidationError):
            validate_document({})
        with self.assertRaises(ValidationError):
            validate_document({"blocks": []})

    def test_unknown_top_level_type(self):
        with self.assertRaises(ValidationError) as ctx:
            validate_document({"type": "nope"})
        self.assertIn("type", str(ctx.exception))

    def test_unknown_field(self):
        with self.assertRaises(ValidationError) as ctx:
            validate_document({"type": "text", "body": "x", "extra": 1})
        self.assertIn("unknown field", str(ctx.exception))

    def test_chart_requires_kind(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "values": [1]})

    def test_chart_series_and_values_conflict(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {
                    "type": "chart",
                    "kind": "line",
                    "values": [1],
                    "series": [{"values": [1]}],
                }
            )

    def test_chart_label_length_mismatch(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "bar", "labels": ["a", "b"], "values": [1]}
            )

    def test_chart_bad_range_pair(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "range", "values": [[2, 1]]})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "range", "values": [[1]]})

    def test_chart_bad_bins(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "histogram", "values": [1], "bins": 1})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "bar", "values": [1], "bins": 3})

    def test_chart_items_scope(self):
        validate_document(
            {"type": "chart", "kind": "bar", "items": [{"label": "a", "value": 1, "tone": "up"}]}
        )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "line", "items": [{"label": "a", "value": 1}]}
            )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "waterfall", "items": [{"label": "a", "value": 1, "tone": "up"}]}
            )

    def test_chart_number_rejects_bool_and_nan(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "bar", "values": [True]})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "bar", "values": [float("nan")]})

    def test_table_unknown_column(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {
                    "type": "table",
                    "columns": [{"key": "a"}],
                    "rows": [{"b": 1}],
                }
            )

    def test_table_duplicate_column(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {
                    "type": "table",
                    "columns": [{"key": "a"}, {"key": "a"}],
                    "rows": [],
                }
            )

    def test_table_bad_max_rows(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {
                    "type": "table",
                    "columns": [{"key": "a"}],
                    "rows": [],
                    "max_rows": 0,
                }
            )

    def test_flow_bad_edge(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {
                    "type": "flow",
                    "steps": [{"id": "a", "label": "A"}],
                    "edges": [{"from": "a", "to": "missing"}],
                }
            )

    def test_flow_duplicate_id(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "flow", "steps": [{"id": "a", "label": "A"}, {"id": "a", "label": "B"}]}
            )

    def test_progress_mix(self):
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "progress", "items": [{"label": "a", "value": 1}], "label": "b", "value": 2}
            )

    def test_progress_bad_max(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "progress", "label": "a", "value": 1, "max": 0})

    def test_tiles_bad_value(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "tiles", "items": [{"label": "a", "value": None}]})

    def test_mermaid_requires_source(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "mermaid", "source": ""})


class NewSchemaTests(unittest.TestCase):
    def test_valid_new_blocks(self):
        blocks = [
            {
                "type": "chart",
                "kind": "bar",
                "labels": ["A"],
                "values": [1],
                "target": 2,
                "show_share": True,
            },
            {
                "type": "chart",
                "kind": "bar",
                "items": [{"label": "A", "value": 1, "tone": "up"}],
                "target": 2,
            },
            {
                "type": "chart",
                "kind": "bar",
                "labels": ["A"],
                "series": [{"name": "x", "values": [1]}, {"name": "y", "values": [2]}],
                "stacked": True,
            },
            {
                "type": "chart",
                "kind": "line",
                "labels": ["A", "B"],
                "values": [1, 2],
                "target": 1.5,
                "annotations": [{"label": "Peak", "x": "A", "y": 1}, {"label": "End", "x": 1}],
            },
            {
                "type": "chart",
                "kind": "heatmap",
                "rows": ["Mon"],
                "columns": ["W1", "W2"],
                "values": [[1, 2]],
            },
            {
                "type": "chart",
                "kind": "donut",
                "items": [{"label": "A", "value": 2}],
            },
            {
                "type": "chart",
                "kind": "donut",
                "labels": ["A"],
                "values": [2],
            },
            {
                "type": "table",
                "columns": [
                    {"key": "name"},
                    {"key": "status", "type": "status", "group": "Health"},
                    {"key": "delta", "type": "delta", "group": "Health"},
                    {"key": "load", "type": "bar", "max": 100},
                    {"key": "trend", "type": "sparkline"},
                    {"key": "tier", "type": "badge"},
                ],
                "rows": [
                    {
                        "name": "x",
                        "status": "ok",
                        "delta": "+1%",
                        "load": 50,
                        "trend": [1, 2, 3],
                        "tier": "beta",
                    }
                ],
                "totals": {"load": 50},
            },
            {"type": "text", "body": "x", "style": "warn", "action": "Fix it"},
            {
                "type": "tiles",
                "items": [
                    {"label": "A", "value": 1, "sparkline": [1, 2], "progress": 50}
                ],
            },
            {"type": "text", "title": "T", "subtitle": "S", "span": 2, "body": "x"},
        ]
        for block in blocks:
            validate_document(block)
        validate_document(
            {
                "title": "Board",
                "subtitle": "Sub",
                "layout": {"columns": 2},
                "blocks": [
                    {"type": "text", "body": "a", "span": 2},
                    {"type": "text", "body": "b"},
                ],
            }
        )

    def test_layout_validation(self):
        with self.assertRaises(ValidationError):
            validate_document({"layout": {"columns": 5}, "blocks": [{"type": "text", "body": "x"}]})
        with self.assertRaises(ValidationError):
            validate_document({"layout": {"columns": True}, "blocks": [{"type": "text", "body": "x"}]})
        with self.assertRaises(ValidationError):
            validate_document({"layout": {"columns": 1}, "blocks": [{"type": "text", "body": "x", "span": 2}]})
        with self.assertRaises(ValidationError):
            validate_document({"layout": {"rows": 2}, "blocks": [{"type": "text", "body": "x"}]})
        with self.assertRaises(ValidationError):
            validate_document({"blocks": [{"type": "text", "body": "x", "span": 5}]})
        with self.assertRaises(ValidationError):
            validate_document({"blocks": [{"type": "text", "subtitle": 1, "body": "x"}]})

    def test_chart_new_field_validation(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "line", "values": [1], "target": "high"})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "donut", "values": [1], "target": 1})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "histogram", "values": [1], "target": 1})
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "line", "values": [1], "annotations": [{"x": 0}]}
            )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "bar", "values": [1], "annotations": [{"label": "A", "x": 0}]}
            )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "line", "values": [1], "annotations": [{"label": "A", "x": -1}]}
            )
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "line", "values": [1], "stacked": True})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "bar", "values": [1], "stacked": True})
        with self.assertRaises(ValidationError):
            validate_document(
                {
                    "type": "chart",
                    "kind": "bar",
                    "series": [{"name": "a", "values": [-1]}, {"name": "b", "values": [1]}],
                    "stacked": True,
                }
            )
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "line", "values": [1], "show_share": True})
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "donut", "values": [0]})
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "donut", "items": [{"label": "a", "value": -1}]}
            )
        with self.assertRaises(ValidationError):
            validate_document({"type": "chart", "kind": "heatmap", "rows": ["a"], "columns": ["b"]})
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "heatmap", "rows": ["a"], "columns": ["b"], "values": [[1, 2]]}
            )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "heatmap", "rows": ["a"], "columns": ["b"], "values": [["x"]]}
            )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "chart", "kind": "heatmap", "rows": ["a"], "columns": ["b"], "values": [[1]], "height": 4}
            )

    def test_table_new_field_validation(self):
        base = {"type": "table", "columns": [{"key": "a"}], "rows": [{"a": "x"}]}
        with self.assertRaises(ValidationError):
            validate_document({**base, "columns": [{"key": "a", "type": "bar", "max": 0}], "rows": []})
        with self.assertRaises(ValidationError):
            validate_document({**base, "columns": [{"key": "a", "max": 5}], "rows": []})
        with self.assertRaises(ValidationError):
            validate_document({**base, "columns": [{"key": "a", "group": 1}], "rows": []})
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "table", "columns": [{"key": "a", "type": "sparkline"}], "rows": [{"a": 1}]}
            )
        with self.assertRaises(ValidationError):
            validate_document(
                {"type": "table", "columns": [{"key": "a", "type": "sparkline"}], "rows": [{"a": [1, "x"]}]}
            )

    def test_tiles_and_text_validation(self):
        with self.assertRaises(ValidationError):
            validate_document({"type": "tiles", "items": [{"label": "a", "value": 1, "progress": 101}]})
        with self.assertRaises(ValidationError):
            validate_document({"type": "tiles", "items": [{"label": "a", "value": 1, "sparkline": []}]})
        with self.assertRaises(ValidationError):
            validate_document({"type": "tiles", "items": [{"label": "a", "value": 1, "sparkline": [1, "x"]}]})
        with self.assertRaises(ValidationError):
            validate_document({"type": "text", "body": "x", "style": "fatal"})
        with self.assertRaises(ValidationError):
            validate_document({"type": "text", "body": "x", "action": 1})


if __name__ == "__main__":
    unittest.main()
