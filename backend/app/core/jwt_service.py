import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from jose import jwt

from app.core.config import settings


class JWTService:
    def __init__(self):
        self._load_keys()

    def _generate_keys_if_not_exist(self) -> None:
        """Genera claves RSA si no existen (para desarrollo/Docker)"""
        private_key_path = Path(settings.jwt_private_key_path)
        public_key_path = Path(settings.jwt_public_key_path)

        if private_key_path.exists() and public_key_path.exists():
            return

        print("⚠️  Claves JWT no encontradas. Generando nuevas claves...")

        # Crear directorio si no existe
        private_key_path.parent.mkdir(parents=True, exist_ok=True)

        # Generar clave privada RSA
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        # Serializar clave privada con encriptación
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(
                settings.jwt_private_key_password.encode()
            )
        )

        # Obtener y serializar clave pública
        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        # Guardar claves
        private_key_path.write_bytes(private_pem)
        public_key_path.write_bytes(public_pem)

        # Establecer permisos restrictivos
        try:
            private_key_path.chmod(0o600)
            public_key_path.chmod(0o644)
        except Exception:
            pass  # En Windows puede fallar

        print(f"✅ Claves JWT generadas en {private_key_path.parent}")

    def _load_keys(self) -> None:
        """Load RSA private and public keys"""
        # Generar claves si no existen
        self._generate_keys_if_not_exist()

        with open(settings.jwt_private_key_path, "rb") as f:
            self.private_key = serialization.load_pem_private_key(
                f.read(),
                password=settings.jwt_private_key_password.encode(),
            )

        with open(settings.jwt_public_key_path, "rb") as f:
            self.public_key = serialization.load_pem_public_key(f.read())

    def create_access_token(self, subject: str, expires_delta: Optional[timedelta] = None) -> str:
        """Create access token"""
        if expires_delta:
            expire = datetime.now(timezone.utc) + expires_delta
        else:
            expire = datetime.now(timezone.utc) + timedelta(
                minutes=settings.jwt_access_token_expire_minutes
            )

        payload = {
            "sub": subject,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "jti": str(uuid.uuid4()),
            "type": "access",
        }

        private_key_pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )

        return jwt.encode(payload, private_key_pem, algorithm=settings.jwt_algorithm)

    def create_refresh_token(self, subject: str) -> str:
        """Create refresh token (longer expiration)"""
        expire = datetime.now(timezone.utc) + timedelta(days=30)

        payload = {
            "sub": subject,
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "jti": str(uuid.uuid4()),
            "type": "refresh",
        }

        private_key_pem = self.private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption()
        )

        return jwt.encode(payload, private_key_pem, algorithm=settings.jwt_algorithm)

    def verify_token(self, token: str) -> Dict[str, Any]:
        """Verify and decode JWT token"""
        public_key_pem = self.public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        payload = jwt.decode(token, public_key_pem, algorithms=[settings.jwt_algorithm])
        return payload

    def get_token_payload(self, token: str) -> Optional[Dict[str, Any]]:
        """Get token payload without verification (for debugging)"""
        try:
            return self.verify_token(token)
        except Exception:
            return None

    def is_token_expired(self, token: str) -> bool:
        """Check if token is expired"""
        try:
            payload = self.verify_token(token)
            exp = payload.get("exp")
            if exp:
                return datetime.fromtimestamp(exp, tz=timezone.utc) < datetime.now(timezone.utc)
            return True
        except Exception:
            return True


jwt_service = JWTService()