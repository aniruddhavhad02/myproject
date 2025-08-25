from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import os
import secrets
from typing import Union, Optional
from dotenv import load_dotenv

load_dotenv()

class EncryptionManager:
    """Handles encryption and decryption of sensitive data"""
    
    def __init__(self, master_key: Optional[str] = None):
        self.master_key = master_key or os.getenv("DATABASE_KEY")
        if not self.master_key:
            # Generate a new master key if none provided
            self.master_key = base64.urlsafe_b64encode(os.urandom(32)).decode()
        
        # Derive encryption key from master key
        self.fernet = self._create_fernet_key(self.master_key)
    
    def _create_fernet_key(self, password: str, salt: Optional[bytes] = None) -> Fernet:
        """Create a Fernet encryption key from password"""
        if salt is None:
            # Use a fixed salt for consistent key generation
            # In production, you might want to store this salt separately
            salt = b'cherish_cloud_salt_12345'  # 32 bytes
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return Fernet(key)
    
    def encrypt(self, data: Union[str, bytes]) -> str:
        """Encrypt data and return base64 encoded string"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        
        encrypted_data = self.fernet.encrypt(data)
        return base64.urlsafe_b64encode(encrypted_data).decode('utf-8')
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt base64 encoded string and return original data"""
        try:
            encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode('utf-8'))
            decrypted_data = self.fernet.decrypt(encrypted_bytes)
            return decrypted_data.decode('utf-8')
        except Exception as e:
            raise ValueError(f"Failed to decrypt data: {str(e)}")
    
    def encrypt_json(self, data: dict) -> str:
        """Encrypt JSON data"""
        import json
        json_str = json.dumps(data, ensure_ascii=False)
        return self.encrypt(json_str)
    
    def decrypt_json(self, encrypted_data: str) -> dict:
        """Decrypt JSON data"""
        import json
        decrypted_str = self.decrypt(encrypted_data)
        return json.loads(decrypted_str)
    
    def generate_salt(self) -> str:
        """Generate a random salt for additional security"""
        return base64.urlsafe_b64encode(os.urandom(32)).decode()
    
    def hash_sensitive_data(self, data: str, salt: Optional[str] = None) -> tuple:
        """Hash sensitive data with salt (for non-reversible hashing)"""
        if salt is None:
            salt = self.generate_salt()
        
        # Use PBKDF2 for hashing
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt.encode(),
            iterations=100000,
            backend=default_backend()
        )
        
        hashed = base64.urlsafe_b64encode(kdf.derive(data.encode())).decode()
        return hashed, salt
    
    def verify_hashed_data(self, data: str, hashed_data: str, salt: str) -> bool:
        """Verify hashed data"""
        try:
            verification_hash, _ = self.hash_sensitive_data(data, salt)
            return verification_hash == hashed_data
        except Exception:
            return False

class SecureStorage:
    """Secure storage wrapper for sensitive data"""
    
    def __init__(self, encryption_manager: EncryptionManager):
        self.encryption_manager = encryption_manager
    
    def store_memory_content(self, content: str, user_id: str) -> str:
        """Store encrypted memory content"""
        # Add user-specific context to encryption
        contextual_content = {
            "user_id": user_id,
            "content": content,
            "timestamp": str(os.urandom(16).hex())  # Random nonce
        }
        return self.encryption_manager.encrypt_json(contextual_content)
    
    def retrieve_memory_content(self, encrypted_content: str, user_id: str) -> str:
        """Retrieve and decrypt memory content"""
        try:
            contextual_content = self.encryption_manager.decrypt_json(encrypted_content)
            
            # Verify user context
            if contextual_content.get("user_id") != user_id:
                raise ValueError("Invalid user context for memory")
            
            return contextual_content["content"]
        except Exception as e:
            raise ValueError(f"Failed to retrieve memory content: {str(e)}")
    
    def store_file_data(self, file_data: bytes, metadata: dict) -> str:
        """Store encrypted file data with metadata"""
        combined_data = {
            "metadata": metadata,
            "data": base64.b64encode(file_data).decode('utf-8')
        }
        return self.encryption_manager.encrypt_json(combined_data)
    
    def retrieve_file_data(self, encrypted_data: str) -> tuple:
        """Retrieve file data and metadata"""
        try:
            combined_data = self.encryption_manager.decrypt_json(encrypted_data)
            file_data = base64.b64decode(combined_data["data"].encode('utf-8'))
            metadata = combined_data["metadata"]
            return file_data, metadata
        except Exception as e:
            raise ValueError(f"Failed to retrieve file data: {str(e)}")

# Global encryption manager instance
encryption_manager = EncryptionManager()
secure_storage = SecureStorage(encryption_manager)

# Utility functions
def generate_master_key() -> str:
    """Generate a new master encryption key"""
    return base64.urlsafe_b64encode(os.urandom(32)).decode()

def create_user_specific_encryptor(user_id: str, master_key: str) -> EncryptionManager:
    """Create user-specific encryption manager"""
    user_specific_key = f"{master_key}_{user_id}"
    return EncryptionManager(user_specific_key)

def secure_delete_key(key_data: str) -> None:
    """Securely delete key data from memory"""
    # Overwrite the string data (limited effectiveness in Python)
    for i in range(len(key_data)):
        key_data = key_data[:i] + '0' + key_data[i+1:]
    del key_data

if __name__ == "__main__":
    manager = EncryptionManager()
    secret = "Hello Cherish Cloud!"
    encrypted = manager.encrypt(secret)
    print("Encrypted:", encrypted)
    decrypted = manager.decrypt(encrypted)
    print("Decrypted:", decrypted)
