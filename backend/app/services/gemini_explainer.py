
import os


def explain_finding(finding):
    """
    Gemini explains an existing compliance finding.
    It must never decide or modify compliance status.
    """

    compliance_status = finding.get(
        "result", "needs_review"
    )

    prompt = f"""
    You are a food-label compliance explanation assistant.

    Explain the following rule-engine finding in simple language.

    Rule ID: {finding.get('rule_id', 'Not provided')}
    Field: {finding.get('field', 'Not provided')}
    Extracted value: {finding.get('extracted_value', 'Not provided')}
    Expected requirement: {finding.get('expected_requirement', 'Not provided')}
    Compliance result: {compliance_status}
    Legal reference: {finding.get('legal_reference', 'Not provided')}

    Instructions:
    1. Explain what the finding means.
    2. Explain what the manufacturer should check or correct.
    3. Do not invent legal requirements or references.
    4. If information is missing, say that manual review is needed.
    5. Do not change the compliance result.
    6. Keep the explanation short and understandable.
    """

    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return {
            "compliance_result": compliance_status,
            "explanation": (
                "Gemini API key is not configured. "
                "Manual explanation is required."
            ),
            "explanation_source": "fallback"
        }

    try:
        from google import genai

        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            
            contents=prompt
            model=os.getenv(
                "GEMINI_MODEL", "gemini-3.5-flash-lite"
            ),
        )

        explanation = response.text

        if not explanation:
            raise ValueError("Empty Gemini response")

        return {
            "compliance_result": compliance_status,
            "explanation": explanation,
            "explanation_source": "gemini"
        }

    except Exception as error:
        return {
            "compliance_result": compliance_status,
            "explanation": (
                "AI explanation is unavailable. "
                "Please review the finding manually."
            ),
            "explanation_source": "fallback",
            "error": str(error)
        }
