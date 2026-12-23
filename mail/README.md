# Mail server

Our own outgoing mail server as a container: Postfix sends, OpenDKIM signs. Only needed when no other mail relay is used.

| File | Contents |
|------|----------|
| [`Dockerfile`](Dockerfile) | The image |
| [`entrypoint.sh`](entrypoint.sh) | Fills in the settings and starts both programs; lists the variables |
| [`main.cf`](main.cf) | Postfix configuration |
| [`opendkim.conf`](opendkim.conf) | Signing |

It runs in the `postfix` Compose profile. Test it with [`scripts/check_dkim.sh`](../scripts/check_dkim.sh) (signatures) and [`scripts/check_mail_relay.sh`](../scripts/check_mail_relay.sh)
(strangers can't send through it). In production it also needs DNS records and a host that allows port 25:
[deployment options](../docs/deployment-options.md). The application side is [`backend/src/email_delivery/`](../backend/src/email_delivery/README.md).
