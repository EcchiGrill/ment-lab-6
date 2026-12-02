#!/usr/bin/env bash
set -euo pipefail
SVC=${1:?вкажіть сервіс: proxy, app або db}
LOG=results/events.log
mkdir -p results
log() { echo "$(date '+%F %T') $*" | tee -a "$LOG"; }

docker stop "$SVC" >/dev/null && log "STOP  $SVC"
read -rp "$SVC зупинено. Перевірте стан (Docker SDK), запит до проксі й дочекайтесь >=2 опитувань Zabbix. Enter - запуск... "
docker start "$SVC" >/dev/null && log "START $SVC"
