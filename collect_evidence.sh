#!/usr/bin/env bash
set -euo pipefail
mkdir -p evidence
BASE=${BASE:-http://127.0.0.1:8000}
USER_NAME=${DEMO_USER:-root}
: "${DEMO_PASSWORD:?Set DEMO_PASSWORD to your local demo password first}"
JAR=$(mktemp); trap 'rm -f "$JAR"' EXIT
payload=$(python -c 'import json,os; print(json.dumps({"userName":os.getenv("DEMO_USER","root"),"password":os.environ["DEMO_PASSWORD"]}))')
{ echo "curl -c session.cookies -X POST $BASE/djangoapp/login -H 'Content-Type: application/json' -d '<credentials omitted>'"; curl -fsS -c "$JAR" -H 'Content-Type: application/json' -d "$payload" "$BASE/djangoapp/login"; echo; } | tee evidence/loginuser
{ echo "curl -b session.cookies $BASE/djangoapp/logout"; curl -fsS -b "$JAR" "$BASE/djangoapp/logout"; echo; } | tee evidence/logoutuser
failures=0
capture(){
  echo "curl $1" | tee "evidence/$2"
  if curl --fail-with-body -sS "$1" | tee -a "evidence/$2"; then echo; else failures=$((failures+1)); echo "Failed: $2"; fi
}
capture "$BASE/djangoapp/reviews/dealer/15" getdealerreviews
capture "$BASE/djangoapp/get_dealers" getalldealers
capture "$BASE/djangoapp/dealer/1" getdealerbyid
capture "$BASE/djangoapp/get_dealers/Kansas" getdealersbyState
capture "$BASE/djangoapp/get_cars" getallcarmakes
capture "$BASE/djangoapp/analyze/Fantastic%20services" analyzereview
exit "$failures"
