from typing import Set

from passlib.context import CryptContext

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Store invalidated tokens in memory (in production, use Redis)
_blacklisted_tokens: Set[str] = set()


class AuthService:
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash"""
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def get_password_hash(password: str) -> str:
        """Hash password"""
        return pwd_context.hash(password)

    @staticmethod
    def blacklist_token(jti: str) -> None:
        """Add token to blacklist (logout)"""
        _blacklisted_tokens.add(jti)

    @staticmethod
    def is_token_blacklisted(jti: str) -> bool:
        """Check if token is blacklisted"""
        return jti in _blacklisted_tokens

    @staticmethod
    def clear_blacklist() -> None:
        """Clear blacklist (for testing)"""
        global _blacklisted_tokens
        _blacklisted_tokens = set()


auth_service = AuthService()