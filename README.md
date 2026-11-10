# 🔔 GLPI WhatsApp Notification Automation

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-ORM-red?style=for-the-badge)](https://www.sqlalchemy.org/)
[![Pandas](https://img.shields.io/badge/Pandas-Data%20Analysis-150458?style=for-the-badge&logo=pandas)](https://pandas.pydata.org/)
[![Status](https://img.shields.io/badge/Status-Production%20Ready-success?style=for-the-badge)]()

Automated notification engine designed to bridge **GLPI IT Service Management** with **WhatsApp Messaging**, dispatching real-time ticket alerts, follow-ups, and status updates directly to support engineering teams.

---

## 🎯 The Problem & Business Impact
In fast-paced enterprise and healthcare environments, critical IT support tickets often suffer from delays when teams rely solely on email alerts. By integrating GLPI's relational database directly with instant messaging:
- **Reduces Mean Time to Acknowledge (MTTA)** for mission-critical hospital IT incidents.
- Keeps engineering staff informed on the move without requiring constant GLPI dashboard monitoring.
- Formats unstructured ticket data and follow-ups into clean, actionable notifications.

---

## 📐 Architecture & Workflow

```mermaid
graph LR
    GLPI[(GLPI Database / MySQL)] -->|SQLAlchemy Query| Script[glpi_whatsapp.py]
    Script -->|Pandas Data Cleansing| Formatter[Message Formatter & Scheduler]
    Formatter -->|Automated Dispatch| WA[WhatsApp Gateway / Web Engine]
    WA -->|Instant Alert| Tech[IT Support Team]
```

---

## 🛠️ Tech Stack & Key Components
- **Language**: Python 3
- **Database Engine**: SQLAlchemy & PyMySQL for high-performance direct querying on GLPI ticket/task tables.
- **Data Transformation**: Pandas and regex pipelines for sanitizing HTML ticket descriptions and extracting relevant metadata.
- **Automation Engine**: Scheduled delivery handling priority queues and follow-up tracking.

---

## ⚙️ Setup & Configuration

### 1. Prerequisites
- Python 3.9+
- Access to the GLPI MySQL/MariaDB database (read-only recommended)

### 2. Installation
```bash
git clone https://github.com/brunovperg/glpi-whatsapp-notification.git
cd glpi-whatsapp-notification
pip install requests pandas sqlalchemy pymysql pyautogui pyttsx3
```

### 3. Environment Setup
Configure your database connection parameters in `glpi_whatsapp.py`:
```python
DATABASE_URL = "mysql+pymysql://<user>:<password>@<host>/<dbname>"
```

### 4. Running the Service
```bash
python glpi_whatsapp.py
```

---

## 🔒 Security & Best Practices
- Ensure database credentials are moved to environment variables (`.env`) for production deployments.
- Grant minimal necessary `SELECT` permissions to the GLPI database user.
