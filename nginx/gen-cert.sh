#!/bin/sh
set -eu
cd "$(dirname "$0")"
host=${1:-localhost}
case "$host" in
  *:*) san="IP:$host" ;;
  *[!0-9.]*|localhost) san="DNS:$host" ;;
  *) san="IP:$host" ;;
esac
mkdir -p certs
umask 077
openssl req -x509 -newkey rsa:2048 -sha256 -nodes -days 90 \
  -keyout certs/tls.key -out certs/tls.crt -subj "/CN=$host" \
  -addext "subjectAltName=$san"
cat > certs/https.conf <<'NGINX'
listen 443 ssl;
ssl_certificate /etc/nginx/certs/tls.crt;
ssl_certificate_key /etc/nginx/certs/tls.key;
if ($scheme = http) { return 308 https://$host$request_uri; }
NGINX
