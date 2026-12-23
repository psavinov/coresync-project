# TLS certificate expiring

Alert: `TlsCertExpiringSoon` (< 14 days, from the blackbox `tls_cert` probe).

1. `echo | openssl s_client -connect <host>:443 -servername <host> 2>/dev/null | openssl x509 -noout -dates -issuer`.
2. Automatic renewal failed: check the ACME client / proxy logs (`$C logs certbot proxy`), the port 80 challenge path
   (`curl http://<host>/.well-known/acme-challenge/x` must reach the proxy: 404, not a redirect or a timeout) and DNS.
   On the Compose host the `certbot` service renews twice a day and the proxy reloads every 12 h
   ([production-host.md](production-host.md)).
3. Renew by hand (`$C exec certbot certbot renew --force-renewal --webroot -w /var/www/acme`, or `$C run --rm certbot
   issue` when names changed), reload the proxy (`$C exec proxy nginx -s reload`), and confirm the probe shows the new
   expiry.
4. Calendar a check 30 days before the next expiry until renewal is proven automatic.
