from app.services.rule_version_integrity import repair_rule_6_10a_v1_continuity

if __name__ == "__main__":
    result = repair_rule_6_10a_v1_continuity()
    print("Rule 6(10A) version continuity repair:")
    for key, value in result.items():
        print(f"{key}: {value}")
    print()
    print("Automation remains blocked. No rule was enabled.")
