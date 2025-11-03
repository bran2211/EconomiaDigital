#!/usr/bin/env python3
"""
Script para generar claves JWT RSA si no existen.

Este script genera un par de claves RSA (privada y pública) para JWT
si no existen en el directorio especificado.

Uso:
    python scripts/generate_keys.py
    python scripts/generate_keys.py --force  # Regenerar claves existentes
"""

import argparse
import sys
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def generate_rsa_keys(
    private_key_path: Path,
    public_key_path: Path,
    password: str,
    key_size: int = 2048,
    force: bool = False
) -> bool:
    """
    Genera un par de claves RSA.

    Args:
        private_key_path: Ruta donde guardar la clave privada
        public_key_path: Ruta donde guardar la clave pública
        password: Contraseña para encriptar la clave privada
        key_size: Tamaño de la clave en bits (default: 2048)
        force: Si True, sobrescribe claves existentes

    Returns:
        True si se generaron las claves, False si ya existían y no se forzó
    """
    # Verificar si las claves ya existen
    if private_key_path.exists() and public_key_path.exists():
        if not force:
            print(f"✅ Las claves JWT ya existen en:")
            print(f"   - {private_key_path}")
            print(f"   - {public_key_path}")
            print(f"   (Usa --force para regenerarlas)")
            return False
        else:
            print(f"⚠️  Regenerando claves existentes...")

    # Crear directorio si no existe
    private_key_path.parent.mkdir(parents=True, exist_ok=True)
    public_key_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"🔑 Generando par de claves RSA de {key_size} bits...")

    # Generar clave privada
    private_key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=key_size,
    )

    # Serializar clave privada con encriptación
    private_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(password.encode())
    )

    # Obtener clave pública
    public_key = private_key.public_key()

    # Serializar clave pública
    public_pem = public_key.public_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PublicFormat.SubjectPublicKeyInfo
    )

    # Guardar claves
    private_key_path.write_bytes(private_pem)
    public_key_path.write_bytes(public_pem)

    # Establecer permisos restrictivos (solo lectura para owner)
    private_key_path.chmod(0o600)  # rw-------
    public_key_path.chmod(0o644)   # rw-r--r--

    print(f"✅ Claves generadas exitosamente:")
    print(f"   - Clave privada: {private_key_path}")
    print(f"   - Clave pública:  {public_key_path}")
    print(f"   - Permisos privados: 600 (rw-------)")
    print(f"   - Permisos públicos: 644 (rw-r--r--)")

    return True


def main():
    """Función principal."""
    parser = argparse.ArgumentParser(
        description="Genera claves JWT RSA si no existen"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerar claves existentes"
    )
    parser.add_argument(
        "--key-size",
        type=int,
        default=2048,
        help="Tamaño de la clave en bits (default: 2048)"
    )
    parser.add_argument(
        "--keys-dir",
        type=Path,
        default=Path(__file__).parent.parent / "keys",
        help="Directorio donde guardar las claves (default: ../keys)"
    )
    parser.add_argument(
        "--password",
        type=str,
        default="comprafacil2024",
        help="Contraseña para encriptar la clave privada"
    )

    args = parser.parse_args()

    # Rutas de las claves
    private_key_path = args.keys_dir / "private_key.pem"
    public_key_path = args.keys_dir / "public_key.pem"

    try:
        generated = generate_rsa_keys(
            private_key_path=private_key_path,
            public_key_path=public_key_path,
            password=args.password,
            key_size=args.key_size,
            force=args.force
        )

        if generated:
            print("\n📝 IMPORTANTE:")
            print("   - NO commitees las claves en Git")
            print("   - Asegúrate que 'keys/' esté en .gitignore")
            print("   - Guarda backups seguros de las claves")
            print("   - En producción, usa un gestor de secrets")

        return 0

    except Exception as e:
        print(f"❌ Error generando claves: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
