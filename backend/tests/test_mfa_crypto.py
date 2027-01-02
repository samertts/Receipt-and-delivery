import base64

import pytest

from app.core.config import settings
from app.services.mfa_crypto import (
    decrypt_totp_secret,
    encrypt_totp_secret,
    generate_recovery_codes,
    generate_totp_secret,
    hash_recovery_code,
    matching_totp_step,
    verify_recovery_code,
)


def _set_test_key(monkeypatch):
    monkeypatch.setattr(
        settings,
        "mfa_encryption_key",
        base64.b64encode(b"mfa-test-key-material-32-bytes!!").decode("ascii"),
    )
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "")


def test_totp_secret_has_at_least_160_bits():
    secret = generate_totp_secret()
    assert len(base64.b32decode(secret + "=" * ((8 - len(secret) % 8) % 8))) == 20


def test_totp_matches_rfc6238_sha1_six_digit_vector():
    # RFC 6238 Appendix B, timestamp 59, SHA-1, truncated to six digits.
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert matching_totp_step(secret, "287082", now=59, window=0) == 1


def test_totp_rejects_malformed_and_wrong_codes():
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert matching_totp_step(secret, "12345", now=59) is None
    assert matching_totp_step(secret, "１２３４５６", now=59) is None
    assert matching_totp_step(secret, "000000", now=59, window=0) is None


def test_totp_rejects_window_wider_than_one_step():
    with pytest.raises(ValueError):
        matching_totp_step(generate_totp_secret(), "123456", now=90, window=2)


def test_totp_secret_encryption_round_trip_and_random_nonce(monkeypatch):
    _set_test_key(monkeypatch)
    secret = generate_totp_secret()
    first = encrypt_totp_secret(secret)
    second = encrypt_totp_secret(secret)
    assert first != second
    assert decrypt_totp_secret(first) == secret


def test_totp_secret_encryption_fails_closed_without_key(monkeypatch):
    monkeypatch.setattr(settings, "mfa_encryption_key", "")
    with pytest.raises(RuntimeError):
        encrypt_totp_secret(generate_totp_secret())


def test_totp_secret_tampering_is_rejected(monkeypatch):
    _set_test_key(monkeypatch)
    encrypted = encrypt_totp_secret(generate_totp_secret())
    raw = bytearray(base64.urlsafe_b64decode(encrypted))
    raw[-1] ^= 1
    tampered = base64.urlsafe_b64encode(raw).decode("ascii")
    with pytest.raises(ValueError):
        decrypt_totp_secret(tampered)


def test_totp_secret_wrong_key_is_rejected(monkeypatch):
    _set_test_key(monkeypatch)
    encrypted = encrypt_totp_secret(generate_totp_secret())
    monkeypatch.setattr(
        settings,
        "mfa_encryption_key",
        base64.b64encode(b"different-mfa-key-material-32byt").decode("ascii"),
    )
    with pytest.raises(ValueError):
        decrypt_totp_secret(encrypted)


def test_recovery_codes_are_unique_and_single_hash_verifiable():
    codes = generate_recovery_codes()
    assert len(codes) == 10
    assert len(set(codes)) == 10
    assert all(len(code.replace("-", "")) == 32 for code in codes)
    hashed = hash_recovery_code(codes[0])
    assert verify_recovery_code(codes[0], hashed)
    assert verify_recovery_code(codes[0], hashed)
    assert not verify_recovery_code(codes[1], hashed)
    assert not verify_recovery_code("not-a-code", hashed)


def test_recovery_code_count_is_bounded():
    with pytest.raises(ValueError):
        generate_recovery_codes(0)
    with pytest.raises(ValueError):
        generate_recovery_codes(21)


def test_totp_secret_decrypts_with_previous_key_and_encrypts_with_active_key(monkeypatch):
    old_key = base64.b64encode(b"mfa-old-key-material-32-bytes!!!").decode("ascii")
    new_key = base64.b64encode(b"mfa-new-key-material-32-bytes!!!").decode("ascii")
    secret = generate_totp_secret()

    monkeypatch.setattr(settings, "mfa_encryption_key", old_key)
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "")
    encrypted_with_old_key = encrypt_totp_secret(secret)

    monkeypatch.setattr(settings, "mfa_encryption_key", new_key)
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", old_key)
    assert decrypt_totp_secret(encrypted_with_old_key) == secret

    encrypted_with_new_key = encrypt_totp_secret(secret)
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "")
    assert decrypt_totp_secret(encrypted_with_new_key) == secret
    with pytest.raises(ValueError):
        decrypt_totp_secret(encrypted_with_old_key)


def test_totp_secret_decryption_rejects_invalid_previous_key(monkeypatch):
    _set_test_key(monkeypatch)
    monkeypatch.setattr(settings, "mfa_encryption_key_previous", "not-base64")
    with pytest.raises(RuntimeError, match="MFA_ENCRYPTION_KEY_PREVIOUS"):
        decrypt_totp_secret(encrypt_totp_secret(generate_totp_secret()))
