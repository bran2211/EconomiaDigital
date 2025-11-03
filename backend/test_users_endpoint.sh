#!/bin/bash
# Test users endpoint

# Get token
echo "Obteniendo token..."
TOKEN=$(curl -s -X POST http://localhost:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"login": "admin", "password": "admin123456"}' \
  | python3 -c "import sys, json; print(json.load(sys.stdin)['tokens']['access_token'])")

echo "Token obtenido"
echo ""

# Test users endpoint
echo "Probando endpoint /users/..."
curl -s "http://localhost:8000/users/?page=1&limit=10&order_by=created_at&order_direction=desc" \
  -H "Authorization: Bearer $TOKEN" \
  | python3 -m json.tool | head -50
