# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Fashion e-commerce application with virtual try-on features, user authentication, and appointment booking. Built with Flask (Python) and PostgreSQL.

## Tech Stack

- **Backend**: Python 3.10+, Flask 3.0.0, Flask-SQLAlchemy 3.1.1, Flask-Login 0.6.3
- **Database**: PostgreSQL 13+, SQLAlchemy 2.0.23
- **Frontend**: Jinja2 templates, vanilla CSS/JS (no frontend framework)
- **Security**: Werkzeug password hashing
- **Production**: Gunicorn WSGI server

## Common Commands

```bash
# Setup
python -m venv venv
source venv/bin/activate  # macOS/Linux
pip install -r requirements.txt

# Database
psql -U postgres -c "CREATE DATABASE fashion_ecommerce;"
python init_db.py          # Create tables only
python init_db.py --seed   # Create tables + seed demo data

# Development
python app.py              # Run dev server on localhost:5000
flask run --debug          # Alternative with debug mode

# Production
gunicorn -w 4 -b 0.0.0.0:8000 app:app
```

## Architecture

**Single-file Flask app (app.py)** with:
- Application factory pattern via `create_app()`
- `@before_request` middleware enforcing profile completion before accessing features
- File upload handling with UUID renaming in `static/uploads/`
- Synchronous try-on processing (3-second mock delay)

**Models (models.py)**:
- `User` - authentication with `is_profile_complete` flag gating feature access, `is_admin` for admin routes
- `Product` - catalog items with images
- `Appointment` - booking records linked to users

**Key middleware behavior**: Incomplete profiles can only access `/profile`, `/logout`, `/static/*`. All other routes redirect to `/profile`.

## Route Summary

| Route | Auth | Purpose |
|-------|------|---------|
| `/` | No | Product grid homepage |
| `/register`, `/login` | No | Authentication |
| `/profile` | Yes | Profile photo upload (required before features) |
| `/product/<id>` | Yes | Product detail with try-on |
| `/try-on/<id>` | Yes | POST - virtual try-on processor |
| `/book-appointment` | Yes | POST - create appointment |
| `/appointments` | Yes | View user's appointments |
| `/admin/seed` | No | Seed demo products |
| `/admin/products` | Admin | List all products |
| `/admin/products/add` | Admin | Add new product |
| `/admin/products/<id>/edit` | Admin | Edit product |
| `/admin/products/<id>/delete` | Admin | POST - delete product |

## Environment Variables

Required in `.env` (see `.env.example`):
- `SECRET_KEY` - Flask secret key
- `DATABASE_URL` - PostgreSQL connection string (format: `postgresql://user:pass@host:port/db`)

## File Upload Config

- Max size: 16MB
- Allowed: png, jpg, jpeg, gif, webp
- Storage: `static/uploads/`
- Helper functions: `allowed_file()`, `save_uploaded_file()` in app.py

## Notes

- Virtual try-on is currently mocked (copies product image after 3-second delay)
- Appointment date/time uses free-text input (no validation)
- No automated test suite
- Loading overlay triggered by forms with `.try-on-form` class or `data-loading="true"` attribute
- Admin access controlled by `@admin_required` decorator checking `User.is_admin` flag
