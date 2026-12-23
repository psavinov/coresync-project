# OWASP ASVS 5.0 Level 2 self-assessment

I-13.15, plans/13 §13.4. **Reviewed** (every cited control re-checked against the code; owner delegated the review) against ASVS **5.0.0** (official `…_en.flat.json` from
github.com/OWASP/ASVS), every Level 1 and Level 2 requirement (253). Input: the threat model
(`docs/security/threat-model.md`) and the code. Re-run with every major feature (social, billing, public API)
and at least yearly; requirement texts are shortened, the ASVS document is authoritative.

Status: ✅ met (evidence cited) · 🟨 partial · ❌ gap · N/A feature not present. Every 🟨/❌ names its tracking
item: a bug `B-NNN` (plans/…/Bugs) or a planned task `I-xx.yy`.

**Summary:** ✅ 158 · 🟨 39 · ❌ 0 · N/A 56.

## Gaps and where they're tracked

| Gap | ASVS | Tracked in |
|-----|------|------------|
| API responses cacheable by browsers/proxies | V14.2.2, V14.3.2 | **B-021** ✅ fixed |
| Logins / denied access not logged as security events | V16.3.1, V16.3.2 | **B-021** ✅ fixed (same commit) |
| Access JWT without `aud` / type claim | V9.2.2–4 | **B-022** ✅ fixed |
| Passwords capped at 72 bytes (~36 Cyrillic characters) | V6.2.8, V6.2.9 | **B-023** ✅ fixed |
| Refresh cookie without `__Secure-` / `__Host-` prefix | V3.3.1, V3.3.3 | **B-024** ✅ fixed (`__Secure-`; `__Host-` declined to keep `Path=/auth`) |
| No session inactivity timeout | V7.1.1, V7.3.1 | **B-025** closed: accepted by owner decision (threat model A23) |
| No product-specific password word list | V6.1.2, V6.2.11 | **B-026** ✅ fixed |
| JSON-body ids reach Mongo filters before a type check | V1.2.4, V15.3.5 | **B-027** ✅ fixed |
| Mongo/Redis without auth or TLS on the internal network | V12.3.x, V13.2.x | **B-028** ✅ auth fixed; TLS documented for production (V12.3.x stays 🟨) |
| No `Clear-Site-Data` on logout | V14.3.1 | **B-029** ✅ fixed |
| No MFA (users, then required for staff) | V6.3.3, V6.4.4, V6.5 | I-13.04, I-13.05 ✅ fixed |
| No re-authentication for email change | V7.5.1 | I-13.06 (+ I-07.08) ✅ fixed; V7.5.2 stays 🟨 |
| Admins can't end a user's sessions; no admin audit log | V7.4.5 | ✅ **SF-005** fixed (audit log: I-07.09) |
| Authorization matrix and field rules undocumented | V8.1.1, V8.1.2 | I-07.02, I-07.09 ✅ matrix; V8.1.2 stays 🟨 |
| Per-user quotas on CRUD | V2.3.2, V2.4.1 | I-07.06 |
| Smaller documentation gaps (limits list, log inventory, data classification, remediation time frames, outbound allowlist) | V2.1.2–3, V11.1.x, V13.1.1, V14.1.x, V15.1.1/3, V16.1.1 | follow-up doc pass with I-12.20 runbooks review |
| Accepted for beta: secrets in env vars (no vault), logs on the same host, no Mongo transactions for multi-document writes, no Google `nonce`, `requests` following redirects on fixed hosts | V13.3.1, V16.4.3, V2.3.3, V10.5.1, V15.3.2 | revisit at production hosting |

## V1 Encoding and Sanitization

### V1.1 Encoding and Sanitization Architecture

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V1.1.1 | 2 | Input is decoded or unescaped into a canonical form only once, it is only decoded when encoded data in that form is expected, and that this is done before… | ✅ | JSON bodies parsed once by Flask (`util/http.json_body`); no manual URL/HTML decoding before validation. |
| V1.1.2 | 2 | The application performs output encoding and escaping either as a final step before being used by the interpreter for which it is intended or by the… | ✅ | Escaping happens at the sink: React text rendering, Jinja/MJML autoescape for email, PyMongo BSON. |

