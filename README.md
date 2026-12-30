# SSL/TLS Certificate Monitor

A Python tool that checks the SSL/TLS certificates of websites, shows their health on a dashboard, and warns before a certificate expires or when it is insecure.

**Author:** [Arushi] · [SRM UNIVERSITY] · [2nd]

## What it does

- Connects to a domain on port 443 and performs a TLS handshake with verification always on
- Reads the certificate: common name, issuer, SAN names, issue and expiry dates, serial number, signature algorithm, TLS version
- Detects expired, self-signed, hostname-mismatched and untrusted certificates, deprecated TLS versions and weak signature algorithms
- Counts the days remaining and flags the 30, 15, 7 and 3-day thresholds (configurable in `config.py`)
- Stores every scan in SQLite, so scan history is kept
- Shows a Streamlit dashboard with green, yellow and red health indicators, charts, scan history and alert history
- Lets you add one or several domains, rescan everything and remove domains from the dashboard
- Scans automatically on a daily or weekly schedule that you set in the dashboard
- Raises alerts, emails them when SMTP settings are present, and skips duplicate alerts on the same day
- Writes a text report for every scan (`reports/`) and exports data as CSV
- Offers a small JSON API
- Logs every scan to `logs/monitor.log`

## Screenshots

![Dashboard overview](docs/dashboard-overview.png)
![Charts](docs/dashboard-charts.png)
![Certificate report](docs/dashboard-report.png)
![Tests](docs/tests-passing.png)

## Technologies

Python, `ssl` and `socket`, `cryptography`, SQLite, `smtplib`, APScheduler, Flask, Streamlit, Plotly, pandas, pytest.

## Project structure

```
ssl_certificate_monitor/
├── scanner.py               connect, fetch and parse certificates
├── certificate_analyzer.py  security findings and status
├── expiry_monitor.py        days remaining and thresholds
├── database.py              SQLite storage and input validation
├── alert_manager.py         alert decisions and email
├── report_generator.py      per-domain text reports
├── export_data.py           CSV export
├── scheduler.py             scheduled scans (APScheduler)
├── app_logging.py           log file setup
├── app.py                   Flask API
├── dashboard.py             Streamlit dashboard
├── schedule_ui.py           dashboard schedule panel
├── email_ui.py              dashboard email panel
├── start.py                 starts the scheduler and the dashboard
├── config.py                thresholds, defaults, .env loader
├── .env.example             template for email settings
├── requirements.txt
├── docs/                    screenshots
└── tests/                   pytest tests
```

## Setup (Windows, PowerShell)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

## Run

Everything at once (scheduler and dashboard):
```
python start.py
```
The dashboard opens at http://localhost:8501. Press Ctrl+C to stop both.

Parts on their own:
```
python -m streamlit run dashboard.py     # dashboard only
python scheduler.py                      # scheduler only; follows the dashboard schedule
python scheduler.py test                 # scans every 30 seconds, for quick checks
python app.py                            # API on http://127.0.0.1:5000
python -m pytest -v                      # tests
```

## Google sign-in (local only)

The dashboard is locked until Google OpenID Connect is configured. It admits only the single email in `[access].allowed_email`; this is a private, single-owner setup. The local watchlist is shared by that approved account only. The redirect URI must exactly match the local dashboard URL; the current preview uses port `8502`.

1. In Google Cloud, create an OAuth client for a web application and register `http://localhost:8502` as an authorized redirect URI.
2. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and enter the OAuth client ID, client secret, and the Google email you will use.
3. Replace `cookie_secret` with a private random value. For example, run `python -c "import secrets; print(secrets.token_urlsafe(48))"` and paste the result.
4. Start the app with `python start.py` and choose **Continue with Google**.

Keep `secrets.toml` private. It is ignored by Git. Do not share the client secret or cookie secret in chat or screenshots. This config is for local use only; no deployment or publication has been done.

## Using the dashboard

1. **Add a domain:** type a domain, tick the permission box, click **Scan now**. Add several at once with one domain per line.
2. **Automatic scanning:** choose daily or weekly, a day and an hour, then **Save schedule**. Scans only run while `scheduler.py` is running (`start.py` runs it for you). If a scheduled time was missed, one scan runs when the scheduler next starts.
3. **Email alerts:** see below, and use **Send test email** to check the settings.
4. Read the health table, the days-remaining chart, the scan history with a trend line, the alert history and the certificate report. Download reports and CSV files at the bottom.

## Email alerts

Settings are read from a `.env` file, never from the code. Copy the template and fill it in:
```
copy .env.example .env
```
```
ALERT_EMAIL_USER=sender@gmail.com
ALERT_EMAIL_PASSWORD=your-app-password
ALERT_EMAIL_TO=recipient@example.com
```
For Gmail, use an App Password (turn on 2-Step Verification, then create one). Restart the program after editing `.env`. Without these settings, alerts are still saved and shown in the dashboard, but not emailed. `.env` is listed in `.gitignore` and must never be committed.

## API

The API listens on `127.0.0.1` only and requires a bearer token. It fails closed with `503` when `API_BEARER_TOKEN` is unset.

| Method and path | Purpose |
|---|---|
| `GET /api/health` | alive check |
| `GET /api/domains` | list monitored domains |
| `POST /api/domains` | scan a domain; body `{"hostname": "example.com", "authorized": true}` |
| `DELETE /api/domains/<hostname>` | remove a domain and its history |
| `GET /api/scans/latest` | latest scan of every domain |
| `GET /api/scans/<hostname>` | scan history of a domain |
| `GET /api/report/<hostname>` | text report of the latest scan |
| `GET /api/alerts` | alert history |

## Sample report

```
[paste the output of: python report_generator.py   (use example.com only)]
```

## Security design

- Certificate verification is never disabled. A rejected certificate is reported with its reason, and its details are not read.
- Only scan domains you own or have permission to assess. The dashboard and the API require a confirmation first.
- Hostnames are validated before use, SQL uses placeholders, and exported CSV cells are protected against formula injection.
- Every connection has a timeout.
- The API listens on localhost only, with debug mode off.
- The dashboard uses Google sign-in and an owner email allowlist; data remains in one local SQLite database for that single approved account.
- The optional API requires a configured bearer token and rejects requests without it.
- Email credentials come from `.env` or environment variables, never from the source code.

## Testing

Run `python -m pytest -v`. All tests run offline with fake data or generated certificates, and they use temporary databases, so your own data is never touched.

Last run: [number] tests passed on [date], Python 3.14, Windows.

## Limitations

- A rejected certificate (expired, self-signed, wrong host) has no expiry date, because Python stops the handshake before the certificate can be read. Hostname Match and Certificate Chain then show `NOT CHECKED` unless the error says which check failed.
- Scheduled scans only run while `scheduler.py` is running.
- The dashboard currently supports one approved Google account, not separate multi-user workspaces.
- The API bearer token is a shared local credential, not per-user identity. Keep the API bound to localhost.
- Results show what this computer's network sees, which can differ from other places.
- [Email sending: say whether you tested it with a real mailbox, or only in dry-run mode.]

## License

[MIT License](LICENSE)
