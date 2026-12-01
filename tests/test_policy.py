
import pytest

from gemini_governance import Policy, RiskTier, UseCase


# Existing governance policy tests


def test_loads_tiers_and_registry(policy):
    assert set(policy.tiers) == {
        "low", "medium", "high", "prohibited"
    }

    uc = policy.use_case("support-ticket-summary")

    assert uc.risk_tier == "medium" and uc.approved
    assert policy.tier_for(uc).prompt_pii_action == "redact"


def test_unknown_use_case_raises(policy):
    with pytest.raises(KeyError, match="not registered"):
        policy.use_case("shadow-ai-app")


def test_prohibited_tier_allows_no_models(policy):
    assert policy.tiers["prohibited"].allowed_models == ()


def test_registry_rejects_unknown_tier():
    tier = RiskTier(
        "low",
        ("m",),
        "redact",
        "redact",
        "BLOCK_MEDIUM_AND_ABOVE",
        10,
        False,
    )

    bad = UseCase(
        "x", "", "", "extreme", "internal", True
    )

    with pytest.raises(ValueError, match="unknown risk tier"):
        Policy({"low": tier}, {"x": bad})


# Additional governance policy regression tests


def test_active_risk_tiers_have_allowed_models(policy):
    for tier_name in ("low", "medium", "high"):
        assert policy.tiers[tier_name].allowed_models, (
            f"No approved models configured for {tier_name}"
        )


def test_registered_use_case_resolves_correct_tier(policy):
    use_case = policy.use_case("support-ticket-summary")
    tier = policy.tier_for(use_case)

    assert tier == policy.tiers["medium"]
    assert tier.prompt_pii_action == "redact"


def test_empty_use_case_identifier_rejected(policy):
    with pytest.raises(KeyError, match="not registered"):
        policy.use_case("")


def test_whitespace_use_case_identifier_rejected(policy):
    with pytest.raises(KeyError, match="not registered"):
        policy.use_case("   ")


def test_valid_registry_configuration():
    tier = RiskTier(
        "low",
        ("mock-model",),
        "redact",
        "redact",
        "BLOCK_MEDIUM_AND_ABOVE",
        100,
        False,
    )

    use_case = UseCase(
        "test-use-case",
        "",
        "",
        "low",
        "internal",
        True,
    )

    custom_policy = Policy(
        {"low": tier},
        {"test-use-case": use_case},
    )

    registered = custom_policy.use_case("test-use-case")

    assert registered.approved is True
    assert registered.risk_tier == "low"
    assert custom_policy.tier_for(registered) == tier
    assert "mock-model" in tier.allowed_models


def test_registry_rejects_missing_tier_configuration():
    tier = RiskTier(
        "low",
        ("mock-model",),
        "redact",
        "redact",
        "BLOCK_MEDIUM_AND_ABOVE",
        100,
        False,
    )

    use_case = UseCase(
        "missing-tier-use-case",
        "",
        "",
        "high",
        "internal",
        True,
    )

    with pytest.raises(ValueError, match="unknown risk tier"):
        Policy(
            {"low": tier},
            {"missing-tier-use-case": use_case},
        )