### V1.2 Injection Prevention

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V1.2.1 | 1 | Output encoding for an HTTP response, HTML document, or XML document is relevant for the context required, such as encoding the relevant characters for HTML… | ✅ | API returns JSON only; SPA renders through React (no `dangerouslySetInnerHTML` in `src/`); email templates autoescape. |
| V1.2.2 | 1 | When dynamically building URLs, untrusted data is encoded according to its context (e.g., URL encoding or base64url encoding for query or path parameters).… | ✅ | FE URLs contain only server-issued ULIDs, numbers and ISO dates (no free text in paths or queries, `util/api/*.api.js`); BE email links are fixed templates with url-safe tokens. |
| V1.2.3 | 1 | Output encoding or escaping is used when dynamically building JavaScript content (including JSON), to avoid changing the message or document structure (to… | ✅ | JSON produced by `json.dumps`/`jsonify`; no inline scripts (CSP without `unsafe-inline`). |
| V1.2.4 | 1 | Data selection or database queries (e.g., SQL, HQL, NoSQL, Cypher) use parameterized queries, ORMs, entity frameworks, or are otherwise protected from SQL… | ✅ | PyMongo with dict filters, no `$where`/string queries. Ids from JSON bodies pass `util/http.body_id` (plain string, no `$` prefix) before any filter, and every query is scoped by `user_id` (B-027). |
| V1.2.5 | 1 | The application protects against OS command injection and that operating system calls use parameterized OS queries or use contextual command line output… | ✅ | No shell or subprocess calls in the app (`backend/src`). |
| V1.2.6 | 2 | The application protects against LDAP injection vulnerabilities, or that specific security controls to prevent LDAP injection have been implemented. | N/A | No LDAP. |
| V1.2.7 | 2 | The application is protected against XPath injection attacks by using query parameterization or precompiled queries. | N/A | No XPath. |
| V1.2.8 | 2 | LaTeX processors are configured securely (such as not using the "--shell-escape" flag) and an allowlist of commands is used to prevent LaTeX injection attacks. | N/A | No LaTeX. |
| V1.2.9 | 2 | The application escapes special characters in regular expressions (typically using a backslash) to prevent them from being misinterpreted as metacharacters. | ✅ | No regexes built from user input (search uses exact fields). |

### V1.3 Sanitization

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V1.3.1 | 1 | All untrusted HTML input from WYSIWYG editors or similar is sanitized using a well-known and secure HTML sanitization library or framework feature. | N/A | No rich-text/HTML input; all user text is plain text. |
| V1.3.2 | 1 | The application avoids the use of eval() or other dynamic code execution features such as Spring Expression Language (SpEL). Where there is no alternative,… | ✅ | No `eval`/`new Function` (CSP blocks `unsafe-eval`); no `pickle`/unsafe YAML in the BE. |
| V1.3.3 | 2 | Data being passed to a potentially dangerous context is sanitized beforehand to enforce safety measures, such as only allowing characters which are safe for… | ✅ | User text only goes to React text nodes, email templates (autoescaped) and JSON. |
| V1.3.4 | 2 | User-supplied Scalable Vector Graphics (SVG) scriptable content is validated or sanitized to contain only tags and attributes (such as draw graphics) that… | N/A | No user-supplied SVG. |
| V1.3.5 | 2 | The application sanitizes or disables user-supplied scriptable or expression template language content, such as Markdown, CSS or XSL stylesheets, BBCode, or… | N/A | No user Markdown/CSS/templates. |
| V1.3.6 | 2 | The application protects against Server-side Request Forgery (SSRF) attacks, by validating untrusted data against an allowlist of protocols, domains, paths… | ✅ | Outbound calls only to fixed hosts (Google token verification, Facebook Graph `GRAPH_API`, SMTP/IMAP from config); no user-supplied URLs are fetched. |
| V1.3.7 | 2 | The application protects against template injection attacks by not allowing templates to be built based on untrusted input. Where there is no alternative,… | ✅ | Email templates are files compiled at build time (MJML); user data only as escaped variables. |
| V1.3.8 | 2 | The application appropriately sanitizes untrusted input before use in Java Naming and Directory Interface (JNDI) queries and that JNDI is configured… | N/A | No JNDI. |
| V1.3.9 | 2 | The application sanitizes content before it is sent to memcache to prevent injection attacks. | N/A | No memcache; Redis keys are built from hashes/ids, not raw input. |
| V1.3.10 | 2 | Format strings which might resolve in an unexpected or malicious way when used are sanitized before being processed. | ✅ | No `%`/`format` on user-controlled format strings; logging uses lazy `%s` args. |
| V1.3.11 | 2 | The application sanitizes user input before passing to mail systems to protect against SMTP or IMAP injection. | ✅ | Mail sent via `email.message.EmailMessage` (header folding/validation); recipients come from verified account emails; subjects are templates. |

### V1.4 Memory, String, and Unmanaged Code

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V1.4.1 | 2 | The application uses memory-safe string, safer memory copy and pointer arithmetic to detect or prevent stack, buffer, or heap overflows. | N/A | Python and JavaScript are memory-safe; no native extensions of our own. |
| V1.4.2 | 2 | Sign, range, and input validation techniques are used to prevent integer overflows. | N/A | Python and JavaScript are memory-safe; no native extensions of our own. |
| V1.4.3 | 2 | Dynamically allocated memory and resources are released, and that references or pointers to freed memory are removed or set to null to prevent dangling… | N/A | Python and JavaScript are memory-safe; no native extensions of our own. |

### V1.5 Safe Deserialization

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V1.5.1 | 1 | The application configures XML parsers to use a restrictive configuration and that unsafe features such as resolving external entities are disabled to… | ✅ | XML is not parsed except ARF/DSN mail parts via the stdlib `email` package (no XML entity resolution). |
| V1.5.2 | 2 | Deserialization of untrusted data enforces safe input handling, such as using an allowlist of object types or restricting client-defined object types, to… | ✅ | Only JSON deserialisation into dicts, then Pydantic models; no pickle/object deserialisation. |

## V2 Validation and Business Logic

### V2.1 Validation and Business Logic Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V2.1.1 | 1 | The application's documentation defines input validation rules for how to check the validity of data items against an expected structure. This could be… | ✅ | Validation rules live in Pydantic models (`db/model/*`) and are mirrored to the FE as error codes (I-01.10, `docs/api`). |
| V2.1.2 | 2 | The application's documentation defines how to validate the logical and contextual consistency of combined data items, such as checking that suburb and ZIP… | 🟨 | _withheld: open item_ |
| V2.1.3 | 2 | Expectations for business logic limits and validations are documented, including both per-user and globally across the application. | 🟨 | _withheld: open item_ |

### V2.2 Input Validation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V2.2.1 | 1 | Input is validated to enforce business or functional expectations for that input. This should either use positive validation against an allow list of… | ✅ | Pydantic models with types, lengths, ranges and enums on every create/update. |
| V2.2.2 | 1 | The application is designed to enforce input validation at a trusted service layer. While client-side validation improves usability and should be… | ✅ | All validation is server-side; FE validation (I-04.12) is UX only. |
| V2.2.3 | 2 | The application ensures that combinations of related data items are reasonable according to the pre-defined rules. | ✅ | Ownership and consistency checks on linked items (BE-14: value/goal/action must belong to the user and be active). |

### V2.3 Business Logic Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V2.3.1 | 1 | The application will only process business logic flows for the same user in the expected sequential step order and without skipping steps. | ✅ | Multi-step flows are enforced server-side: email change needs the confirm token (B-018), reset needs the emailed token, onboarding state is per step (`PUT /onboarding`). |
| V2.3.2 | 2 | Business logic limits are implemented per the application's documentation to avoid business logic flaws being exploited. | 🟨 | _withheld: open item_ |
| V2.3.3 | 2 | Transactions are being used at the business logic level such that either a business logic operation succeeds in its entirety or it is rolled back to the… | 🟨 | _withheld: open item_ |
| V2.3.4 | 2 | Business logic level locking mechanisms are used to ensure that limited quantity resources (such as theater seats or delivery slots) cannot be double-booked… | N/A | No limited-quantity resources. |

### V2.4 Anti-automation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V2.4.1 | 2 | Anti-automation controls are in place to protect against excessive calls to application functions that could lead to data exfiltration, garbage-data… | 🟨 | _withheld: open item_ |

## V3 Web Frontend Security

### V3.2 Unintended Content Interpretation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V3.2.1 | 1 | Security controls are in place to prevent browsers from rendering content or functionality in HTTP responses in an incorrect context (e.g., when an API, a… | ✅ | API: `Content-Security-Policy: default-src 'none'`, `nosniff`, JSON content type (`util/security_headers.py`). |
| V3.2.2 | 1 | Content intended to be displayed as text, rather than rendered as HTML, is handled using safe rendering functions (such as createTextNode or textContent) to… | ✅ | React renders text as text nodes; no `innerHTML` in `src/`. |

### V3.3 Cookie Setup

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V3.3.1 | 1 | Cookies have the 'Secure' attribute set, and if the '\__Host-' prefix is not used for the cookie name, the '__Secure-' prefix must be used for the cookie name. | ✅ | Refresh cookie `__Secure-cs_refresh`: `Secure`, `HttpOnly`, prefixed (B-024); dev mode over plain HTTP keeps `cs_refresh`. |
| V3.3.2 | 2 | Each cookie's 'SameSite' attribute value is set according to the purpose of the cookie, to limit exposure to user interface redress attacks and… | ✅ | `SameSite=Lax` on the refresh cookie plus custom header + Origin check on its endpoints (`require_same_origin_client`). |
| V3.3.3 | 2 | Cookies have the '__Host-' prefix for the cookie name unless they are explicitly designed to be shared with other hosts. | 🟨 | _withheld: open item_ |
| V3.3.4 | 2 | If the value of a cookie is not meant to be accessible to client-side scripts (such as a session token), the cookie must have the 'HttpOnly' attribute set… | ✅ | Refresh cookie is `HttpOnly`; access token is kept in memory only. |

### V3.4 Browser Security Mechanism Headers

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V3.4.1 | 1 | A Strict-Transport-Security header field is included on all responses to enforce an HTTP Strict Transport Security (HSTS) policy. A maximum age of at least… | 🟨 | _withheld: open item_ |
| V3.4.2 | 1 | The Cross-Origin Resource Sharing (CORS) Access-Control-Allow-Origin header field is a fixed value by the application, or if the Origin HTTP request header… | ✅ | CORS allowlist from `CORS_ORIGINS`; `*` refused outside dev mode when credentials are used (`config.py`). |
| V3.4.3 | 2 | HTTP responses include a Content-Security-Policy response header field which defines directives to ensure the browser only loads and executes trusted… | ✅ | SPA: enforced CSP without `unsafe-inline`/`unsafe-eval`; the one inline theme script is allowed by hash (`src/security/headers.js`, I-13.02) + reports (I-13.03); API: `default-src 'none'`. |
| V3.4.4 | 2 | All HTTP responses contain an 'X-Content-Type-Options: nosniff' header field. This instructs browsers not to use content sniffing and MIME type guessing for… | ✅ | `X-Content-Type-Options: nosniff` on API and nginx. |
| V3.4.5 | 2 | The application sets a referrer policy to prevent leakage of technically sensitive data to third-party services via the 'Referer' HTTP request header field.… | ✅ | `Referrer-Policy: strict-origin-when-cross-origin` (API, SPA); `no-referrer` on unsubscribe pages. |
| V3.4.6 | 2 | The web application uses the frame-ancestors directive of the Content-Security-Policy header field for every HTTP response to ensure that it cannot be… | ✅ | `frame-ancestors 'none'` (+ `X-Frame-Options: DENY`) on API and SPA. |

### V3.5 Browser Origin Separation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V3.5.1 | 1 | Verify that, if the application does not rely on the CORS preflight mechanism to prevent disallowed cross-origin requests to use sensitive functionality,… | ✅ | Bearer tokens (not cookies) on all data endpoints; cookie endpoints need `X-CoreSync-Client` + allowed Origin. |
| V3.5.2 | 1 | Verify that, if the application relies on the CORS preflight mechanism to prevent disallowed cross-origin use of sensitive functionality, it is not possible… | ✅ | Cookie endpoints require a custom header, which forces a preflight; CORS allowlist rejects other origins. |
| V3.5.3 | 1 | HTTP requests to sensitive functionality use appropriate HTTP methods such as POST, PUT, PATCH, or DELETE, and not methods defined by the HTTP specification… | ✅ | State changes use POST/PUT/PATCH/DELETE. Exception: `GET /email/unsubscribe` only shows a confirmation page; the change is the RFC 8058 POST. |
| V3.5.4 | 2 | Separate applications are hosted on different hostnames to leverage the restrictions provided by same-origin policy, including how documents or scripts… | ✅ | SPA, API and events service are separate origins/ports in compose and production; admin is API-only. |
| V3.5.5 | 2 | Messages received by the postMessage interface are discarded if the origin of the message is not trusted, or if the syntax of the message is invalid. | ✅ | No `window` message listeners of our own; the only channel is a same-origin `BroadcastChannel` between tabs (`NotificationsContext.js`); Google GSI handles its own messages. |

### V3.7 Other Browser Security Considerations

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V3.7.1 | 2 | The application only uses client-side technologies which are still supported and considered secure. Examples of technologies which do not meet this… | ✅ | Current React/Vite toolchain; no Flash/Silverlight/ActiveX. |
| V3.7.2 | 2 | The application will only automatically redirect the user to a different hostname or domain (which is not controlled by the application) where the… | ✅ | No redirects to user-supplied destinations; in-app navigation uses fixed routes. |

## V4 API and Web Service

### V4.1 Generic Web Service Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V4.1.1 | 1 | Every HTTP response with a message body contains a Content-Type header field that matches the actual content of the response, including the charset… | ✅ | Flask `jsonify`/`returns_json` set `application/json`; HTML pages set `text/html; charset=utf-8`. |
| V4.1.2 | 2 | Only user-facing endpoints (intended for manual web-browser access) automatically redirect from HTTP to HTTPS, while other services or endpoints do not… | 🟨 | _withheld: open item_ |
| V4.1.3 | 2 | Any HTTP header field used by the application and set by an intermediary layer, such as a load balancer, a web proxy, or a backend-for-frontend service,… | ✅ | `ProxyFix(x_for=1, x_proto=1)` only when `TRUST_PROXY` is set; `X-Request-ID` accepted only if it matches a strict pattern. |

### V4.2 HTTP Message Structure Validation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V4.2.1 | 2 | All application components (including load balancers, firewalls, and application servers) determine boundaries of incoming HTTP messages using the… | ✅ | The nginx reverse proxy (I-08.19) sits in front of gunicorn and rejects ambiguous Content-Length/Transfer-Encoding framing. |

### V4.3 GraphQL

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V4.3.1 | 2 | A query allowlist, depth limiting, amount limiting, or query cost analysis is used to prevent GraphQL or data layer expression Denial of Service (DoS) as a… | N/A | No GraphQL. |
| V4.3.2 | 2 | GraphQL introspection queries are disabled in the production environment unless the GraphQL API is meant to be used by other parties. | N/A | No GraphQL. |

### V4.4 WebSocket

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V4.4.1 | 1 | WebSocket over TLS (WSS) is used for all WebSocket connections. | N/A | No WebSockets; live updates use SSE over HTTPS with the Bearer token (I-08.09). |
| V4.4.2 | 2 | Verify that, during the initial HTTP WebSocket handshake, the Origin header field is checked against a list of origins allowed for the application. | N/A | No WebSockets; live updates use SSE over HTTPS with the Bearer token (I-08.09). |
| V4.4.3 | 2 | Verify that, if the application's standard session management cannot be used, dedicated tokens are being used for this, which comply with the relevant… | N/A | No WebSockets; live updates use SSE over HTTPS with the Bearer token (I-08.09). |
| V4.4.4 | 2 | Dedicated WebSocket session management tokens are initially obtained or validated through the previously authenticated HTTPS session when transitioning an… | N/A | No WebSockets; live updates use SSE over HTTPS with the Bearer token (I-08.09). |

## V5 File Handling

### V5.1 File Handling Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V5.1.1 | 2 | The documentation defines the permitted file types, expected file extensions, and maximum size (including unpacked size) for each upload feature.… | 🟨 | _withheld: open item_ |

### V5.2 File Upload and Content

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V5.2.1 | 1 | The application will only accept files of a size which it can process without causing a loss of performance or a denial of service attack. | ✅ | Avatar ≤ 2 MB and ≤ 40 megapixels (`storage/avatars.py`), feedback screenshot ≤ 2 MB (`support/service.py`), import ≤ 1 MB and 500 rows (`data_import/parser.py`), any request ≤ 12 MB (`app_factory.py`); uploads are rate-limited and the S3 link signs the size. |
| V5.2.2 | 1 | When the application accepts a file, either on its own or within an archive such as a zip file, it checks if the file extension matches an expected file… | ✅ | Avatars are decoded, must be the declared type and are re-encoded from the pixels; so are feedback screenshots (`util/images.py`); imports are parsed as text with a validated schema. File names and extensions are never used. |
| V5.2.3 | 2 | The application checks compressed files (e.g., zip, gz, docx, odt) against maximum allowed uncompressed size and against maximum number of files before… | N/A | No archives or compressed documents are accepted (image size after decoding is limited: V5.2.1). |

### V5.3 File Storage

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V5.3.1 | 1 | Files uploaded or generated by untrusted input and stored in a public folder, are not executed as server-side program code when accessed directly with an… | ✅ | Uploads are stored in GridFS or S3, never in a web folder; they are served as data with `nosniff` and, for pictures from the API, a sandboxing CSP. |
| V5.3.2 | 1 | When the application creates file paths for file operations, instead of user-submitted filenames, it uses internally generated or trusted data, or if… | ✅ | Storage keys are random and generated by the server (`u/<id>/avatar/<random>.webp`), checked by `storage.check_key`; no user file name reaches a path. |

### V5.4 File Download

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V5.4.1 | 2 | The application validates or ignores user-submitted filenames, including in a JSON, JSONP, or URL parameter and specifies a filename in the… | 🟨 | _withheld: open item_ |
| V5.4.2 | 2 | File names served (e.g., in HTTP response header fields or email attachments) are encoded or sanitized (e.g., following RFC 6266) to preserve document… | ✅ | File names in responses are built by the server from fixed words, dates and ids (data export, KPI export, ticket screenshot); none contains user input. |
| V5.4.3 | 2 | Files obtained from untrusted sources are scanned by antivirus scanners to prevent serving of known malicious content. | 🟨 | _withheld: open item_ |

## V6 Authentication

### V6.1 Authentication Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.1.1 | 1 | Application documentation defines how controls such as rate limiting, anti-automation, and adaptive response, are used to defend against attacks such as… | ✅ | Threat model A1–A3, A20 (`docs/security/threat-model.md`) documents rate limits, per-account throttle, ALTCHA. |
| V6.1.2 | 2 | A list of context-specific words is documented in order to prevent their use in passwords. The list could include permutations of organization names,… | ✅ | `util/passwords.CONTEXT_WORDS`: product name and vocabulary in EN/RU/ES, documented in code with the user's name/email added per check (B-026). |
| V6.1.3 | 2 | Verify that, if the application includes multiple authentication pathways, these are all documented together with the security controls and authentication… | ✅ | Password, Google and (optional) Facebook sign-in are documented in the threat model with their controls. |

### V6.2 Password Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.2.1 | 1 | User set passwords are at least 8 characters in length although a minimum of 15 characters is strongly recommended. | ✅ | Minimum 8 characters (`util/passwords.MIN_LENGTH`). |
| V6.2.2 | 1 | Users can change their password. | ✅ | `POST /users/:id/password` (Settings › Security). |
| V6.2.3 | 1 | Password change functionality requires the user's current and new password. | ✅ | Current password required (`auth/account.py`). |
| V6.2.4 | 1 | Passwords submitted during account registration or password change are checked against an available set of, at least, the top 3000 passwords which match the… | ✅ | Local leaked-password blocklist + zxcvbn ≥ 2 at sign-up, reset and change. |
| V6.2.5 | 1 | Passwords of any composition can be used, without rules limiting the type of characters permitted. There must be no requirement for a minimum number of… | ✅ | No composition rules. |
| V6.2.6 | 1 | Password input fields use type=password to mask the entry. Applications may allow the user to temporarily view the entire masked password, or the last typed… | ✅ | Password fields use `type=password`. |
| V6.2.7 | 1 | "paste" functionality, browser password helpers, and external password managers are permitted. | ✅ | Paste allowed; `autocomplete=current-password` / `new-password` (`Login.js`, `AccountSecurity.js`). |
| V6.2.8 | 1 | The application verifies the user's password exactly as received from the user, without any modifications such as truncation or case transformation. | ✅ | Verified exactly as typed: no case changes, trimming or truncation; every character counts (salt-keyed HMAC-SHA-256 pre-hash, B-023). |
| V6.2.9 | 2 | Passwords of at least 64 characters are permitted. | ✅ | Up to 256 characters in any script: `util/passwords.hash_password` = bcrypt(base64(HMAC-SHA-256(salt, password))) (B-023). |
| V6.2.10 | 2 | A user's password stays valid until it is discovered to be compromised or the user rotates it. The application must not require periodic credential rotation. | ✅ | No forced rotation. |
| V6.2.11 | 2 | The documented list of context specific words is used to prevent easy to guess passwords being created. | ✅ | Context words go to zxcvbn on every check, and passwords made only of them plus digits/symbols (`Coresync2026!`) are refused (B-026). |
| V6.2.12 | 2 | Passwords submitted during account registration or password changes are checked against a set of breached passwords. | ✅ | SHA-1 breached-password blocklist (`util/passwords.is_breached`). |

### V6.3 General Authentication Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.3.1 | 1 | Controls to prevent attacks such as credential stuffing and password brute force are implemented according to the application's security documentation. | ✅ | Per-IP 10/min, per-account 20 failures / 15 min (B-019), uniform errors and timing. |
| V6.3.2 | 1 | Default user accounts (e.g., "root", "admin", or "sa") are not present in the application or are disabled. | ✅ | No default accounts; staff = the `admin` role, granted only by CLI (`scripts.grant_role`), none by default. |
| V6.3.3 | 2 | Either a multi-factor authentication mechanism or a combination of single-factor authentication mechanisms, must be used in order to access the application.… | ✅ | TOTP + recovery codes for every user (optional, I-13.04); **required for staff**: the admin/moderation API needs MFA on the account and a session that passed it (401 `MFA_REQUIRED`, I-13.05). Passkeys (WebAuthn, user verification required) are a phishing-resistant multi-factor sign-in on their own (I-13.20, `auth/passkeys.py`): single-use challenges, origin + RP ID checked, sign counter enforced. |
| V6.3.4 | 2 | Verify that, if the application includes multiple authentication pathways, there are no undocumented pathways and that security controls and authentication… | ✅ | All pathways are listed (password, Google, Facebook if configured, email links); Facebook is disabled unless configured. |

### V6.4 Authentication Factor Lifecycle and Recovery

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.4.1 | 1 | System generated initial passwords or activation codes are securely randomly generated, follow the existing password policy, and expire after a short period… | ✅ | No system-generated passwords; email tokens are 32 random bytes, single use, 1 h / 24 h. |
| V6.4.2 | 1 | Password hints or knowledge-based authentication (so-called "secret questions") are not present. | ✅ | No hints or secret questions. |
| V6.4.3 | 2 | A secure process for resetting a forgotten password is implemented, that does not bypass any enabled multi-factor authentication mechanisms. | ✅ | Reset by emailed single-use token, ends other sessions, and never signs the user in: the next login still asks for the second factor (`auth/password_reset.py`; re-tested, SR-24). |
| V6.4.4 | 2 | If a multi-factor authentication factor is lost, evidence of identity proofing is performed at the same level as during enrollment. | ✅ | Recovery codes replace a lost factor. Without them only an admin (with MFA and a fresh login) can turn it off, after the identity check in `docs/runbooks/support-tickets.md`; it is audited, ends every session and the account address is notified (BR-15). |

### V6.5 General Multi-factor authentication requirements

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.5.1 | 2 | Lookup secrets, out-of-band authentication requests or codes, and time-based one-time passwords (TOTPs) are only successfully usable once. | ✅ | A TOTP step is recorded atomically and refused again (`mfa.last_step`); a recovery code is removed when used (`auth/mfa.py`, `test_mfa.py`, `test_totp.py`). |
| V6.5.2 | 2 | Verify that, when being stored in the application's backend, lookup secrets with less than 112 bits of entropy (19 random alphanumeric characters or 34… | ✅ | Recovery codes (60 bits) are stored as bcrypt hashes, each with its own salt (`auth/mfa.py`). Sets created before this change are salted SHA-256 until used or replaced. Email links and refresh tokens have 256 bits, so a standard hash is enough. |
| V6.5.3 | 2 | Lookup secrets, out-of-band authentication code, and time-based one-time password seeds, are generated using a Cryptographically Secure Pseudorandom Number… | ✅ | TOTP seeds (160 bits) and recovery codes come from `secrets` (`auth/totp.py`, `auth/mfa.py`). |
| V6.5.4 | 2 | Lookup secrets and out-of-band authentication codes have a minimum of 20 bits of entropy (typically 4 random alphanumeric characters or 6 random digits is… | ✅ | Recovery codes have 60 bits; links in emails use 256-bit tokens. |
| V6.5.5 | 2 | Out-of-band authentication requests, codes, or tokens, as well as time-based one-time passwords (TOTPs) have a defined lifetime. Out of band requests must… | 🟨 | _withheld: open item_ |

### V6.6 Out-of-Band authentication mechanisms

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.6.1 | 2 | Authentication mechanisms using the Public Switched Telephone Network (PSTN) to deliver One-time Passwords (OTPs) via phone or SMS are offered only when the… | N/A | No SMS/phone OTP; email links are covered under V6.4. |
| V6.6.2 | 2 | Out-of-band authentication requests, codes, or tokens are bound to the original authentication request for which they were generated and are not usable for… | N/A | No SMS/phone OTP; email links are covered under V6.4. |
| V6.6.3 | 2 | A code based out-of-band authentication mechanism is protected against brute force attacks by using rate limiting. Consider also using a code with at least… | N/A | No SMS/phone OTP; email links are covered under V6.4. |

### V6.8 Authentication with an Identity Provider

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V6.8.1 | 2 | Verify that, if the application supports multiple identity providers (IdPs), the user's identity cannot be spoofed via another supported identity provider… | ✅ | Google/Facebook link by verified email only; a verified Google login revokes the password of an unverified account (A5). |
| V6.8.2 | 2 | The presence and integrity of digital signatures on authentication assertions (for example on JWTs or SAML assertions) are always validated, rejecting any… | ✅ | Google ID tokens verified with `google.oauth2.id_token.verify_oauth2_token` (signature, issuer, audience, expiry). |
| V6.8.3 | 2 | SAML assertions are uniquely processed and used only once within the validity period to prevent replay attacks. | N/A | No SAML. |
| V6.8.4 | 2 | Verify that, if an application uses a separate Identity Provider (IdP) and expects specific authentication strength, methods, or recentness for specific… | N/A | No authentication-strength requirements from the IdP. |

## V7 Session Management

### V7.1 Session Management Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V7.1.1 | 2 | The user's session inactivity timeout and absolute maximum session lifetime are documented, are appropriate in combination with other controls, and that the… | ✅ | Documented in the threat model (A23): access token 15 min, absolute session 168 h (12 h and a browser-session cookie when "Remember me" is unticked, I-05.22), no separate inactivity timeout by owner decision with rationale (B-025). |
| V7.1.2 | 2 | The documentation defines how many concurrent (parallel) sessions are allowed for one account as well as the intended behaviors and actions to be taken when… | 🟨 | _withheld: open item_ |
| V7.1.3 | 2 | All systems that create and manage user sessions as part of a federated identity management ecosystem (such as SSO systems) are documented along with… | ✅ | Google is used only to sign in; our own session starts after verification; documented in the threat model. |

### V7.2 Fundamental Session Management Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V7.2.1 | 1 | The application performs all session token verification using a trusted, backend service. | ✅ | Tokens verified only by the API/events service (`auth/tokens.authenticate`). |
| V7.2.2 | 1 | The application uses either self-contained or reference tokens that are dynamically generated for session management, i.e. not using static API secrets and… | ✅ | Short-lived JWT + rotating reference refresh token. |
| V7.2.3 | 1 | If reference tokens are used to represent user sessions, they are unique and generated using a cryptographically secure pseudo-random number generator… | ✅ | Refresh secret `secrets.token_urlsafe(32)`; only sha256 stored. |
| V7.2.4 | 1 | The application generates a new session token on user authentication, including re-authentication, and terminates the current session token. | ✅ | Every login creates a new session and token; logout revokes it. |

### V7.3 Session Timeout

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V7.3.1 | 2 | There is an inactivity timeout such that re-authentication is enforced according to risk analysis and documented security decisions. | ✅ | Documented decision (B-025, threat model A23): the 7-day session is not shortened by inactivity; re-authentication after 168 h. |
| V7.3.2 | 2 | There is an absolute maximum session lifetime such that re-authentication is enforced according to risk analysis and documented security decisions. | ✅ | `session_max_age_hours` (168), or `session_short_max_age_hours` (12) for a login without "Remember me" (I-05.22), caps the session from the original `auth_time`; refresh can't extend it. |

### V7.4 Session Termination

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V7.4.1 | 1 | When session termination is triggered (such as logout or expiration), the application disallows any further use of the session. For reference tokens or… | ✅ | Logout revokes the session; access tokens carry `sid` and are rejected at once. |
| V7.4.2 | 1 | The application terminates all active sessions when a user account is disabled or deleted (such as an employee leaving the company). | ✅ | Account deletion removes sessions and bumps nothing left to use (I-05.09 cascade). |
| V7.4.3 | 2 | The application gives the option to terminate all other active sessions after a successful change or removal of any authentication factor (including… | ✅ | Password change/reset ends other sessions; `logout-all` exists. |
| V7.4.4 | 2 | All pages that require authentication have easy and visible access to logout functionality. | ✅ | Profile menu → Log out on every app page. |
| V7.4.5 | 2 | Application administrators are able to terminate active sessions for an individual user or for all users. | ✅ | One user: `DELETE /api/v1/admin/users/<id>/sessions` (admin + MFA + recent login; bumps `token_version`, deletes sessions, audited as `user.sessions_end`; `rbac/admin_controller.py`, SF-005). All users: emergency step in `docs/runbooks/secret-rotation.md`. |

### V7.5 Defenses Against Session Abuse

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V7.5.1 | 2 | The application requires full re-authentication before allowing modifications to sensitive account attributes which may affect authentication such as email… | ✅ | Changing the email, password or login factors needs a fresh login or the current password (`decorator/recent_auth.py`, I-13.06); an email change is also confirmed by a link to the new address and can be cancelled from the old one (B-018). |
| V7.5.2 | 2 | Users are able to view and (having authenticated again with at least one factor) terminate any or all currently active sessions. | 🟨 | _withheld: open item_ |

### V7.6 Federated Re-authentication

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V7.6.1 | 2 | Session lifetime and termination between Relying Parties (RPs) and Identity Providers (IdPs) behave as documented, requiring re-authentication as necessary… | ✅ | Our session is independent of Google's; documented. |
| V7.6.2 | 2 | Creation of a session requires either the user's consent or an explicit action, preventing the creation of new application sessions without user interaction. | ✅ | Google sign-in needs a click; no auto sign-in / One Tap auto-select. |

## V8 Authorization

### V8.1 Authorization Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V8.1.1 | 1 | Authorization documentation defines rules for restricting function-level and data-specific access based on consumer permissions and resource attributes. | ✅ | Roles, features and limits: `docs/security/rbac.md`. Every route is classified by role in `test_authz_matrix.py`, and a new route fails the test until it is; object rules (path id = token subject) are in the threat model (A11, A14). |
| V8.1.2 | 2 | Authorization documentation defines rules for field-level access restrictions (both read and write) based on consumer permissions and resource attributes.… | 🟨 | _withheld: open item_ |

### V8.2 General Authorization Design

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V8.2.1 | 1 | The application ensures that function-level access is restricted to consumers with explicit permissions. | ✅ | `token_required` on every user route, `staff_required` on admin routes; enforced by `test_every_user_and_admin_route_requires_a_token` (all `/users/<user_id>` and `/admin/` routes answer 401 without a token). |
| V8.2.2 | 1 | The application ensures that data-specific access is restricted to consumers with explicit permissions to specific data items to mitigate insecure direct… | ✅ | Path `user_id` must equal `sub` (403, tested on every user route by `test_another_users_resources_are_refused`); queries filter by `user_id`. |
| V8.2.3 | 2 | The application ensures that field-level access is restricted to consumers with explicit permissions to specific fields to mitigate broken object property… | ✅ | Serializers return allowlisted fields; update models allowlist writable fields (A10). |

### V8.3 Operation Level Authorization

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V8.3.1 | 1 | The application enforces authorization rules at a trusted service layer and doesn't rely on controls that an untrusted consumer could manipulate, such as… | ✅ | All checks server-side; FE hiding is cosmetic. |

### V8.4 Other Authorization Considerations

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V8.4.1 | 2 | Multi-tenant applications use cross-tenant controls to ensure consumer operations will never affect tenants with which they do not have permissions to interact. | ✅ | Single-user tenancy enforced by `user_id` scoping; no shared tenants yet. |

## V9 Self-contained Tokens

### V9.1 Token source and integrity

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V9.1.1 | 1 | Self-contained tokens are validated using their digital signature or MAC to protect against tampering before accepting the token's contents. | ✅ | PyJWT verifies the HMAC before reading claims. |
| V9.1.2 | 1 | Only algorithms on an allowlist can be used to create and verify self-contained tokens, for a given context. The allowlist must include the permitted… | ✅ | `algorithms=["HS256"]` only. |
| V9.1.3 | 1 | Key material that is used to validate self-contained tokens is from trusted pre-configured sources for the token issuer, preventing attackers from… | ✅ | Keys only from config (`SECRET_KEY`, `SECRET_KEY_PREVIOUS`); `kid` only selects among them. |

### V9.2 Token content

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V9.2.1 | 1 | Verify that, if a validity time span is present in the token data, the token and its content are accepted only if the verification time is within this… | ✅ | `exp` required and checked. |
| V9.2.2 | 2 | The service receiving a token validates the token to be the correct type and is meant for the intended purpose before accepting the token's contents. For… | ✅ | Access tokens carry `token_use: access` and `authenticate()` refuses any other type (B-022). |
| V9.2.3 | 2 | The service only accepts tokens which are intended for use with that service (audience). For JWTs, this can be achieved by validating the 'aud' claim… | ✅ | Access tokens carry `aud: coresync-api`, required by `auth/tokens.authenticate` for API and events service; pre-B-022 tokens refused (B-022). |
| V9.2.4 | 2 | Verify that, if a token issuer uses the same private key for issuing tokens to different audiences, the issued tokens contain an audience restriction that… | ✅ | One HMAC key, but every access token is audience-restricted (`aud`) and typed (`token_use`); new token kinds must use their own `aud` (B-022). |

## V10 OAuth and OIDC

### V10.1 Generic OAuth and OIDC Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.1.1 | 2 | Tokens are only sent to components that strictly need them. For example, when using a backend-for-frontend pattern for browser-based JavaScript… | ✅ | Google ID token goes only from the SPA to our API; our access token only to our API/events service. |
| V10.1.2 | 2 | The client only accepts values from the authorization server (such as the authorization code or ID Token) if these values result from an authorization flow… | ✅ | ID token verified (audience = our client id) before use. |

### V10.2 OAuth Client

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.2.1 | 2 | Verify that, if the code flow is used, the OAuth client has protection against browser-based request forgery attacks, commonly known as cross-site request… | N/A | No OAuth code flow as client: Google Identity Services returns an ID token to the SPA. |
| V10.2.2 | 2 | Verify that, if the OAuth client can interact with more than one authorization server, it has a defense against mix-up attacks. For example, it could… | N/A | No OAuth code flow as client: Google Identity Services returns an ID token to the SPA. |

### V10.3 OAuth Resource Server

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.3.1 | 2 | The resource server only accepts access tokens that are intended for use with that service (audience). The audience may be included in a structured access… | N/A | Not an OAuth resource server; own JWT access tokens are covered in V9. |
| V10.3.2 | 2 | The resource server enforces authorization decisions based on claims from the access token that define delegated authorization. If claims such as 'sub',… | N/A | Not an OAuth resource server; own JWT access tokens are covered in V9. |
| V10.3.3 | 2 | If an access control decision requires identifying a unique user from an access token (JWT or related token introspection response), the resource server… | N/A | Not an OAuth resource server; own JWT access tokens are covered in V9. |
| V10.3.4 | 2 | Verify that, if the resource server requires specific authentication strength, methods, or recentness, it verifies that the presented access token satisfies… | N/A | Not an OAuth resource server; own JWT access tokens are covered in V9. |

### V10.4 OAuth Authorization Server

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.4.1 | 1 | The authorization server validates redirect URIs based on a client-specific allowlist of pre-registered URIs using exact string comparison. | N/A | Not an authorization server. |
| V10.4.2 | 1 | Verify that, if the authorization server returns the authorization code in the authorization response, it can be used only once for a token request. For the… | N/A | Not an authorization server. |
| V10.4.3 | 1 | The authorization code is short-lived. The maximum lifetime can be up to 10 minutes for L1 and L2 applications and up to 1 minute for L3 applications. | N/A | Not an authorization server. |
| V10.4.4 | 1 | For a given client, the authorization server only allows the usage of grants that this client needs to use. Note that the grants 'token' (Implicit flow) and… | N/A | Not an authorization server. |
| V10.4.5 | 1 | The authorization server mitigates refresh token replay attacks for public clients, preferably using sender-constrained refresh tokens, i.e., Demonstrating… | N/A | Not an authorization server. |
| V10.4.6 | 2 | Verify that, if the code grant is used, the authorization server mitigates authorization code interception attacks by requiring proof key for code exchange… | N/A | Not an authorization server. |
| V10.4.7 | 2 | If the authorization server supports unauthenticated dynamic client registration, it mitigates the risk of malicious client applications. It must validate… | N/A | Not an authorization server. |
| V10.4.8 | 2 | Refresh tokens have an absolute expiration, including if sliding refresh token expiration is applied. | N/A | Not an authorization server. |
| V10.4.9 | 2 | Refresh tokens and reference access tokens can be revoked by an authorized user using the authorization server user interface, to mitigate the risk of… | N/A | Not an authorization server. |
| V10.4.10 | 2 | Confidential client is authenticated for client-to-authorized server backchannel requests such as token requests, pushed authorization requests (PAR), and… | N/A | Not an authorization server. |
| V10.4.11 | 2 | The authorization server configuration only assigns the required scopes to the OAuth client. | N/A | Not an authorization server. |

### V10.5 OIDC Client

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.5.1 | 2 | The client (as the relying party) mitigates ID Token replay attacks. For example, by ensuring that the 'nonce' claim in the ID Token matches the 'nonce'… | 🟨 | _withheld: open item_ |
| V10.5.2 | 2 | The client uniquely identifies the user from ID Token claims, usually the 'sub' claim, which cannot be reassigned to other users (for the scope of an… | ✅ | The Google account id (`sub`) is stored at sign-up or first login and checked on every later one; a mismatch is refused (`util/google_auth.bind_google_account`, SF-046). |
| V10.5.3 | 2 | The client rejects attempts by a malicious authorization server to impersonate another authorization server through authorization server metadata. The… | ✅ | Google library pins issuer `accounts.google.com`. |
| V10.5.4 | 2 | The client validates that the ID Token is intended to be used for that client (audience) by checking that the 'aud' claim from the token is equal to the… | ✅ | `aud` = our client id. |
| V10.5.5 | 2 | Verify that, when using OIDC back-channel logout, the relying party mitigates denial of service through forced logout and cross-JWT confusion in the logout… | N/A | No back-channel logout. |

### V10.6 OpenID Provider

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.6.1 | 2 | The OpenID Provider only allows values 'code', 'ciba', 'id_token', or 'id_token code' for response mode. Note that 'code' is preferred over 'id_token code'… | N/A | Not an OpenID Provider. |
| V10.6.2 | 2 | The OpenID Provider mitigates denial of service through forced logout. By obtaining explicit confirmation from the end-user or, if present, validating… | N/A | Not an OpenID Provider. |

### V10.7 Consent Management

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V10.7.1 | 2 | The authorization server ensures that the user consents to each authorization request. If the identity of the client cannot be assured, the authorization… | N/A | Not an authorization server. |
| V10.7.2 | 2 | When the authorization server prompts for user consent, it presents sufficient and clear information about what is being consented to. When applicable, this… | N/A | Not an authorization server. |
| V10.7.3 | 2 | The user can review, modify, and revoke consents which the user has granted through the authorization server. | N/A | Not an authorization server. |

## V11 Cryptography

### V11.1 Cryptographic Inventory and Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V11.1.1 | 2 | There is a documented policy for management of cryptographic keys and a cryptographic key lifecycle that follows a key management standard such as NIST SP… | 🟨 | _withheld: open item_ |
| V11.1.2 | 2 | A cryptographic inventory is performed, maintained, regularly updated, and includes all cryptographic keys, algorithms, and certificates used by the… | ✅ | `plans/Security/inventory/crypto-inventory.md` (algorithms, keys, certificates) and `secret-inventory.md`. |

### V11.2 Secure Cryptography Implementation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V11.2.1 | 2 | Industry-validated implementations (including libraries and hardware-accelerated implementations) are used for cryptographic operations. | ✅ | bcrypt, PyJWT, hashlib/hmac/secrets, OpenSSL via nginx. |
| V11.2.2 | 2 | The application is designed with crypto agility such that random number, authenticated encryption, MAC, or hashing algorithms, key lengths, rounds, ciphers… | ✅ | JWT `kid` rotation and HMAC dual keys give key agility; password hashes carry a format prefix and are re-hashed on login (`needs_rehash`, B-023). |
| V11.2.3 | 2 | All cryptographic primitives utilize a minimum of 128-bits of security based on the algorithm, key size, and configuration. For example, a 256-bit ECC key… | ✅ | HMAC-SHA-256 with ≥ 256-bit keys (32+ chars enforced), sha256, bcrypt cost 12. |

### V11.3 Encryption Algorithms

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V11.3.1 | 1 | Insecure block modes (e.g., ECB) and weak padding schemes (e.g., PKCS#1 v1.5) are not used. | ✅ | Chat messages: AES-256-GCM envelope encryption (I-13.19, `util/field_crypto.py`); TOTP secrets: Fernet (AES-CBC + HMAC-SHA256, I-13.04). No ECB, no RSA padding. |
| V11.3.2 | 1 | Only approved ciphers and modes such as AES with GCM are used. | ✅ | AES-GCM (chat) and Fernet (MFA) from `cryptography`. |
| V11.3.3 | 2 | Encrypted data is protected against unauthorized modification preferably by using an approved authenticated encryption method or by combining an approved… | ✅ | Both schemes are authenticated; chat ciphertexts are bound to their record (`message:<id>` as associated data), so swapped or edited values fail to open. |

### V11.4 Hashing and Hash-based Functions

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V11.4.1 | 1 | Only approved hash functions are used for general cryptographic use cases, including digital signatures, HMAC, KDF, and random bit generation. Disallowed… | 🟨 | _withheld: open item_ |
| V11.4.2 | 2 | Passwords are stored using an approved, computationally intensive, key derivation function (also known as a "password hashing function"), with parameter… | ✅ | bcrypt cost 12. |
| V11.4.3 | 2 | Hash functions used in digital signatures, as part of data authentication or data integrity are collision resistant and have appropriate bit-lengths. If… | ✅ | SHA-256 only. |
| V11.4.4 | 2 | The application uses approved key derivation functions with key stretching parameters when deriving secret keys from passwords. The parameters in use must… | N/A | No keys derived from passwords. |

### V11.5 Random Values

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V11.5.1 | 2 | All random numbers and strings which are intended to be non-guessable must be generated using a cryptographically secure pseudo-random number generator… | ✅ | `secrets` for tokens and refresh secrets; ULID ids use `os.urandom` (`util/ulid.py`) and are not relied on as secrets. |

### V11.6 Public Key Cryptography

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V11.6.1 | 2 | Only approved cryptographic algorithms and modes of operation are used for key generation and seeding, and digital signature generation and verification.… | ✅ | ES256 on P-256 for browser push (`web_push/crypto.py`, library `cryptography`), 2048-bit RSA for DKIM; Google and passkey signatures are checked by maintained libraries. |

## V12 Secure Communication

### V12.1 General TLS Security Guidance

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V12.1.1 | 1 | Only the latest recommended versions of the TLS protocol are enabled, such as TLS 1.2 and TLS 1.3. The latest version of the TLS protocol must be the… | ✅ | Reverse proxy: `ssl_protocols TLSv1.2 TLSv1.3` (`proxy/default.conf`, I-08.19); production TLS terminates at the same proxy. |
| V12.1.2 | 2 | Only recommended cipher suites are enabled, with the strongest cipher suites set as preferred. L3 applications must only support cipher suites which provide… | 🟨 | _withheld: open item_ |
| V12.1.3 | 2 | The application validates that mTLS client certificates are trusted before using the certificate identity for authentication or authorization. | N/A | No mTLS. |

### V12.2 HTTPS Communication with External Facing Services

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V12.2.1 | 1 | TLS is used for all connectivity between a client and external facing, HTTP-based services, and does not fall back to insecure or unencrypted communications. | ✅ | HTTPS only in production; HSTS; SPA and API refuse plain HTTP behind the proxy. |
| V12.2.2 | 1 | External facing services use publicly trusted TLS certificates. | 🟨 | _withheld: open item_ |

### V12.3 General Service to Service Communication Security

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V12.3.1 | 2 | An encrypted protocol such as TLS is used for all inbound and outbound connections to and from the application, including monitoring systems, management… | 🟨 | _withheld: open item_ |
| V12.3.2 | 2 | TLS clients validate certificates received before communicating with a TLS server. | ✅ | Python `requests`/`smtplib`/`imaplib` verify certificates by default (no `verify=False`). |
| V12.3.3 | 2 | TLS or another appropriate transport encryption mechanism used for all connectivity between internal, HTTP-based services within the application, and does… | 🟨 | _withheld: open item_ |
| V12.3.4 | 2 | TLS connections between internal services use trusted certificates. Where internally generated or self-signed certificates are used, the consuming service… | 🟨 | _withheld: open item_ |

## V13 Configuration

### V13.1 Configuration Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V13.1.1 | 2 | All communication needs for the application are documented. This must include external services which the application relies upon and cases where an end… | 🟨 | _withheld: open item_ |

### V13.2 Backend Communication Configuration

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V13.2.1 | 2 | Communications between backend application components that don't support the application's standard user session mechanism, including APIs, middleware, and… | ✅ | Mongo runs with `--auth` (app user `coresync`) and Redis with `requirepass`; every service connects with credentials from its environment (B-028). |
| V13.2.2 | 2 | Communications between backend application components, including local or operating system services, APIs, middleware, and data layers, are performed with… | ✅ | Containers run as non-root; the app's Mongo user has `readWrite` on its own database only, root is kept for admin work (`mongo/initdb/10-app-user.js`, B-028). |
| V13.2.3 | 2 | If a credential has to be used for service authentication, the credential being used by the consumer is not a default credential (e.g., root/root or… | ✅ | Compose ships local-only `local-…-change-me` passwords; the API refuses them (and warns on credential-less URIs) outside dev mode (`config._validate_data_stores`, B-028). |
| V13.2.4 | 2 | An allowlist is used to define the external resources or systems with which the application is permitted to communicate (e.g., for outbound requests, data… | 🟨 | _withheld: open item_ |
| V13.2.5 | 2 | The web or application server is configured with an allowlist of resources or systems to which the server can send requests or load data or files from. | 🟨 | _withheld: open item_ |

### V13.3 Secret Management

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V13.3.1 | 2 | A secrets management solution, such as a key vault, is used to securely create, store, control access to, and destroy backend secrets. These could include… | 🟨 | _withheld: open item_ |
| V13.3.2 | 2 | Access to secret assets adheres to the principle of least privilege. | 🟨 | _withheld: open item_ |

### V13.4 Unintended Information Leakage

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V13.4.1 | 1 | The application is deployed either without any source control metadata, including the .git or .svn folders, or in a way that these folders are inaccessible… | ✅ | Images built from `COPY` of build output; `.dockerignore` excludes `.git`. |
| V13.4.2 | 2 | Debug modes are disabled for all components in production environments to prevent exposure of debugging features and information leakage. | ✅ | `DEV_MODE`/`DEBUG` false by default; leaked/default keys refused at start-up. |
| V13.4.3 | 2 | Web servers do not expose directory listings to clients unless explicitly intended. | ✅ | nginx `autoindex` off (default); Flask serves no directories. |
| V13.4.4 | 2 | Using the HTTP TRACE method is not supported in production environments, to avoid potential information leakage. | ✅ | Flask doesn't route TRACE; nginx returns 405. |
| V13.4.5 | 2 | Documentation (such as for internal APIs) and monitoring endpoints are not exposed unless explicitly intended. | ✅ | `/dev/emails` only registered in dev mode; `/metrics` off unless `METRICS_ENABLED` and kept off the public proxy (`util/metrics.py`); no public API docs endpoint. |

## V14 Data Protection

### V14.1 Data Protection Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V14.1.1 | 2 | All sensitive data created and processed by the application has been identified and classified into protection levels. This includes data that is only… | 🟨 | _withheld: open item_ |
| V14.1.2 | 2 | All sensitive data protection levels have a documented set of protection requirements. This must include (but not be limited to) requirements related to… | 🟨 | _withheld: open item_ |

### V14.2 General Data Protection

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V14.2.1 | 1 | Sensitive data is only sent to the server in the HTTP message body or header fields, and that the URL and query string do not contain sensitive information,… | 🟨 | _withheld: open item_ |
| V14.2.2 | 2 | The application prevents sensitive data from being cached in server components, such as load balancers and application caches, or ensures that the data is… | ✅ | API answers `Cache-Control: no-store` by default (B-021). |
| V14.2.3 | 2 | Defined sensitive data is not sent to untrusted parties (e.g., user trackers) to prevent unwanted collection of data outside of the application's control. | ✅ | No third-party trackers; analytics are first-party and consent-gated. Exceptions: the Google Maps embed on the landing page (B-016, consent fix pending) and "Locate me" sending coordinates to OpenStreetMap Nominatim when the user clicks it (removed by I-05.19). |
| V14.2.4 | 2 | Controls around sensitive data related to encryption, integrity verification, retention, how the data is to be logged, access controls around sensitive data… | 🟨 | _withheld: open item_ |

### V14.3 Client-side Data Protection

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V14.3.1 | 1 | Authenticated data is cleared from client storage, such as the browser DOM, after the client or session is terminated. The 'Clear-Site-Data' HTTP response… | ✅ | Logout clears memory, offline profile and PWA caches (`clearOfflineData`) for the SPA origin; `/auth/logout` and `/auth/logout-all` send `Clear-Site-Data: "cache", "storage"` for the API origin (B-029). |
| V14.3.2 | 2 | The application sets sufficient anti-caching HTTP response header fields (i.e., Cache-Control: no-store) so that sensitive data is not cached in browsers. | ✅ | `Cache-Control: no-store` on API responses (B-021). |
| V14.3.3 | 2 | Data stored in browser storage (such as localStorage, sessionStorage, IndexedDB, or cookies) does not contain sensitive data, with the exception of session… | 🟨 | _withheld: open item_ |

## V15 Secure Coding and Architecture

### V15.1 Secure Coding and Architecture Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V15.1.1 | 1 | Application documentation defines risk based remediation time frames for 3rd party component versions with vulnerabilities and for updating libraries in… | ✅ | `make security` (`pip-audit`, `npm audit`) + Trivy in `make image-scan`; time frames written in `docs/security/dependency-updates.md` (SF-027). |
| V15.1.2 | 2 | An inventory catalog, such as software bill of materials (SBOM), is maintained of all third-party libraries in use, including verifying that components come… | ✅ | SBOM via Trivy (`make image-scan`, I-12.17); hashed Python locks; npm lockfile. |
| V15.1.3 | 2 | The application documentation identifies functionality which is time-consuming or resource-demanding. This must include how to prevent a loss of… | 🟨 | _withheld: open item_ |

### V15.2 Security Architecture and Dependencies

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V15.2.1 | 1 | The application only contains components which have not breached the documented update and remediation time frames. | ✅ | Scans are clean; time frames: `docs/security/dependency-updates.md`. |
| V15.2.2 | 2 | The application has implemented defenses against loss of availability due to functionality which is time-consuming or resource-demanding, based on the… | ✅ | Export rate-limited; SSE caps per user/IP (I-08.10); report capped by data size; heavy jobs on the worker. |
| V15.2.3 | 2 | The production environment only includes functionality that is required for the application to function, and does not expose extraneous functionality such… | ✅ | Dev-only routes off in production; Facebook login off unless configured; test fixtures not in images. |

### V15.3 Defensive Coding

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V15.3.1 | 1 | The application only returns the required subset of fields from a data object. For example, it should not return an entire data object, as some individual… | ✅ | Serializers allowlist output fields (no password hash, tokens, internal flags). |
| V15.3.2 | 2 | Where the application backend makes calls to external URLs, it is configured to not follow redirects unless it is intended functionality. | 🟨 | _withheld: open item_ |
| V15.3.3 | 2 | The application has countermeasures to protect against mass assignment attacks by limiting allowed fields per controller and action, e.g., it is not… | ✅ | `PROTECTED_CREATE_FIELDS` + Pydantic update models (A10). |
| V15.3.4 | 2 | All proxying and middleware components transfer the user's original IP address correctly using trusted data fields that cannot be manipulated by the end… | ✅ | `ProxyFix` with one trusted hop only when `TRUST_PROXY`; rate limits use `remote_addr` after it. |
| V15.3.5 | 2 | The application explicitly ensures that variables are of the correct type and performs strict equality and comparator operations. This is to avoid type… | ✅ | Pydantic types bodies; ids used before the model is built are type-checked first (`body_id`, B-027); reorder/focus lists check `isinstance(str)`. |
| V15.3.6 | 2 | JavaScript code is written in a way that prevents prototype pollution, for example, by using Set() or Map() instead of object literals. | ✅ | No merging of untrusted objects into prototypes; JSON from the API is read, not deep-merged. |
| V15.3.7 | 2 | The application has defenses against HTTP parameter pollution attacks, particularly if the application framework makes no distinction about the source of… | ✅ | Values read from one source (JSON body or query) per field; Flask `args.get` takes the first value. |

## V16 Security Logging and Error Handling

### V16.1 Security Logging Documentation

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V16.1.1 | 2 | An inventory exists documenting the logging performed at each layer of the application's technology stack, what events are being logged, log formats, where… | 🟨 | _withheld: open item_ |

### V16.2 General Logging

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V16.2.1 | 2 | Each log entry includes necessary metadata (such as when, where, who, what) that would allow for a detailed investigation of the timeline when an event happens. | ✅ | JSON logs with UTC timestamp, request id, route, method, status, pseudonymous user hash. |
| V16.2.2 | 2 | Time sources for all logging components are synchronized, and that timestamps in security event metadata use UTC or include an explicit time zone offset.… | ✅ | UTC ISO-8601 timestamps; container hosts use NTP. |
| V16.2.3 | 2 | The application only stores or broadcasts logs to the files and services that are documented in the log inventory. | ✅ | stdout only, collected by Docker. |
| V16.2.4 | 2 | Logs can be read and correlated by the log processor that is in use, preferably by using a common logging format. | ✅ | One JSON line per event. |
| V16.2.5 | 2 | When logging sensitive data, the application enforces logging based on the data's protection level. For example, it may not be allowed to log certain data,… | ✅ | Redaction filter removes emails, tokens, passwords (A18). |

### V16.3 Security Events

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V16.3.1 | 2 | All authentication operations are logged, including successful and unsuccessful attempts. Additional metadata, such as the type of authentication or factors… | ✅ | `coresync.security` events `login_succeeded/failed/throttled` with method (B-021 fix); refresh-token replay logged. |
| V16.3.2 | 2 | Failed authorization attempts are logged. For L3, this must include logging all authorization decisions, including logging when sensitive data is accessed… | ✅ | `authz_denied` logged by `token_required`; admin gate 403s in the access log. |
| V16.3.3 | 2 | The application logs the security events that are defined in the documentation and also logs attempts to bypass the security controls, such as input… | 🟨 | _withheld: open item_ |
| V16.3.4 | 2 | The application logs unexpected errors and security control failures such as backend TLS failures. | ✅ | Unhandled exceptions logged and stored in `error_events` (I-12.x); SMTP failures logged per delivery. Counted and alerted: `UnhandledExceptions`, `RateLimiterFailOpen`, `StaffAccessDenied`, `RefreshTokenReuse` (`monitoring/alerts.yml`, tested with promtool; OB-14). |

### V16.4 Log Protection

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V16.4.1 | 2 | All logging components appropriately encode data to prevent log injection. | ✅ | JSON encoder escapes control characters, so user input can't forge log lines. |
| V16.4.2 | 2 | Logs are protected from unauthorized access and cannot be modified. | 🟨 | _withheld: open item_ |
| V16.4.3 | 2 | Logs are securely transmitted to a logically separate system for analysis, detection, alerting, and escalation. The aim is to ensure that if the application… | 🟨 | _withheld: open item_ |

### V16.5 Error Handling

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V16.5.1 | 2 | A generic message is returned to the consumer when an unexpected or security-sensitive error occurs, ensuring no exposure of sensitive internal system data… | ✅ | Generic 500 body with an error id; no stack traces (I-12.x). |
| V16.5.2 | 2 | The application continues to operate securely when external resource access fails, for example, by using patterns such as circuit breakers or graceful… | ✅ | Rate limiter fails open (documented), SMTP failures retried by the worker, Google verification errors → 401. |
| V16.5.3 | 2 | The application fails gracefully and securely, including when an exception occurs, preventing fail-open conditions such as processing a transaction despite… | ✅ | Errors abort the request; nothing is committed after a failure in auth flows. |

## V17 WebRTC

### V17.1 TURN Server

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V17.1.1 | 2 | The Traversal Using Relays around NAT (TURN) service only allows access to IP addresses that are not reserved for special purposes (e.g., internal networks,… | N/A | No WebRTC. |

### V17.2 Media

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V17.2.1 | 2 | The key for the Datagram Transport Layer Security (DTLS) certificate is managed and protected based on the documented policy for management of cryptographic… | N/A | No WebRTC. |
| V17.2.2 | 2 | The media server is configured to use and support approved Datagram Transport Layer Security (DTLS) cipher suites and a secure protection profile for the… | N/A | No WebRTC. |
| V17.2.3 | 2 | Secure Real-time Transport Protocol (SRTP) authentication is checked at the media server to prevent Real-time Transport Protocol (RTP) injection attacks… | N/A | No WebRTC. |
| V17.2.4 | 2 | The media server is able to continue processing incoming media traffic when encountering malformed Secure Real-time Transport Protocol (SRTP) packets. | N/A | No WebRTC. |

### V17.3 Signaling

| ID | L | Requirement | Status | Evidence / gap |
|----|---|-------------|--------|----------------|
| V17.3.1 | 2 | The signaling server is able to continue processing legitimate incoming signaling messages during a flood attack. This should be achieved by implementing… | N/A | No WebRTC. |
| V17.3.2 | 2 | The signaling server is able to continue processing legitimate signaling messages when encountering malformed signaling message that could cause a denial of… | N/A | No WebRTC. |
