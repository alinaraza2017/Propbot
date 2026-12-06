#!/bin/sh
# Creates a self-signed certificate for the local demo when none is mounted (D13).
set -e
if [ ! -f /etc/nginx/certs/propbot.crt ]; then
  mkdir -p /etc/nginx/certs
  openssl req -x509 -nodes -newkey rsa:2048 -days 825 \
    -subj "/CN=localhost" -addext "subjectAltName=DNS:localhost,IP:127.0.0.1" \
    -keyout /etc/nginx/certs/propbot.key -out /etc/nginx/certs/propbot.crt
fi
