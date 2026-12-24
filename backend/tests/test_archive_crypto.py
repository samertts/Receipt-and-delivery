from __future__ import annotations

import base64
import os

import pytest

from app.services.archive_crypto import (
    ArchiveEncryptionError,
    decrypt_archive_bytes,
    encrypt_archive_bytes,
    is_encrypted_archive,
)


KEY = base64.urlsafe_b64encode(bytes(range(32))).decode("ascii")


def test_archive_encryption_round_trip_and_storage_marker():
    plaintext = b"%PDF-1.4 private official order"
    encrypted = encrypt_archive_bytes(
        plaintext, encoded_key=KEY, storage_name="order-1.pdf"
    )
    assert is_encrypted_archive(encrypted)
    assert plaintext not in encrypted
    assert decrypt_archive_bytes(
        encrypted, encoded_key=KEY, storage_name="order-1.pdf"
    ) == plaintext


def test_archive_encryption_authenticates_ciphertext_and_storage_name():
    encrypted = encrypt_archive_bytes(b"secret", encoded_key=KEY, storage_name="one.pdf")
    tampered = encrypted[:-1] + bytes([encrypted[-1] ^ 1])
    with pytest.raises(ArchiveEncryptionError):
        decrypt_archive_bytes(tampered, encoded_key=KEY, storage_name="one.pdf")
    with pytest.raises(ArchiveEncryptionError):
        decrypt_archive_bytes(encrypted, encoded_key=KEY, storage_name="two.pdf")


def test_archive_encryption_rejects_invalid_keys_and_plaintext():
    with pytest.raises(ArchiveEncryptionError):
        encrypt_archive_bytes(b"secret", encoded_key="bad", storage_name="one.pdf")
    with pytest.raises(ArchiveEncryptionError):
        decrypt_archive_bytes(b"plain", encoded_key=KEY, storage_name="one.pdf")
