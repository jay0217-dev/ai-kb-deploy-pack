#!/bin/bash
set -e
BASE=${BASE:-http://localhost:8000}
TOKEN=${ADMIN_TOKEN:-change-me-please}
curl -s $BASE/health; echo
curl -s -X POST "$BASE/api/docs/upload?token=$TOKEN" -F "file=@sample_docs/示例-售后政策.txt"; echo
curl -s -X POST $BASE/api/chat -H 'Content-Type: application/json' -d '{"question":"退货后多久退款？"}'; echo
