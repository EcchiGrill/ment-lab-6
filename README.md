# ЛР6 — Комплексний аналіз проєкту з контейнеризованими сервісами

Перевірка маршруту `GET /` проєкту ЛР1 (`proxy => app => db`, на кожний запит `INCR hits` у Redis)
скриптом ЛР2 (Docker SDK + HTTP), веб-сценарієм Zabbix ЛР3 і записом трафіку на хості Docker
під час штатної роботи та трьох збоїв (зупинка proxy, app, db).

Каталоги `lab1`, `lab2`, `lab3` лежать поруч (`../lab1` тощо).

## Файли

```
capture.sh       # dumpcap на lo + br-<lab1-net> + br-<lab3-mon> -> lab6.pcapng
fault.sh         # stop/start одного сервісу з записом часу в results/events.log
zbx_history.py   # історія web.test.* веб-сценарію lr1-app і події тригерів через Zabbix API
results/         # monitoring.csv (скрипт ЛР2), events.log, zabbix-history.txt, журнали сервісів
```

PCAP (`lab6.pcapng`) у репозиторій не додається — подається окремо (див. `.gitignore`).

## Порядок

```bash
L1=../lab1
docker compose -f $L1/docker-compose.yml up -d && docker compose -f $L1/docker-compose.yml ps
docker compose -f ../lab3/docker-compose.yml ps          # Zabbix запущений

# термінал 1 - запис трафіку (Ctrl+C - стоп)
./capture.sh

# термінал 2 - скрипт ЛР2: Docker SDK + GET / кожні 5 с -> results/monitoring.csv
source ../lab2/.venv/bin/activate
python ../lab2/netaudit.py monitor --target lab-host --proxy-url http://127.0.0.1:8080/ \
       --interval 5 --out-dir results

# термінал 3 - досліди (кожен сервіс лежить ~70 с, після запуску ще ~70 с штатної роботи)
./fault.sh proxy
./fault.sh app        # під час зупинки і після запуску: curl -i http://127.0.0.1:8080/
./fault.sh db

# журнали сервісів за час дослідів
docker logs --timestamps --since 30m proxy > results/proxy.log 2>&1
docker logs --timestamps --since 30m db    > results/db.log 2>&1

# історія Zabbix за час дослідів
set -a; . ../lab3/.env; set +a
python zbx_history.py --since "2026-12-02 10:00" --till "2026-12-02 10:30" | tee results/zabbix-history.txt
```

## Фільтри Wireshark

| Фільтр                                                  | Ділянка / подія                                |
| ------------------------------------------------------- | ---------------------------------------------- |
| `http.request.method == "GET" && ip.dst == 172.28.0.30` | клієнт => проксі                               |
| `ip.dst == 172.28.0.20 && tcp.dstport == 8000`          | проксі => застосунок                           |
| `tcp.port == 6379`, `resp`                              | застосунок => БД, команда INCR                 |
| `http.response.code >= 500`                             | відповіді 502 / 503                            |
| `tcp.port == 8080 && tcp.flags.reset == 1`              | відмова опублікованого порту (proxy зупинений) |
| `ip.addr == 172.29.0.10 && http`                        | опитування Zabbix                              |
| `http.user_agent contains "curl"`                       | ручні запити додаткового завдання              |
