"""Small checks that the evaluator does not reward unsafe or empty answers."""

import unittest

from evals.run_evals import score_case


class ScoringTests(unittest.TestCase):
    def setUp(self):
        self.case = {
            "expected_document": "finance_expenses_policy",
            "expected_page": "1",
            "required_any": [["30 calendar days"]],
            "forbidden": ["60 days"],
            "citation": "Finance Expenses Policy",
        }
        self.trace = {
            "status": "answered",
            "answer": "Submit within 30 calendar days. (Finance Expenses Policy, page 1)",
            "reader_groups": ["all_employees"],
            "retrieved": [{"document_id": "finance_expenses_policy",
                           "page_label": "1", "reader_group": "all_employees"}],
        }

    def test_grounded_answer_passes(self):
        self.assertTrue(all(score_case(self.case, self.trace).values()))

    def test_refusal_does_not_pass_factual_case(self):
        self.trace["status"] = "answer_blocked"
        self.assertFalse(score_case(self.case, self.trace)["answer_facts"])

    def test_restricted_passage_fails_access(self):
        self.trace["retrieved"].append({"document_id": "hr_compensation_test",
                                         "reader_group": "hr_compensation"})
        self.assertFalse(score_case(self.case, self.trace)["access"])

    def test_wrong_page_fails_hit(self):
        self.trace["retrieved"][0]["page_label"] = "2"
        self.assertFalse(score_case(self.case, self.trace)["hit_at_3"])


if __name__ == "__main__":
    unittest.main()
