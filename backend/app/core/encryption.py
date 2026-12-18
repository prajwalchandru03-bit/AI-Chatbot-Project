from cryptography.fernet import Fernet, InvalidToken
from app.config import settings
import base64
import logging

logger = logging.getLogger(__name__)

# Ensure valid Fernet key
try:
    _fernet = Fernet(settings.FERNET_KEY.encode())
except Exception as e:
    logger.warning("Invalid FERNET_KEY in config, generating temporary fallback key: %s", e)
    _temp_key = Fernet.generate_key()
    _fernet = Fernet(_temp_key)

def encrypt_field(plaintext: str) -> str:
    """Encrypt a sensitive health string using Fernet symmetric encryption."""
    if not plaintext:
        return ""
    try:
        encrypted_bytes = _fernet.encrypt(plaintext.encode("utf-8"))
        return encrypted_bytes.decode("utf-8")
    except Exception as e:
        logger.error("Encryption error: %s", e)
        raise e

def decrypt_field(ciphertext: str) -> str:
    """Decrypt a Fernet ciphertext back to plaintext. Return empty string on null."""
    if not ciphertext:
        return ""
    try:
        decrypted_bytes = _fernet.decrypt(ciphertext.encode("utf-8"))
        return decrypted_bytes.decode("utf-8")
    except InvalidToken:
        logger.warning("InvalidToken while decrypting field, returning raw or empty string")
        return ciphertext
    except Exception as e:
        logger.error("Decryption error: %s", e)
        return ""
