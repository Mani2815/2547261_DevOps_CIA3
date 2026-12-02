import os
import socket
from flask import Flask, jsonify, render_template

app = Flask(__name__)


def get_runtime_status():
    """Read runtime configuration and status dynamically without exposing secrets."""
    config_keys = ("APP_NAME", "APP_ENV", "APP_VERSION")
    configmap_loaded = all(bool(os.environ.get(k, "").strip()) for k in config_keys)

    app_name = os.environ.get("APP_NAME") or "CIA 3 Status Dashboard"
    app_env = os.environ.get("APP_ENV") or "development"
    app_version = os.environ.get("APP_VERSION") or "0.1-default"

    has_username = bool(os.environ.get("DB_USERNAME", "").strip())
    has_password = bool(os.environ.get("DB_PASSWORD", "").strip())
    secrets_configured = has_username and has_password

    return {
        "app_name": app_name,
        "status": "Running",
        "app_env": app_env,
        "app_version": app_version,
        "hostname": socket.gethostname(),
        "configmap_loaded": configmap_loaded,
        "secrets_configured": secrets_configured,
    }


@app.route("/")
def index():
    """Render the Web Application Status Dashboard."""
    data = get_runtime_status()
    return render_template("index.html", data=data)


@app.route("/health")
def health():
    """Health check endpoint for Kubernetes probes, Jobs, and CronJobs."""
    return jsonify({
        "status": "healthy",
        "hostname": socket.gethostname(),
    }), 200


@app.route("/config")
def config():
    """Return non-sensitive runtime configuration and Secret presence status."""
    data = get_runtime_status()
    return jsonify({
        "app_name": data["app_name"],
        "app_env": data["app_env"],
        "app_version": data["app_version"],
        "hostname": data["hostname"],
        "configmap_loaded": data["configmap_loaded"],
        "secrets_configured": data["secrets_configured"],
    }), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
