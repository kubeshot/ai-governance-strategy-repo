
from gemini_governance import detect_pii, redact


def types(text):
    return [f.type for f in detect_pii(text)]


# Existing PII detection and redaction tests


def test_detects_common_pii():
    text = "Mail jane.doe@example.com or call 613-555-0199."
    assert types(text) == ["EMAIL", "PHONE"]


def test_credit_card_requires_valid_luhn():
    assert types("card 4111 1111 1111 1111") == ["CREDIT_CARD"]
    assert types("card 4111 1111 1111 1112") == []


def test_canadian_sin_requires_valid_luhn():
    assert types("SIN 046 454 286") == ["CA_SIN"]
    assert types("SIN 046 454 287") == []


def test_us_ssn():
    assert types("SSN 123-45-6789") == ["US_SSN"]


def test_redact_replaces_spans():
    out = redact(
        "Contact jane.doe@example.com, card 4111-1111-1111-1111."
    )
    assert out == "Contact [REDACTED:EMAIL], card [REDACTED:CREDIT_CARD]."


def test_clean_text_unchanged():
    text = "Summarise the Q3 roadmap for the platform team."
    assert detect_pii(text) == []
    assert redact(text) == text


# Additional PII security regression tests


def test_empty_input():
    assert detect_pii("") == []
    assert redact("") == ""


def test_whitespace_only_input():
    text = "   \n\t"
    assert detect_pii(text) == []
    assert redact(text) == text


def test_multiple_pii_types_in_single_prompt():
    text = (
        "Email jane@example.com, "
        "phone 613-555-0199, "
        "card 4111 1111 1111 1111."
    )

    assert types(text) == [
        "EMAIL",
        "PHONE",
        "CREDIT_CARD",
    ]

    result = redact(text)

    assert result == (
        "Email [REDACTED:EMAIL], "
        "phone [REDACTED:PHONE], "
        "card [REDACTED:CREDIT_CARD]."
    )


def test_repeated_email_redaction():
    email = "customer@example.com"
    text = f"Contact {email} or forward the message to {email}."

    result = redact(text)

    assert email not in result
    assert result.count("[REDACTED:EMAIL]") == 2


def test_non_sensitive_numbers_are_preserved():
    text = (
        "Project 2026 has 25 tasks, "
        "3 milestones and 150 users."
    )

    assert detect_pii(text) == []
    assert redact(text) == text


def test_redaction_is_idempotent():
    text = "Contact jane@example.com or call 613-555-0199."

    first_result = redact(text)
    second_result = redact(first_result)

    assert first_result == second_result
    assert "jane@example.com" not in second_result
    assert "613-555-0199" not in second_result
    assert "[REDACTED:EMAIL]" in second_result
    assert "[REDACTED:PHONE]" in second_result
