from app.services.rule_6_10a_version import register_rule_6_10a_v2

if __name__ == "__main__":
    result = register_rule_6_10a_v2(reviewer="Member 3")
    print("Rule 6(10A) version registration result:")
    for key, value in result.items():
        print(f"{key}: {value}")
    print()
    print("IMPORTANT: automation remains DISABLED.")
    print("The scheduled V2 is not used for production checks before 2027-07-01.")
