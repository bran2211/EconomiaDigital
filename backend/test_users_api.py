#!/usr/bin/env python3
"""Test users API endpoint"""
import requests
import json

# Login
print("=" * 60)
print("🔐 Obteniendo token...")
print("=" * 60)

response = requests.post(
    "http://localhost:8000/auth/login",
    json={"login": "admin", "password": "admin123456"}
)

if response.status_code != 200:
    print(f"❌ Error en login: {response.status_code}")
    print(response.text)
    exit(1)

token = response.json()['tokens']['access_token']
print(f"✅ Token obtenido: {token[:50]}...\n")

# Test users endpoint
print("=" * 60)
print("📋 Probando endpoint /users/")
print("=" * 60)

response = requests.get(
    "http://localhost:8000/users/",
    params={
        "page": 1,
        "limit": 10,
        "order_by": "created_at",
        "order_direction": "desc"
    },
    headers={"Authorization": f"Bearer {token}"}
)

print(f"Status Code: {response.status_code}")
print(f"Response:")
print(json.dumps(response.json(), indent=2, ensure_ascii=False))
