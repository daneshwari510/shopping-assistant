import pytest
from app.agent import redeem_discount, DISCOUNT_CODES, USER_REDEEMED_CODES

@pytest.fixture(autouse=True)
def reset_state():
    """Reset the in-memory state before each test to ensure test isolation."""
    # Clear redeemed codes
    USER_REDEEMED_CODES.clear()

    # Reset discount codes to default test state
    DISCOUNT_CODES.clear()
    DISCOUNT_CODES.update({
        "WELCOME50": {"valid": True, "value": 50},
        "SUMMER20": {"valid": True, "value": 20},
        "EXPIRED10": {"valid": False, "value": 10},
    })

def test_successful_redemption():
    """Verify that a valid code is successfully redeemed."""
    result = redeem_discount("user_123", "WELCOME50")
    assert "Successfully redeemed code WELCOME50 for $50 off!" in result
    assert "WELCOME50" in USER_REDEEMED_CODES["user_123"]

def test_case_insensitivity():
    """Verify that codes are treated case-insensitively."""
    result = redeem_discount("user_456", "welcome50")
    assert "Successfully redeemed code WELCOME50" in result
    assert "WELCOME50" in USER_REDEEMED_CODES["user_456"]

def test_invalid_code():
    """Verify that an unknown code is rejected."""
    result = redeem_discount("user_123", "FAKEDISCOUNT")
    assert "Invalid discount code: FAKEDISCOUNT" in result
    assert "user_123" not in USER_REDEEMED_CODES

def test_expired_code():
    """Verify that an expired code is rejected."""
    result = redeem_discount("user_123", "EXPIRED10")
    assert "Discount code EXPIRED10 is no longer valid" in result
    assert "user_123" not in USER_REDEEMED_CODES

def test_single_use_guardrail():
    """Verify that a user cannot redeem the same code multiple times."""
    # First redemption should succeed
    result1 = redeem_discount("user_999", "SUMMER20")
    assert "Successfully redeemed" in result1

    # Second redemption should fail
    result2 = redeem_discount("user_999", "SUMMER20")
    assert "User user_999 has already redeemed code SUMMER20" in result2

    # Check they can still redeem a different code
    result3 = redeem_discount("user_999", "WELCOME50")
    assert "Successfully redeemed" in result3

def test_isolation_between_users():
    """Verify that different users can redeem the same code."""
    result1 = redeem_discount("alice", "WELCOME50")
    result2 = redeem_discount("bob", "WELCOME50")

    assert "Successfully redeemed" in result1
    assert "Successfully redeemed" in result2
    assert "WELCOME50" in USER_REDEEMED_CODES["alice"]
    assert "WELCOME50" in USER_REDEEMED_CODES["bob"]
