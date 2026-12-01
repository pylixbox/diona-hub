from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required
from app.extensions import db
from app.models import Alert, Node, utcnow
from app.services import telegram
from app.services.settings_store import get_setting
from app.routes.node_auth import node_api_key_required

bp = Blueprint("alerts", __name__, url_prefix="/api/alerts")


@bp.route("", methods=["POST"])
@node_api_key_required
def ingest_alert():
    """
    FR-02 / FR-04 ingestion endpoint. Called by diona_shipper.py (or the
    Chapter 3 simulator during the transition period). Observer nodes
    authenticate with the shared NODE_API_KEY Bearer token.
    """
    data = request.get_json(silent=True)
    if not data:
        return jsonify({"error": "invalid or missing JSON body"}), 400

    required = ["node_name", "source_ip", "attack_type"]
    missing = [f for f in required if not data.get(f)]
    if missing:
        return jsonify({"error": f"missing fields: {missing}"}), 400

    event_timestamp = None
    raw_timestamp = data.get("timestamp")
    if raw_timestamp:
        if not isinstance(raw_timestamp, str):
            return jsonify({"error": "timestamp must be an ISO 8601 string"}), 400
        try:
            event_timestamp = datetime.fromisoformat(
                raw_timestamp.replace("Z", "+00:00")
            )
        except ValueError:
            return jsonify({"error": "timestamp must be a valid ISO 8601 value"}), 400
        if event_timestamp.tzinfo is None:
            event_timestamp = event_timestamp.replace(tzinfo=timezone.utc)
        event_timestamp = event_timestamp.astimezone(timezone.utc).replace(tzinfo=None)

    node = Node.query.filter_by(node_name=data["node_name"]).first()
    if not node:
        # Auto-register unseen nodes rather than dropping their alerts,
        # to stay frictionless during the dev/VM phase. Tighten this
        # once real Pi nodes are provisioned deliberately (FR-01).
        node = Node(node_name=data["node_name"], status="online")
        db.session.add(node)
        db.session.flush()

    node.status = "online"
    node.last_heartbeat = utcnow()

    alert = Alert(
        node_id=node.node_id,
        source_ip=data["source_ip"],
        target_ip=data.get("target_ip"),
        attack_type=data["attack_type"],
        severity_level=data.get("severity_level", "Medium"),
    )
    if event_timestamp is not None:
        alert.timestamp = event_timestamp

    db.session.add(alert)
    db.session.commit()

    notification_sent = telegram.send_alert(
        get_setting("telegram_bot_token", current_app.config["TELEGRAM_BOT_TOKEN"]),
        get_setting("telegram_chat_id", current_app.config["TELEGRAM_CHAT_ID"]),
        alert.to_dict(),
    )
    if not notification_sent:
        current_app.logger.warning("Telegram notification failed for alert %s", alert.alert_id)

    return jsonify(alert.to_dict()), 201


@bp.route("", methods=["GET"])
@login_required
def list_alerts():
    """
    Dashboard-facing: paginated, filterable alert history. Backs both
    the live polling table and the Chapter 4 forensic/history view.
    """
    page = request.args.get("page", 1, type=int)
    per_page = min(request.args.get("per_page", 25, type=int), 200)
    severity = request.args.get("severity")
    attack_type = request.args.get("attack_type")
    node_id = request.args.get("node_id", type=int)

    query = Alert.query.order_by(Alert.timestamp.desc())
    if severity:
        query = query.filter(Alert.severity_level == severity)
    if attack_type:
        query = query.filter(Alert.attack_type.ilike(f"%{attack_type}%"))
    if node_id:
        query = query.filter(Alert.node_id == node_id)

    paginated = query.paginate(page=page, per_page=per_page, error_out=False)
    return jsonify({
        "items": [a.to_dict() for a in paginated.items],
        "page": paginated.page,
        "pages": paginated.pages,
        "total": paginated.total,
    })
