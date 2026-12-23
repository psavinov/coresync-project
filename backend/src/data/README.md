# Data files

Lists the code reads at runtime. Both are generated: don't edit them by hand.

| File | Used for | Refresh with |
|------|----------|--------------|
| [`common_passwords.sha1`](common_passwords.sha1) | Refusing known leaked passwords | [`backend/scripts/build_password_blocklist.py`](../../scripts/build_password_blocklist.py) |
| [`disposable_domains.txt`](disposable_domains.txt) | Refusing throwaway email domains | [`backend/scripts/update_disposable_domains.py`](../../scripts/update_disposable_domains.py) |
