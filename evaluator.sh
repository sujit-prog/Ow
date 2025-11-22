#!/bin/bash

BASE_URL="http://127.0.0.1:5000/api/"
SCORE=0
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m'

echo "------------------------------------------------"
echo "      FINAL BACKEND CHALLENGE JUDGE"
echo "------------------------------------------------"

echo "--- Step 1: LOGIN ---"

LOGIN_RES=$(curl -s -X POST "$BASE_URL/login" \
    -H "Content-Type: application/json" \
    -d '{"email":"test@admin","password":"admin123"}')

TOKEN=$(echo $LOGIN_RES | grep -o '"token": *"[^"]*"' | cut -d'"' -f4)

if [[ -n "$TOKEN" ]]; then
    echo -e "  [${GREEN}PASS${NC}] Login successful."
    SCORE=$((SCORE + 10))
else
    echo -e "  [${RED}FAIL${NC}] Login failed. Response: $LOGIN_RES"
    exit 1
fi

AUTH_HEADER="Authorization: Bearer $TOKEN"

echo "--- Step 2: POST /api/products ---"
RES=$(curl -s -X POST "$BASE_URL/products" \
    -H "Content-Type: application/json" -H "$AUTH_HEADER" \
    -d '{"name":"Golden Apple", "price": 100, "category":"Fruit"}')

PROD_ID=$(echo $RES | grep -o '"_id": *"[^"]*"' | cut -d'"' -f4)

if [[ -n "$PROD_ID" ]]; then
    echo -e "  [${GREEN}PASS${NC}] Product created."
    SCORE=$((SCORE + 20))
else
    echo -e "  [${RED}FAIL${NC}] Failed to create product."
fi

echo "--- Step 3: GET /api/products ---"
RES=$(curl -s "$BASE_URL/products" -H "$AUTH_HEADER")

if [[ $RES == *"Golden Apple"* ]]; then
    echo -e "  [${GREEN}PASS${NC}] Product listed."
    SCORE=$((SCORE + 20))
else
    echo -e "  [${RED}FAIL${NC}] Product listing failed."
fi

echo "--- Step 4: POST /api/orders ---"

RES2=$(curl -s -X POST "$BASE_URL/products" \
    -H "Content-Type: application/json" -H "$AUTH_HEADER" \
    -d '{"name":"Banana", "price": 50, "category":"Fruit"}')

PROD_ID_2=$(echo $RES2 | grep -o '"_id": *"[^"]*"' | cut -d'"' -f4)

ORDER_RES=$(curl -s -X POST "$BASE_URL/orders" \
    -H "Content-Type: application/json" -H "$AUTH_HEADER" \
    -d "{\"product_ids\": [\"$PROD_ID\", \"$PROD_ID_2\"]}")

if [[ $ORDER_RES == *"150"* ]]; then
    echo -e "  [${GREEN}PASS${NC}] Correct total amount."
    SCORE=$((SCORE + 30))
else
    echo -e "  [${RED}FAIL${NC}] Order calculation wrong."
fi

echo "------------------------------------------------"
echo "FINAL SCORE: $SCORE / 80 (Login + Inventory + Orders)"
echo "------------------------------------------------"

echo "NOTE: Remaining 20 points are for Razorpay endpoint (manual check)."