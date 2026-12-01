#!/usr/bin/env bash
# Network timing of the API path from the EC2 instance (Networks course evidence).
# For each API host: DNS lookup, TCP connect, TLS handshake, time to first byte, total; plus the TLS version,
# the remote IP and the HTTP status. No API key is sent: an unauthenticated GET returns 401/404, which is
# enough to time DNS -> TCP -> TLS -> HTTP. Output: results/network/net_timing.csv (5 repetitions per host).
# usage (from ~/vul4py):  bash scripts/net_timing.sh
set -u
OUT=results/network/net_timing.csv
mkdir -p "$(dirname "$OUT")"
HOSTS="https://api.openai.com/v1/models https://api.anthropic.com/v1/models https://api.deepseek.com/models https://api.github.com/advisories"
[ -f "$OUT" ] || echo "utc,url,remote_ip,http_version,tls_ok,status,dns_ms,tcp_ms,tls_ms,ttfb_ms,total_ms" > "$OUT"
for u in $HOSTS; do
  for i in 1 2 3 4 5; do
    curl -s -o /dev/null --max-time 20 -w "%{remote_ip},%{http_version},%{ssl_verify_result},%{http_code},%{time_namelookup},%{time_connect},%{time_appconnect},%{time_starttransfer},%{time_total}\n" "$u" |
    awk -F, -v t="$(date -u +%FT%TZ)" -v u="$u" '{printf "%s,%s,%s,%s,%s,%s,%.1f,%.1f,%.1f,%.1f,%.1f\n",t,u,$1,$2,($3==0?"yes":"no"),$4,$5*1000,($6-$5)*1000,($7-$6)*1000,($8-$7)*1000,$9*1000}' >> "$OUT"
    sleep 1
  done
done
echo "== resolver and route"; resolvectl status 2>/dev/null | grep -m2 "DNS Servers" || grep nameserver /etc/resolv.conf
for h in api.openai.com api.anthropic.com; do echo "== $h"; dig +short "$h" | head -3; done
echo "== TLS of api.openai.com"; echo | openssl s_client -connect api.openai.com:443 -servername api.openai.com 2>/dev/null | grep -E "Protocol|Cipher is" | head -2
echo "== medians (ms): dns tcp tls ttfb total"
python3 - "$OUT" <<'PY'
import csv,sys,statistics as s,collections
d=collections.defaultdict(list)
for r in csv.DictReader(open(sys.argv[1])): d[r['url'].split('/')[2]].append(r)
for h,rs in d.items():
    m=lambda k: s.median(float(r[k]) for r in rs)
    print(f"{h:22s} n={len(rs)} dns={m('dns_ms'):6.1f} tcp={m('tcp_ms'):6.1f} tls={m('tls_ms'):6.1f} ttfb={m('ttfb_ms'):6.1f} total={m('total_ms'):6.1f} status={rs[-1]['status']} ip={rs[-1]['remote_ip']}")
PY
