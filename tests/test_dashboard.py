import unittest
from datetime import date, datetime, timezone
from xml.etree import ElementTree as ET

from scripts import dashboard as d


class DashboardTests(unittest.TestCase):
    def test_missing_and_zero_are_distinct(self):
        self.assertEqual(d.count(None), 'N/A')
        self.assertEqual(d.count(0), '0')
        data = d.parse_activity({'totalCommitContributions': 0})
        self.assertEqual(data['commits'], 0)
        self.assertIsNone(data['reviews'])
        self.assertIsNone(data['days'])

    def test_empty_calendar(self):
        data = d.parse_activity({'contributionCalendar': {'weeks': [], 'totalContributions': 0}})
        self.assertEqual(data['days'], {})
        self.assertEqual(data['contributions'], 0)
        self.assertIsNone(d.parse_activity({'contributionCalendar': {'weeks': [{}]}})['days'])

    def test_pagination_follows_link_and_filters(self):
        first = '/users/AishikMondal/repos?type=owner&per_page=100'
        second = 'https://api.github.com/users/AishikMondal/repos?page=2'
        results = {
            first: ([{'name': 'one', 'private': False, 'fork': False}], {'Link': f'<{second}>; rel="next"'}),
            second: ([{'name': 'two', 'private': False, 'fork': False},
                      {'name': 'fork', 'private': False, 'fork': True},
                      {'name': 'private', 'private': True, 'fork': False}], {}),
        }
        owned = d.public_repositories(results.__getitem__)
        self.assertEqual([repo['name'] for repo in owned], ['one', 'two', 'fork'])

    def test_language_coverage_and_zero_byte_repos(self):
        repos = [{'name': 'one', 'fork': False}, {'name': 'two', 'fork': False}, {'name': 'three', 'fork': True}]
        def get(path):
            return ({'TypeScript': 100} if '/one/' in path else {}, {})
        self.assertEqual(d.language_totals(get, repos), ({'TypeScript': 100}, 2, 2))

    def test_xml_escaping(self):
        value = 'A&B <test> "quoted"\x01'
        node = ET.fromstring(d.label(12, 28, value))
        self.assertEqual(node.text, 'A&B <test> "quoted"')
        doc = d.render_languages({value: 8}, 1, 1)
        root = ET.fromstring(doc)
        self.assertIn('A&B <test> "quoted"', ''.join(root.itertext()))

    def test_chart_bounds_and_large_counts(self):
        import datetime as dt
        start = date(2024, 1, 1)
        days = {start + dt.timedelta(days=i): 10**9 if i % 2 else 0 for i in range(366)}
        for width, height, elements in d.calendar_charts(days):
            for points in elements:
                for x, y in points:
                    self.assertGreaterEqual(x, 0)
                    self.assertGreaterEqual(y, 0)
                    self.assertLessEqual(x, width)
                    self.assertLessEqual(y, height)
        snapshot = {'activity': {'days': days, 'commits': 10**9}, 'repos': [], 'languages': {},
                    'scanned': 0, 'eligible': 0, 'followers': None}
        for svg in d.render_all(snapshot, datetime(2025, 1, 1, tzinfo=timezone.utc)).values():
            ET.fromstring(svg)

    def test_incomplete_months_do_not_create_zero_totals(self):
        days = {date(2024, 1, 1): 2, date(2024, 3, 1): 0}
        self.assertEqual(d.monthly_counts(days), [('Jan', 2), ('Feb', None), ('Mar', 0)])

    def test_missing_radar_axis_is_preserved(self):
        self.assertEqual(d.radar_values([8, 4, None, 0]), [1, .5, None, 0])
