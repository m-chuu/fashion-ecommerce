# Fashion E-Commerce Application

A Flask-based fashion e-commerce application with virtual try-on features, user authentication, and appointment booking.

## 🗂️ Project Structure

```
fashion-ecommerce/
├── app.py                 # Main Flask application
├── models.py              # SQLAlchemy database models
├── init_db.py             # Database initialization script
├── requirements.txt       # Python dependencies
├── .env.example           # Environment variables template
├── README.md              # This file
├── static/
│   ├── css/
│   │   └── style.css      # Application styles
│   └── uploads/           # User uploads & product images
└── templates/
    ├── base.html          # Base template with navigation & loading overlay
    ├── home.html          # Home page with product grid
    ├── login.html         # User login page
    ├── register.html      # User registration page
    ├── profile.html       # Profile completion/photo upload
    ├── product.html       # Product detail with try-on feature
    ├── result.html        # Try-on result with booking form
    └── appointments.html  # User appointments list
```

## 🚀 Setup Instructions

### Prerequisites

- Python 3.10+
- PostgreSQL 13+
- pip (Python package manager)

### Step 1: Clone/Create the Project

```bash
# Navigate to project directory
cd fashion-ecommerce
```

### Step 2: Create and Activate Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Set Up PostgreSQL Database

```bash
# Connect to PostgreSQL
psql -U postgres

# Create the database
CREATE DATABASE fashion_ecommerce;

# Exit psql
\q
```

### Step 5: Configure Environment Variables

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your actual values
# - Update DATABASE_URL with your PostgreSQL credentials
# - Generate a strong SECRET_KEY for production
```

### Step 6: Initialize Database Tables

```bash
# Create tables only
python init_db.py

# OR create tables and seed demo products
python init_db.py --seed
```

### Step 7: Run the Application

```bash
# Development server
python app.py

# OR using Flask CLI
flask run --debug
```

The application will be available at: **http://localhost:5000**

## 📋 Features

### User Authentication
- Registration with email/password
- Login with remember me option
- Secure password hashing (Werkzeug)

### Profile Completion Flow
- **Middleware enforcement**: Users with incomplete profiles are redirected to `/profile`
- Profile photo upload required before accessing main features
- Allowed routes for incomplete profiles: `/profile`, `/logout`, `/static/*`

### Product Catalog
- Product grid with images and prices
- Individual product pages
- Demo data seeding via `/admin/seed` or CLI

### Virtual Try-On
- Synchronous processing with `time.sleep(3)` delay
- Loading overlay displays during processing
- Mock result generation (copies product image)
- Results displayed on dedicated page

### Appointment Booking
- Book styling appointments from result page
- Free-text date/time input
- View appointment history with status

## 🔧 Technical Details

### Database Models

**User**
- `id` (Integer, Primary Key)
- `email` (String, Unique)
- `password_hash` (String)
- `is_profile_complete` (Boolean, Default: False)
- `profile_image_path` (String, Nullable)

**Product**
- `id` (Integer, Primary Key)
- `name` (String)
- `image_path` (String)
- `price` (Decimal)
- `description` (Text, Optional)

**Appointment**
- `id` (Integer, Primary Key)
- `user_id` (Foreign Key → User)
- `date_time_text` (String)
- `status` (String, Default: 'pending')
- `notes` (Text, Optional)

### Middleware Logic

The `@before_request` middleware enforces profile completion:

```python
1. Skip if user not authenticated
2. Skip if profile already complete
3. Allow access to: /profile, /logout, /static/*
4. Redirect all other routes to /profile
```

### File Upload Configuration

- Max file size: 16MB
- Allowed extensions: PNG, JPG, JPEG, GIF, WEBP
- Storage location: `static/uploads/`
- Files renamed with UUID for uniqueness

## 🎨 UI Components

### Loading Overlay
- Automatically shows when `.try-on-form` is submitted
- Displays spinner animation and processing message
- Can be customized via `data-loading` and `data-loading-message` attributes

### Flash Messages
- Styled alerts for success, danger, warning, info
- Dismissible with close button

## 📝 API Routes

| Route | Method | Auth | Description |
|-------|--------|------|-------------|
| `/` | GET | No | Home page with products |
| `/register` | GET/POST | No | User registration |
| `/login` | GET/POST | No | User login |
| `/logout` | GET | Yes | Logout user |
| `/profile` | GET/POST | Yes | Profile photo upload |
| `/product/<id>` | GET | Yes | Product detail page |
| `/try-on/<id>` | POST | Yes | Process virtual try-on |
| `/book-appointment` | POST | Yes | Book appointment |
| `/appointments` | GET | Yes | View appointments |
| `/admin/seed` | GET | No | Seed demo products |

## 🔒 Security Notes

1. **Change SECRET_KEY** in production
2. **Use environment variables** for sensitive configuration
3. **Enable HTTPS** in production
4. **Validate file uploads** (already implemented)
5. **Use a production WSGI server** (Gunicorn included)

## 🚢 Production Deployment

```bash
# Using Gunicorn
gunicorn -w 4 -b 0.0.0.0:8000 app:app

# With environment variables
DATABASE_URL=postgresql://user:pass@host/db SECRET_KEY=your-key gunicorn app:app
```

## 📄 License

This project is provided as-is for educational and development purposes.
