# Meezan Cargo Management System (MCMS)

A comprehensive Django-based cargo and courier management platform built for **Meezan Travel & Courier Ltd** — covering domestic delivery operations, fleet management, client accounts, payroll, and financial reporting.

---

## Architecture Overview

```mermaid
graph TB
    subgraph Client["Client Layer"]
        Browser["Web Browser"]
    end

    subgraph Infra["Infrastructure (Docker)"]
        Nginx["Nginx\n(Reverse Proxy / Static)"]
        Gunicorn["Gunicorn\n(WSGI Server)"]
        Django["Django 4.2\nApplication"]
        Celery["Celery Worker\n(Async Tasks)"]
        Beat["Celery Beat\n(Scheduled Tasks)"]
        PG["PostgreSQL 15\n(Primary DB)"]
        Redis["Redis 7\n(Cache + Broker)"]
    end

    Browser -->|"HTTP/HTTPS"| Nginx
    Nginx -->|"Proxy /app"| Gunicorn
    Nginx -->|"Serve /static /media"| Nginx
    Gunicorn --> Django
    Django -->|"ORM"| PG
    Django -->|"Cache / Sessions"| Redis
    Django -->|"Enqueue tasks"| Redis
    Redis --> Celery
    Redis --> Beat
    Celery --> PG
```

---

## Application Module Map

```mermaid
graph LR
    subgraph Core["Core Infrastructure"]
        core["core\nUsers · Roles · Audit"]
        dashboard["dashboard\nKPI Widgets"]
        notifications["notifications\nEmail · SMS"]
    end

    subgraph Cargo["Cargo Lifecycle"]
        customers["customers\nSenders · Consignees"]
        quotes["quotes\nPricing Engine"]
        orders["orders\nOrder Management"]
        collections["collections\nVan Scheduling"]
        shipments["shipments\nManifests · Docs"]
        tracking["tracking\nStatus Events"]
        invoices["invoices\nBilling · PDF"]
        inquiries["inquiries\nComplaints"]
    end

    subgraph Ops["Daily Operations"]
        operations["operations\nJobs · Clients · Payroll\nP&L · Exports · Pivot"]
        fleet["fleet\nVehicles · Drivers\nFuel · Fines · MOT"]
    end

    subgraph Catalog["Reference Data"]
        catalog["catalog\nItem Catalogue"]
        reports["reports\nAnalytics"]
        contacts["contacts\nAddress Book"]
    end

    core --> Cargo
    core --> Ops
    fleet --> operations
    customers --> orders
    orders --> invoices
    orders --> tracking
    orders --> shipments
```

---

## Data Flow — Daily Operations

```mermaid
sequenceDiagram
    participant Op as Operator
    participant Job as Job Entry
    participant Contract as Client Contract
    participant Payroll as Payroll Period
    participant PL as P&L Summary

    Op->>Job: Create job (date, client, vehicle, driver)
    Job->>Contract: Auto-resolve active contract
    Contract-->>Job: Fill invoice rate + VAT
    Op->>Job: Mark completed, set invoice amount

    Op->>Payroll: Open pay period
    Payroll->>Job: Auto-fill: count driver days
    Op->>Payroll: Adjust wages, mark paid

    Op->>PL: View P&L for date range
    PL->>Job: Sum revenue & van hire
    PL->>Payroll: Sum wages paid
    PL->>fleet: Sum fuel + expenses + fines
    PL-->>Op: Net profit breakdown
```

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Backend | Django 4.2 + Django REST Framework |
| Database | PostgreSQL 15 |
| Cache / Broker | Redis 7 |
| Task Queue | Celery 5.3 + Celery Beat |
| Web Server | Nginx + Gunicorn |
| PDF Generation | WeasyPrint 60 |
| Excel Export | openpyxl |
| Charts | Chart.js 4.4 |
| Mind Maps | markmap-lib 0.18 |
| Containerisation | Docker & Docker Compose |
| Frontend | Django Templates + Bootstrap 5 + Tabler UI |

---

## Project Structure

```
MCMS/
├── docker-compose.yml           # Orchestrates all services
├── docker/
│   ├── Dockerfile
│   └── nginx.conf
├── requirements/
│   ├── base.txt
│   ├── dev.txt
│   └── prod.txt
├── .env.example                 # Template — copy to .env.development
└── mcms/                        # Django project root
    ├── manage.py
    ├── config/
    │   ├── settings/
    │   │   ├── base.py          # Shared settings
    │   │   ├── development.py
    │   │   └── production.py
    │   ├── urls.py
    │   ├── wsgi.py
    │   └── celery.py
    ├── templates/
    │   ├── base.html
    │   ├── components/          # Sidebar, navbar, cards
    │   └── partials/
    └── apps/
        ├── core/                # Custom User model, roles, audit log
        ├── dashboard/           # Home KPI widgets, mind maps
        ├── fleet/               # Vehicles, drivers, fuel, fines, MOT
        ├── operations/          # Jobs, clients, payroll, P&L, exports
        ├── customers/           # Senders & consignees
        ├── quotes/              # Pricing engine
        ├── orders/              # Order lifecycle
        ├── collections/         # Van scheduling
        ├── shipments/           # Manifests, containers
        ├── invoices/            # Billing & PDF invoices
        ├── tracking/            # Cargo status tracking
        ├── inquiries/           # Complaints & inquiries
        ├── reports/             # Analytics & reporting
        ├── catalog/             # Item catalogue
        ├── contacts/            # Address book
        └── notifications/       # Email, SMS, in-app
```

