import unittest

from app.service.opportunity.filter.type import get_opportunity_types_for_category


class OpportunityTypeFilterTests(unittest.TestCase):
    def test_accepts_exact_opportunity_types(self):
        self.assertEqual(get_opportunity_types_for_category("job"), ["job"])
        self.assertEqual(get_opportunity_types_for_category("internship"), ["internship"])
        self.assertEqual(get_opportunity_types_for_category("freelance"), ["freelance"])
        self.assertEqual(get_opportunity_types_for_category("hackathon"), ["hackathon"])
        self.assertEqual(get_opportunity_types_for_category("scholarship"), ["scholarship"])
        self.assertEqual(get_opportunity_types_for_category("fellowship"), ["fellowship"])
        self.assertEqual(get_opportunity_types_for_category("grant"), ["grant"])
        self.assertEqual(get_opportunity_types_for_category("events"), ["events"])
        self.assertEqual(get_opportunity_types_for_category("other"), ["other"])

    def test_accepts_user_friendly_aliases_and_categories(self):
        self.assertEqual(get_opportunity_types_for_category("bounty"), ["freelance"])
        self.assertEqual(get_opportunity_types_for_category("bounties"), ["freelance"])
        self.assertEqual(get_opportunity_types_for_category("event"), ["events"])
        self.assertEqual(get_opportunity_types_for_category("project"), ["job", "internship", "fellowship"])
        self.assertEqual(get_opportunity_types_for_category("projects"), ["job", "internship", "fellowship"])

    def test_invalid_values_are_ignored(self):
        self.assertIsNone(get_opportunity_types_for_category(None))
        self.assertIsNone(get_opportunity_types_for_category(""))
        self.assertIsNone(get_opportunity_types_for_category("not-a-type"))


if __name__ == "__main__":
    unittest.main()
