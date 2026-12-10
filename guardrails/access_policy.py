POLICY_READER_GROUPS = {
    "finance_expenses_policy.pdf": "all_employees",
    "hr_compensation_test.txt": "hr_compensation",
}
def get_reader_group(filename):
    return POLICY_READER_GROUPS.get(filename)