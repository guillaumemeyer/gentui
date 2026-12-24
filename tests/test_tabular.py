import unittest

from support import render
from gentui_lib.schema import ValidationError, validate_document
from gentui_lib.tabular import detect_format, parse_csv, parse_markdown_table, parse_tabular, table_to_chart


class TabularTests(unittest.TestCase):
    def test_detect_format(self):
        self.assertEqual(detect_format('{"type": "text", "body": "x"}'), "json")
        self.assertEqual(detect_format("a,b\n1,2\n"), "csv")
        self.assertEqual(detect_format("a\tb\n1\t2\n"), "csv")
        self.assertEqual(detect_format("| a | b |\n|---|---|\n| 1 | 2 |\n"), "markdown")
        self.assertEqual(detect_format("not json"), "json")

    def test_parse_csv(self):
        block = parse_csv("region,users,sales\nNorth,1200,30\nSouth,980,45\n")
        validate_document(block)
        self.assertEqual(block["type"], "table")
        columns = {column["key"]: column for column in block["columns"]}
        self.assertEqual(columns["users"]["type"], "number")
        self.assertEqual(columns["region"]["type"], "text")
        self.assertEqual(block["rows"][0], {"region": "North", "users": 1200, "sales": 30})
        text = render(block, 60)
        self.assertIn("1,200", text)

    def test_parse_csv_sniff_semicolon_and_tabs(self):
        semicolon = parse_csv("a;b\n1;2.5\n")
        self.assertEqual(semicolon["rows"][0]["b"], 2.5)
        tabs = parse_csv("a\tb\nx\t3\n")
        self.assertEqual(tabs["rows"][0], {"a": "x", "b": 3})

    def test_parse_markdown_table(self):
        raw = (
            "| Region | Users | Growth |\n"
            "|:-------|------:|:------:|\n"
            "| North | 1,200 | +7% |\n"
            "| South | 980 | -2% |\n"
        )
        block = parse_markdown_table(raw, title="Counts")
        validate_document(block)
        self.assertEqual(block["title"], "Counts")
        columns = {column["key"]: column for column in block["columns"]}
        self.assertEqual(columns["Region"]["align"], "left")
        self.assertEqual(columns["Users"]["align"], "right")
        self.assertEqual(columns["Growth"]["align"], "center")
        self.assertEqual(columns["Users"]["type"], "number")
        self.assertEqual(block["rows"][0]["Users"], 1200)
        self.assertEqual(block["rows"][0]["Growth"], "+7%")

    def test_parse_tabular_dispatch(self):
        self.assertEqual(parse_tabular("a,b\n1,2\n")["type"], "table")
        self.assertEqual(parse_tabular("| a | b |\n|---|---|\n| 1 | 2 |\n")["columns"][0]["key"], "a")
        with self.assertRaises(ValidationError):
            parse_tabular("not,tabled,data")

    def test_table_to_chart(self):
        table = parse_csv("region,users,other\nNorth,1200,5\nSouth,980,7\n")
        chart = table_to_chart(table, "bar", "region", ["users"], title="Users")
        validate_document(chart)
        self.assertEqual(chart["kind"], "bar")
        self.assertEqual(chart["labels"], ["North", "South"])
        self.assertEqual(chart["values"], [1200.0, 980.0])
        self.assertEqual(chart["title"], "Users")

        multi = table_to_chart(table, "line", "region", ["users", "other"])
        validate_document(multi)
        self.assertEqual([entry["name"] for entry in multi["series"]], ["users", "other"])

        donut = table_to_chart(table, "donut", "region", ["users"])
        validate_document(donut)
        self.assertEqual(donut["items"][0]["label"], "North")

        with self.assertRaises(ValidationError):
            table_to_chart(table, "donut", "region", ["users", "other"])
        with self.assertRaises(ValidationError):
            table_to_chart(table, "heatmap", "region", ["users"])
        with self.assertRaises(ValidationError):
            table_to_chart(table, "bar", "missing", ["users"])
        with self.assertRaises(ValidationError):
            table_to_chart(table, "bar", "region", ["missing"])
        with self.assertRaises(ValidationError):
            table_to_chart(table, "bar", "region", [])
        with self.assertRaises(ValidationError):
            table_to_chart(table, "bar", "region", ["region"])


if __name__ == "__main__":
    unittest.main()
