from html import escape

ENTRIES = [
    ("overview", "01", "Overview", "Health of every domain at a glance. Problems come first."),
    ("add", "02", "Add domains", "Scan one domain, paste a list, rescan or remove."),
    ("auto", "03", "Automation", "Schedule scans and set up email alerts."),
    ("analytics", "04", "Analytics", "Days left per domain and countdown trends."),
    ("logs", "05", "Logs", "Every scan and every alert, kept on record."),
    ("reports", "06", "Reports", "Certificate reports and CSV exports."),
    ("file", "07", "Certificate file", "Check a .crt or .pem file offline. Keys are refused."),
]


def entry_html(number, title, text):
    return (
        '<div class="entry">'
        '<div class="entry-title">' + escape(title) + "</div>"
        '<div class="entry-text">' + escape(text) + "</div>"
        "</div>"
    )
