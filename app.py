import hmac
import os

from flask import Flask, Response, jsonify, request

from database import (
    clean_hostname,
    create_tables,
    delete_domain,
    get_alert_history,
    get_domains,
    get_latest_scans,
    get_scan_history,
)
from report_generator import build_report
from scheduler import scan_one_domain

app = Flask(__name__)


@app.before_request
def require_api_token():
    """Keep the optional JSON API closed unless an owner configures a bearer token."""
    expected = os.environ.get("API_BEARER_TOKEN", "").strip()
    if not expected:
        return jsonify({"error": "API is disabled until API_BEARER_TOKEN is configured"}), 503
    supplied = request.headers.get("Authorization", "")
    if not hmac.compare_digest(supplied, "Bearer " + expected):
        return jsonify({"error": "Unauthorized"}), 401


def checked_hostname(raw):
    if not isinstance(raw, str):
        raise ValueError("hostname is required")
    return clean_hostname(raw)


@app.route("/")
def home():
    return jsonify({
        "app": "SSL Certificate Monitor API",
        "status": "running",
        "endpoints": [
            "GET /api/health",
            "GET /api/domains",
            "POST /api/domains",
            "DELETE /api/domains/<hostname>",
            "GET /api/scans/latest",
            "GET /api/scans/<hostname>",
            "GET /api/report/<hostname>",
            "GET /api/alerts",
        ],
    })


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "domains": len(get_domains())})


@app.route("/api/domains", methods=["GET"])
def list_domains():
    return jsonify(get_domains())


@app.route("/api/domains", methods=["POST"])
def add_and_scan_domain():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}

    if not data.get("authorized"):
        return jsonify({"error": "Confirm that you own this domain or have permission to scan it"}), 400

    try:
        hostname = checked_hostname(data.get("hostname"))
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    scan, info, security_status, alert = scan_one_domain(hostname)

    return jsonify({
        "hostname": hostname,
        "status": scan["status"],
        "security_status": security_status,
        "days_remaining": info["days_remaining"] if info else None,
        "error": scan["error"],
        "alert": alert,
    }), 201


@app.route("/api/domains/<hostname>", methods=["DELETE"])
def remove_domain(hostname):
    try:
        hostname = checked_hostname(hostname)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    if delete_domain(hostname):
        return jsonify({"removed": hostname})
    return jsonify({"error": "Domain not found"}), 404


@app.route("/api/scans/latest", methods=["GET"])
def latest_scans():
    return jsonify(get_latest_scans())


@app.route("/api/scans/<hostname>", methods=["GET"])
def scan_history(hostname):
    try:
        hostname = checked_hostname(hostname)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    history = get_scan_history(hostname)
    if not history:
        return jsonify({"error": "No scans found for this domain"}), 404
    return jsonify(history)


@app.route("/api/report/<hostname>", methods=["GET"])
def report(hostname):
    try:
        hostname = checked_hostname(hostname)
    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    history = get_scan_history(hostname)
    if not history:
        return jsonify({"error": "No scans found for this domain"}), 404

    latest = history[0]
    latest["hostname"] = hostname
    return Response(build_report(latest), mimetype="text/plain")


@app.route("/api/alerts", methods=["GET"])
def alerts():
    return jsonify(get_alert_history())


@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Not found"}), 404


@app.errorhandler(405)
def method_not_allowed(error):
    return jsonify({"error": "Method not allowed"}), 405


if __name__ == "__main__":
    create_tables()
    app.run(host="127.0.0.1", port=5000, debug=False)