---

## Key Features

### Operations Module
- **Fast Job Entry** — sticky date/client/vehicle, contract rates auto-fill via JS
- **Client Ledger** — per-client invoiced / received / outstanding / van hire balance
- **Payroll** — auto-fill driver days from job records, track wages / advances / arrears
- **P&L Summary** — revenue vs fuel, wages, fines, vehicle expenses with date filter
- **Revenue Trend** — month-on-month Chart.js bar + line chart (last 12 months)
- **Pivot Table** — jobs by vehicle / client / driver across ISO weeks
- **Client Statement PDF** — WeasyPrint A4 statement with jobs and payment history
- **CSV / Excel Exports** — filtered job list and payroll period exports
- **Van Availability** — date-based view of which vehicles and drivers are free
- **Service Schedule** — overdue and upcoming service tracking per vehicle

### Fleet Module
- Vehicle records with MOT, insurance, and service tracking
- Driver management with daily rates and licence details
- Fuel log, vehicle expenses, fines, and incident records
- Mind-map visualisation of fleet data

### Cargo Management
- Full order lifecycle from quote to delivery
- PDF invoice generation
- Collection scheduling
- Shipment manifest management
- Real-time cargo tracking events

---

## Quick Start

### Prerequisites
- Docker & Docker Compose

### 1. Clone and configure

```bash
git clone https://github.com/hamza-712/mcms.git
cd mcms
cp .env.example .env.development
# Edit .env.development — set SECRET_KEY, DB_PASSWORD, etc.
```

### 2. Start services

```bash
docker-compose up -d
```

### 3. Create superuser

```bash
docker-compose exec web python mcms/manage.py shell -c "
from mcms.apps.core.models import User
u = User.objects.create_superuser(email='admin@example.com', password='changeme')
u.role = User.Role.ADMIN; u.save()
print('Created:', u.email)
"
```

### 4. Access the app

| URL | Description |
|-----|-------------|
| http://localhost | Main application (via Nginx) |
| http://localhost:8000 | Direct Gunicorn |
| http://localhost/admin | Django admin |

---

## Environment Variables

See [.env.example](.env.example) for all options. Key variables:

```bash
SECRET_KEY=          # Django secret key — generate a new one!
DEBUG=               # True for dev, False for production
DB_PASSWORD=         # PostgreSQL password
GOOGLE_MAPS_API_KEY= # Optional — for map features
EMAIL_HOST_USER=     # SMTP sender address
EMAIL_HOST_PASSWORD= # SMTP password / app password
```

---

## Docker Services

| Service | Image | Port |
|---------|-------|------|
| `nginx` | nginx:alpine | 80, 443 |
| `web` | custom (Django + Gunicorn) | 8000 |
| `db` | postgres:15-alpine | 5432 |
| `redis` | redis:7-alpine | 6379 |
| `celery` | custom | — |
| `celery_beat` | custom | — |

### Useful commands

```bash
docker-compose logs -f web          # Stream Django logs
docker-compose restart web          # Reload after code changes
docker-compose exec web bash        # Shell into web container
docker-compose exec db pg_dump -U mcms_user mcms_db > backup.sql
docker-compose down                 # Stop (preserves volumes)
docker-compose down -v              # Stop + wipe all data
```

---

## User Roles

| Role | Access |
|------|--------|
| `ADMIN` | Full access including settings |
| `STAFF` | All operational features |
| `AGENT_UK` | UK-side order/collection entry |
| `AGENT_PK` | Pakistan-side delivery updates |
| `DRIVER` | Own jobs and vehicle checks |
| `CUSTOMER` | Own orders and tracking |

---

## Celery Tasks (Scheduled)

- `check-vehicle-alerts` — MOT and insurance expiry warnings
- `send-pending-notifications` — Queued email/SMS dispatch
- `generate-daily-reports` — Overnight report snapshots
- `archive-old-logs` — Log rotation and cleanup

---

## Security Notes

- All secrets must be in `.env.development` / `.env.production` — never committed
- CSRF protection on all forms
- Role-based access control enforced at view level via `@role_required` decorator
- Audit log records all create/update/delete actions
- HTTPS enforced in production via Nginx + Cloudflare Tunnel

---

## License

Confidential — Meezan Travel & Courier Ltd. All rights reserved.
