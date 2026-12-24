from __future__ import annotations

import base64
import json

import pytest

from app.services.administrative_order_encryption import (
    EncryptedDocumentIntegrityError,
    EncryptionConfigurationError,
    decrypt_document,
    encrypt_document,
)


def _key(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def _keyring(**keys: bytes) -> str:
    return json.dumps({key_id: _key(key) for key_id, key in keys.items()})


def _context():
    return {
        "document_id": "7c8dcb4a-1c6e-4a42-91e6-7f0c8f4fcd21",
        "target_type": "employee",
        "target_id": "6a6fce62-2c28-4e2b-ae31-76b6a3d15e41",
    }


def test_aes_gcm_archive_round_trip_and_metadata_binding():
    plaintext = b"%PDF-1.4 synthetic official order"
    keys = _keyring(v1=b"a" * 32)
    context = _context()

    encrypted, key_id = encrypt_document(
        plaintext,
        **context,
        serialized_keys=keys,
        active_key_id="v1",
    )

    assert encrypted.startswith(b"BLSA")
    assert encrypted != plaintext
    assert key_id == "v1"
    assert decrypt_document(
        encrypted,
        **context,
        serialized_keys=keys,
        active_key_id="v1",
    ) == plaintext

    wrong_context = {**context, "target_id": "differently-scoped-organization"}
    with pytest.raises(EncryptedDocumentIntegrityError):
        decrypt_document(
            encrypted,
            **wrong_context,
            serialized_keys=keys,
            active_key_id="v1",
        )


def test_ciphertext_tampering_fails_authentication():
    plaintext = b"private administrative order"
    keys = _keyring(v1=b"b" * 32)
    context = _context()
    encrypted, _ = encrypt_document(
        plaintext,
        **context,
        serialized_keys=keys,
        active_key_id="v1",
    )
    tampered = bytearray(encrypted)
    tampered[-1] ^= 0x01

    with pytest.raises(EncryptedDocumentIntegrityError, match="authentication"):
        decrypt_document(
            bytes(tampered),
            **context,
            serialized_keys=keys,
            active_key_id="v1",
        )


def test_key_rotation_keeps_old_key_for_existing_documents():
    context = _context()
    plaintext = b"legacy encrypted order"
    old_keyring = _keyring(v1=b"c" * 32)
    encrypted_old, old_id = encrypt_document(
        plaintext,
        **context,
        serialized_keys=old_keyring,
        active_key_id="v1",
    )

    rotated_keyring = _keyring(v1=b"c" * 32, v2=b"d" * 32)
    encrypted_new, new_id = encrypt_document(
        b"new order",
        **context,
        serialized_keys=rotated_keyring,
        active_key_id="v2",
    )

    assert old_id == "v1"
    assert new_id == "v2"
    assert decrypt_document(
        encrypted_old,
        **context,
        serialized_keys=rotated_keyring,
        active_key_id="v2",
    ) == plaintext
    assert decrypt_document(
        encrypted_new,
        **context,
        serialized_keys=rotated_keyring,
        active_key_id="v2",
    ) == b"new order"

    with pytest.raises(EncryptionConfigurationError, match="required"):
        decrypt_document(
            encrypted_old,
            **context,
            serialized_keys=_keyring(v2=b"d" * 32),
            active_key_id="v2",
        )


def test_invalid_keyring_and_wrong_key_size_fail_closed():
    context = _context()
    with pytest.raises(EncryptionConfigurationError):
        encrypt_document(
            b"document",
            **context,
            serialized_keys="not-json",
            active_key_id="v1",
        )
    with pytest.raises(EncryptionConfigurationError, match="32 bytes"):
        encrypt_document(
            b"document",
            **context,
            serialized_keys=_keyring(v1=b"short"),
            active_key_id="v1",
        )
