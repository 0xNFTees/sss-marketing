#!/usr/bin/env bash
# Checks the `sendaudit` action of the SSS Booking Apps Script (booking.gs).
# Usage: AUDIT_SEND_SECRET=... TO=you@example.com tools/test_sendaudit.sh
set -u
URL="${AUDIT_SEND_URL:-https://script.google.com/macros/s/AKfycbwTwQV-ncFp-jrIzDDxU_jI-x9FQe_iAQ-yOPyR0cY79-mrhy914IM9KZjVbcLVz2GK/exec}"
post() { curl -sSL -X POST -H 'Content-Type: text/plain;charset=utf-8' --data-binary "$1" "$URL"; echo; }
echo "(a) wrong secret → expect forbidden";      post '{"action":"sendaudit","secret":"wrong","to":"x@example.com","subject":"t","html":"<p>t</p>"}'
echo "(b) missing to → expect invalid_input";    post "{\"action\":\"sendaudit\",\"secret\":\"${AUDIT_SEND_SECRET:-}\",\"subject\":\"t\",\"html\":\"<p>t</p>\"}"
echo "(c) real send → expect ok, email from audit@sss.marketing"
post "{\"action\":\"sendaudit\",\"secret\":\"${AUDIT_SEND_SECRET:-}\",\"to\":\"${TO:-hamza@sss.marketing}\",\"subject\":\"Test — Clinique de l'Île\",\"html\":\"<p>Test du rapport d'audit — Clinique de l'Île</p>\"}"
