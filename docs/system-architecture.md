# DIONA Distributed IDS: Compact Five-Layer Architecture

This landscape-oriented layout is designed to fit on one page. It reflects the
current implementation; Suricata rules are managed on each sensor, not
centrally distributed by the hub.

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Arial, Helvetica, sans-serif","fontSize":"16px","background":"#ffffff","primaryColor":"#ffffff","primaryTextColor":"#111827","primaryBorderColor":"#475569","lineColor":"#334155","edgeLabelBackground":"#ffffff"},"flowchart":{"nodeSpacing":16,"rankSpacing":12,"diagramPadding":6,"curve":"linear"}}}%%
flowchart LR
    network["LAYER 1 - NETWORK<br/>LAN / IoT traffic<br/>Switch TAP / SPAN"]
    sensors["LAYER 2 - PI SENSORS<br/>Suricata IDS / local rules<br/>EVE JSON / shipper<br/>Heartbeat"]
    hub["LAYER 3 - SECURE API<br/>Flask hub :5001<br/>HTTPS/TLS / Bearer key<br/>Dashboard session API"]
    services["LAYER 4 - SERVICES & DATA<br/>Alert and node health<br/>SQLAlchemy / SQLite<br/>Telegram notifier"]
    operators["LAYER 5 - OPERATIONS<br/>React dashboard<br/>Alerts / nodes / settings<br/>Telegram recipient"]

    network --> sensors --> hub --> services --> operators

    classDef networkStyle fill:#f8fafc,stroke:#475569,color:#111827,stroke-width:1.5px;
    classDef sensorStyle fill:#eff6ff,stroke:#2563eb,color:#111827,stroke-width:1.5px;
    classDef apiStyle fill:#fefce8,stroke:#a16207,color:#111827,stroke-width:1.5px;
    classDef serviceStyle fill:#f0fdf4,stroke:#15803d,color:#111827,stroke-width:1.5px;
    classDef operatorStyle fill:#fff7ed,stroke:#c2410c,color:#111827,stroke-width:1.5px;

    class network networkStyle;
    class sensors sensorStyle;
    class hub apiStyle;
    class services serviceStyle;
    class operators operatorStyle;

    linkStyle default stroke:#334155,stroke-width:1.5px,color:#111827
```

**Print setup:** use a white page in landscape orientation. Labels are 16 px
(12 pt at 96 dpi); export as SVG to preserve text clarity when resizing.

**Flow:** network traffic is mirrored to the Raspberry Pi sensors. Suricata
alerts and shipper heartbeats reach the hub over HTTPS; the hub stores alert and
node data and serves the dashboard API. Alert notifications are sent through
Telegram. SQLite is the default database; `DATABASE_URL` can select another
SQLAlchemy-supported database.
