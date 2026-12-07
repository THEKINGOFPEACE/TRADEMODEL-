"""
Local AI Trading Analyst - Flask Web Server & API (QuantCore AI Terminal)
Provides multi-screen trading analysis, asset screener, AI thesis memo, local system telemetry,
and local Wi-Fi mobile access with QR code generation.
"""

import socket
import io
import base64
from flask import Flask, render_template, request, jsonify
from flask_cors import CORS
from engine import run_full_analysis
from data_loader import fetch_live_quote
from screener import get_screener_data, _CACHE
from system_monitor import get_system_telemetry

try:
    import qrcode
    HAS_QR = True
except ImportError:
    HAS_QR = False

app = Flask(__name__, static_folder="static", template_folder="templates")
app.config["TEMPLATES_AUTO_RELOAD"] = True
CORS(app)


def get_lan_ip():
    """Detects primary LAN IPv4 address for local network/mobile device connectivity."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        # Does not send actual traffic, just resolves outbound route
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def generate_qr_base64(url):
    """Generates a themed PNG QR code encoded in Base64 for instant mobile camera scanning."""
    if not HAS_QR:
        return None
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=6,
            border=2
        )
        qr.add_data(url)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#f59e0b", back_color="#0f172a")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return f"data:image/png;base64,{base64.b64encode(buf.getvalue()).decode('utf-8')}"
    except Exception as e:
        print(f"QR generation error: {e}")
        return None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analyze")
def api_analyze():
    query = request.args.get("q", "BTC-USD").strip()
    period = request.args.get("period", "1y").strip()

    if not query:
        return jsonify({"success": False, "error": "Query parameter 'q' is required."}), 400

    try:
        result = run_full_analysis(query, range_period=period)
        return jsonify(result)
    except Exception as e:
        return jsonify({"success": False, "error": f"Internal server error: {str(e)}"}), 500


@app.route("/api/live-quote")
def api_live_quote():
    query = request.args.get("q", "BTC-USD").strip()
    include_intraday = request.args.get("intraday", "1") == "1"
    if not query:
        return jsonify({"success": False, "error": "Query parameter 'q' is required."}), 400
    try:
        quote = fetch_live_quote(query, include_intraday=include_intraday)
        return jsonify(quote)
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/screener")
def api_screener():
    category = request.args.get("category", "all").strip().lower()
    try:
        data = get_screener_data(category_filter=category)
        return jsonify({"success": True, "count": len(data), "assets": data})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/system/status")
def api_system_status():
    try:
        telemetry = get_system_telemetry()
        lan_ip = get_lan_ip()
        telemetry["lan_ip"] = lan_ip
        telemetry["mobile_url"] = f"http://{lan_ip}:5000/"
        return jsonify({"success": True, "telemetry": telemetry})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


@app.route("/api/mobile-info")
def api_mobile_info():
    lan_ip = get_lan_ip()
    mobile_url = f"http://{lan_ip}:5000/"
    qr_data = generate_qr_base64(mobile_url)
    return jsonify({
        "success": True,
        "lan_ip": lan_ip,
        "port": 5000,
        "mobile_url": mobile_url,
        "qr_code": qr_data
    })


@app.route("/api/cache/clear", methods=["POST"])
def api_clear_cache():
    global _CACHE
    _CACHE["timestamp"] = 0
    _CACHE["data"] = []
    return jsonify({"success": True, "message": "Local cache purged successfully."})


if __name__ == "__main__":
    lan_ip = get_lan_ip()
    print("=" * 68)
    print("  QUANTCORE AI TERMINAL - LOCAL RUNNING ENGINE (DESKTOP & MOBILE)")
    print(f"  * Local PC Desktop:   http://127.0.0.1:5000/")
    print(f"  * Mobile Phone/Wi-Fi: http://{lan_ip}:5000/")
    print("=" * 68)
    app.run(host="0.0.0.0", port=5000, debug=False)
