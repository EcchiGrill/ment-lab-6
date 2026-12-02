#!/usr/bin/env bash
set -euo pipefail
br() { echo "br-$(docker network inspect -f '{{.Id}}' "$1" | cut -c1-12)"; }
BR1=$(br lab1-net)
BR3=$(br lab3-mon)
OUT=${1:-lab6.pcapng}
FILTER="tcp port 8080 or tcp port 80 or tcp port 8000 or tcp port 6379"
echo "Інтерфейси: lo, $BR1 (lab1-net), $BR3 (lab3-mon) -> $OUT"
echo "Фільтр захоплення: $FILTER"

if id -nG | grep -qw wireshark; then
    dumpcap -f "$FILTER" -i lo -i "$BR1" -i "$BR3" -w "$OUT" || true
else
    TMP="/tmp/$(basename "$OUT")"
    sudo rm -f "$TMP"
    sudo dumpcap -f "$FILTER" -i lo -i "$BR1" -i "$BR3" -w "$TMP" || true
    sudo chown "$USER": "$TMP"
    mv "$TMP" "$OUT"
fi
ls -l "$OUT"
