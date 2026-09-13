# Library ManagementSystem

## Overview
<div align="center">

<img src="https://img.shields.io/badge/Django-6.0.7-092E20?style=for-the-badge&logo=django&logoColor=white">
<img src="https://img.shields.io/badge/Python-3.14-3776AB?style=for-the-badge&logo=python&logoColor=white">
<img src="https://img.shields.io/badge/ASGI-Daphne-ff69b4?style=for-the-badge&logo=websocket&logoColor=white">
<img src="https://img.shields.io/badge/Stripe-Payment-635BFF?style=for-the-badge&logo=stripe&logoColor=white">
<img src="https://img.shields.io/badge/WebSockets-Channels-00D2FF?style=for-the-badge">
<img src="https://img.shields.io/badge/Tests-9%20Passing-brightgreen?style=for-the-badge">

<br /><br />

#  LibrarySys — Modern Library Management System

**A full-featured, production-ready Library Management System built with Django. Dark mode. Real-time notifications. Digital reader. Social login. Stripe payments.**

[Features](#-features) · [Screenshots](#-ui-highlights) · [Tech Stack](#-technology-stack) · [Quick Start](#-quick-start) · [API](#-rest-api) · [Tests](#-testing)

</div>

---

##  Features

###  For Students / Members
| Feature | Details |
|---|---|
|  **Book Catalog** | Advanced multi-word search across title, author, tags, and ISBN. Filter by category, author, publication year, and tag. |
|  **Borrow & Return** | Borrow up to 3 books at once. Automated 7-day due dates, 2 renewals allowed. |
|  **Digital Reader** | Read PDF/EPUB books directly in the browser with `localStorage` bookmarking. |
| ⏳ **Smart Waitlists** | Join a book's waitlist; get automatically notified when a copy is returned. |
|  **Real-time Notifications** | Live WebSocket push alerts — no page reload needed. |
|  **Pay Fines Online** | Securely pay overdue fines via Stripe Checkout. |
|  **Reading Lists** | Create public/private curated reading lists and share them with the community. |
|  **Gamification** | Reading streaks, badges, and a community leaderboard. |
|  **Social Login** | One-click sign-in with Google or GitHub via OAuth2. |

### ️ For Admins / Staff
| Feature | Details |
|---|---|
|  **Analytics Dashboard** | Live borrowing trend chart (Chart.js), active borrows, overdue count, unpaid fines totals. |
|  **Bulk CSV Import** | Upload a CSV to preview and batch-import hundreds of books at once. |
|  **Overdue Report** | Full list of overdue borrows with one-click warning email dispatch. |
| ️ **Inventory Audit** | Search and manage every physical book copy by status (Available, Checked Out, Lost, etc.). |
|  **User Management** | View all users, delete accounts, or toggle suspension for a user. |
| ️ **Barcode Printing** | Print shelf barcode labels for any book in the system. |
|  **CSV Export** | Export the full borrow history to CSV for external reporting. |
|  **Fine Management** | Waive or mark fines as paid directly from the admin dashboard. |

###  UI / Accessibility
| Feature | Details |
|---|---|
|  **God Mode (Dark UI)** | Premium dark theme with neon accents, glassmorphism, and micro-animations. |
| ️ **E-Ink Mode** | Toggle a 100% grayscale, animation-free Kindle-like reading experience. |
|  **Dyslexia Mode** | High-contrast black/white palette with a dyslexia-friendly font and wide letter spacing. |
|  **Fully Responsive** | Mobile-first layouts with a collapsible sidebar and stacked card tables on small screens. |
|  **Pinnable Sidebar** | Users can pin their favourite nav items for instant access. |

---

## ️ UI Highlights

> The application features a premium **"God Mode"** dark interface with neon cyan accents, glassmorphism cards, and smooth hover animations.

| Admin Dashboard | Book Catalog | Digital Reader |
|---|---|---|
| Analytics, charts, leaderboard | Advanced search & filters | In-browser PDF/EPUB reader |

---

## ️ Technology Stack

| Layer | Technology |
|---|---|
| **Language** | Python 3.14 |
| **Web Framework** | Django 6.0.7 |
| **ASGI Server** | Daphne (with Channels for WebSockets) |
| **Database** | SQLite (dev) · PostgreSQL-ready via `dj-database-url` |
| **Real-time** | Django Channels + Redis (channel layer) |
| **Payments** | Stripe API + Webhook verification |
| **Authentication** | django-allauth (Google & GitHub OAuth2) + two-factor auth |
| **REST API** | Django REST Framework |
| **Frontend** | Vanilla HTML5, CSS3 (Custom Properties), Vanilla JS |
| **Charts** | Chart.js (CDN) |
| **Styling** | Custom CSS — glassmorphism, CSS Grid, View Transitions API |
| **Background Tasks** | Celery (configured, Redis broker) |

---

##  Quick Start

### Prerequisites
- Python 3.10+
- Redis server (for WebSockets/Channels real-time features)
- Git

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/YOUR_REPO.git
cd YOUR_REPO
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
# Django
SECRET_KEY=your-very-secret-key-here
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

# Stripe (optional – for payment features)
STRIPE_SECRET_KEY=sk_test_...
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...

# Redis (for WebSockets)
# Default is redis://127.0.0.1:6379
```

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Create a superuser (admin)

```bash
python manage.py createsuperuser
```

Or use the pre-seeded credentials after seeding:
```
Admin   →  admin / admin
Student →  student / student
```

### 7. (Optional) Seed sample data

```bash
python seed_users.py
```

### 8. Start Redis (required for real-time WebSocket notifications)

```bash
# macOS/Linux
redis-server

# Windows — use WSL or Docker:
docker run -p 6379:6379 redis
```

### 9. Start the development server

```bash
python manage.py runserver
```

Open your browser: **http://127.0.0.1:8000/**

---

##  Social Login Setup (Google & GitHub)

To enable the OAuth "Sign in with Google / GitHub" buttons, you need to configure the credentials in the **Django Admin** panel.

1. Navigate to **http://127.0.0.1:8000/admin/** and log in.
2. Go to **Sites** → change `example.com` to `127.0.0.1:8000`.
3. Go to **Social Applications** → Add a new entry for **Google** (and/or **GitHub**):
   - **Provider**: Google
   - **Name**: Google
   - **Client ID**: *(from Google Cloud Console)*
   - **Secret Key**: *(from Google Cloud Console)*
   - **Sites**: Add `127.0.0.1:8000`

---

##  Testing

The project includes **9 automated tests** covering all core business logic:

```bash
python manage.py test library --verbosity=2
```

| Test | What it covers |
|---|---|
| `test_borrow_book_as_student` | Standard checkout flow |
| `test_borrow_limit` | Max 3 books per user enforced |
| `test_fine_calculation_and_blocking` | Overdue fine accrual; blocks new borrows |
| `test_overdue_block` | Cannot borrow with outstanding fines |
| `test_isbn_validation` | ISBN-10 and ISBN-13 checksum validation |
| `test_soft_delete` | Books soft-deleted (flagged inactive, not removed) |
| `test_stripe_webhook_marks_fine_paid` | Full Stripe webhook payment flow |
| `test_return_book_updates_streak_fines_and_waitlist` | Return triggers streak, waitlist notification |
| `test_bulk_import_preview` | CSV import preview and commit flow |

---

##  REST API

A full REST API is available at `/api/`. Authenticated endpoints use session auth or token auth (DRF).

| Endpoint | Method | Description |
|---|---|---|
| `/api/books/` | GET | List all books (paginated) |
| `/api/books/<id>/` | GET | Book detail |
| `/api/borrow-records/` | GET | Current user's borrow records |
| `/api/users/me/` | GET | Current user profile |

Rate limiting is enforced: `100/day` for anonymous, `1000/day` for authenticated users.

---

##  Project Structure

```
lively-franklin/
├── library/
│   ├── models/
│   │   ├── core.py           # Book, BookCopy, Author, Category, Tag
│   │   ├── circulation.py    # BorrowRecord, Reservation, BookFormat
│   │   ├── community.py      # BookClub, Poll, LibraryEvent
│   │   ├── gamification.py   # Badge, UserBadge, ReadingStreak
│   │   └── users.py          # UserProfile
│   ├── views/
│   │   ├── catalog.py        # Book list/detail, borrow/return/renew, reader
│   │   ├── admin.py          # Admin dashboard, bulk import, reports
│   │   ├── auth.py           # Signup, profile, follow/unfollow
│   │   └── community.py      # Book clubs, polls, events
│   ├── consumers.py          # WebSocket consumers (real-time notifications)
│   ├── routing.py            # WebSocket URL routing
│   ├── services.py           # Core business logic (checkout, return, fines)
│   ├── tasks.py              # Celery tasks (overdue notifications, webhooks)
│   └── tests.py              # Automated test suite
├── templates/
│   ├── base.html             # Master layout with sidebar, WebSocket client
│   └── library/              # All page templates
├── static/
│   └── css/
│       └── style.css         # Full custom CSS design system
├── library_system/
│   ├── settings.py           # Django settings
│   ├── urls.py               # Root URL configuration
│   └── asgi.py               # ASGI app (HTTP + WebSocket routing)
└── manage.py
```

---

##  Security

- **CSRF protection** on all state-changing endpoints.
- **Rate limiting** via DRF throttles on all API endpoints.
- **Stripe webhook signature verification** to prevent forgery.
- **Data isolation** — users cannot access other users' data via the API.
- **Soft deletes** — books are never permanently deleted; they are flagged `is_active=False`.
- **Admin-only views** protected by `AdminRequiredMixin` (staff/superuser check).
- **Two-Factor Authentication** available via `django-two-factor-auth`.

---

## ️ Roadmap

- [ ] PostgreSQL production deployment guide
- [ ] Docker + Docker Compose setup
- [ ] Email-based fine reminder cron job (Celery Beat)
- [ ] Full-text search with PostgreSQL `SearchVector`
- [ ] Native mobile app (React Native)

---

##  License

This project is open-source and available under the [MIT License](LICENSE).

---

<div align="center">

Built with ️ using Django · Daphne · Channels · Stripe · Allauth

</div>

## Getting Started
Please refer to the source files for specific installation and usage instructions. Ensure that your local environment meets the standard requirements for the associated technologies.

## Project Structure
This project is organized into standard directories. Key configuration files and primary source code are located in the root directory.
