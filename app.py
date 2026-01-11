"""
Fashion E-Commerce Application
Flask-based application with PostgreSQL, Flask-Login, and local file storage.
"""

import os
import time
import shutil
import uuid
from datetime import datetime
from functools import wraps

from flask import (
    Flask, render_template, redirect, url_for, flash, 
    request, current_app, send_from_directory
)
from flask_login import (
    LoginManager, login_user, logout_user, 
    login_required, current_user
)
from werkzeug.utils import secure_filename

from models import db, User, Product, Appointment

# =============================================================================
# Application Factory & Configuration
# =============================================================================

def create_app():
    """Application factory pattern."""
    app = Flask(__name__)
    
    # Configuration
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # PostgreSQL Database Configuration
    # Format: postgresql://username:password@host:port/database_name
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
        'DATABASE_URL', 
        'postgresql://postgres:postgres@localhost:5432/fashion_ecommerce'
    )
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    # File Upload Configuration
    app.config['UPLOAD_FOLDER'] = os.path.join(app.static_folder, 'uploads')
    app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
    app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    
    # Ensure upload directory exists
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Initialize extensions
    db.init_app(app)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Register middleware
    register_middleware(app)
    
    # Register routes
    register_routes(app)
    
    return app


# =============================================================================
# Middleware - Profile Completion Check
# =============================================================================

def register_middleware(app):
    """Register before_request middleware for profile completion check."""
    
    @app.before_request
    def check_profile_completion():
        """
        Middleware to enforce profile completion.
        If logged-in user has is_profile_complete == False, redirect to /profile.
        Exceptions: /profile, /logout, and static assets.
        """
        # Skip check for non-authenticated users
        if not current_user.is_authenticated:
            return None
        
        # Skip check if profile is already complete
        if current_user.is_profile_complete:
            return None
        
        # Define allowed endpoints for incomplete profiles
        allowed_endpoints = {'profile', 'logout', 'static'}
        
        # Get current endpoint
        endpoint = request.endpoint
        
        # Allow static files
        if endpoint and endpoint in allowed_endpoints:
            return None
        
        # Allow static file requests by path
        if request.path.startswith('/static/'):
            return None
        
        # Redirect to profile page
        flash('Please complete your profile by uploading a photo.', 'warning')
        return redirect(url_for('profile'))


# =============================================================================
# Helper Functions
# =============================================================================

def allowed_file(filename):
    """Check if the file extension is allowed."""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']


def admin_required(f):
    """Decorator to restrict access to admin users only."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('login'))
        if not current_user.is_admin:
            flash('Access denied. Admin privileges required.', 'danger')
            return redirect(url_for('home'))
        return f(*args, **kwargs)
    return decorated_function


def save_uploaded_file(file, prefix=''):
    """
    Save an uploaded file with a unique filename.
    Returns the relative path from static folder.
    """
    if file and allowed_file(file.filename):
        # Generate unique filename
        ext = file.filename.rsplit('.', 1)[1].lower()
        unique_filename = f"{prefix}{uuid.uuid4().hex}.{ext}"
        
        # Save file
        filepath = os.path.join(current_app.config['UPLOAD_FOLDER'], unique_filename)
        file.save(filepath)
        
        # Return relative path for database storage
        return f"uploads/{unique_filename}"
    return None


# =============================================================================
# Routes
# =============================================================================

def register_routes(app):
    """Register all application routes."""
    
    # -------------------------------------------------------------------------
    # Authentication Routes
    # -------------------------------------------------------------------------
    
    @app.route('/register', methods=['GET', 'POST'])
    def register():
        """User registration page."""
        if current_user.is_authenticated:
            return redirect(url_for('home'))
        
        if request.method == 'POST':
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            
            # Validation
            errors = []
            if not email:
                errors.append('Email is required.')
            if not password:
                errors.append('Password is required.')
            if len(password) < 6:
                errors.append('Password must be at least 6 characters.')
            if password != confirm_password:
                errors.append('Passwords do not match.')
            if User.query.filter_by(email=email).first():
                errors.append('Email already registered.')
            
            if errors:
                for error in errors:
                    flash(error, 'danger')
                return render_template('register.html')
            
            # Create user
            user = User(email=email)
            user.set_password(password)
            db.session.add(user)
            db.session.commit()
            
            flash('Registration successful! Please log in.', 'success')
            return redirect(url_for('login'))
        
        return render_template('register.html')
    
    
    @app.route('/login', methods=['GET', 'POST'])
    def login():
        """User login page."""
        if current_user.is_authenticated:
            return redirect(url_for('home'))
        
        if request.method == 'POST':
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            remember = request.form.get('remember', False)
            
            user = User.query.filter_by(email=email).first()
            
            if user and user.check_password(password):
                login_user(user, remember=remember)
                flash('Welcome back!', 'success')
                
                # Redirect to next page or home
                next_page = request.args.get('next')
                if next_page:
                    return redirect(next_page)
                return redirect(url_for('home'))
            
            flash('Invalid email or password.', 'danger')
        
        return render_template('login.html')
    
    
    @app.route('/logout')
    @login_required
    def logout():
        """Log out the current user."""
        logout_user()
        flash('You have been logged out.', 'info')
        return redirect(url_for('login'))
    
    
    # -------------------------------------------------------------------------
    # Profile Routes
    # -------------------------------------------------------------------------
    
    @app.route('/profile', methods=['GET', 'POST'])
    @login_required
    def profile():
        """User profile page with photo upload."""
        if request.method == 'POST':
            # Handle file upload
            if 'profile_photo' not in request.files:
                flash('No file selected.', 'danger')
                return render_template('profile.html')
            
            file = request.files['profile_photo']
            
            if file.filename == '':
                flash('No file selected.', 'danger')
                return render_template('profile.html')
            
            if not allowed_file(file.filename):
                flash('Invalid file type. Please upload an image (PNG, JPG, JPEG, GIF, WEBP).', 'danger')
                return render_template('profile.html')
            
            # Save the file
            image_path = save_uploaded_file(file, prefix='profile_')
            
            if image_path:
                # Delete old profile image if exists
                if current_user.profile_image_path:
                    old_path = os.path.join(app.static_folder, current_user.profile_image_path)
                    if os.path.exists(old_path):
                        os.remove(old_path)
                
                # Update user profile
                current_user.profile_image_path = image_path
                current_user.is_profile_complete = True
                db.session.commit()
                
                flash('Profile photo uploaded successfully!', 'success')
                return redirect(url_for('home'))
            else:
                flash('Error uploading file. Please try again.', 'danger')
        
        return render_template('profile.html')
    
    
    # -------------------------------------------------------------------------
    # Main Pages
    # -------------------------------------------------------------------------
    
    @app.route('/')
    def home():
        """Home page with product listing."""
        products = Product.query.order_by(Product.created_at.desc()).all()
        return render_template('home.html', products=products)
    
    
    @app.route('/product/<int:product_id>')
    @login_required
    def product(product_id):
        """Individual product page with TRY ON ME feature."""
        product = Product.query.get_or_404(product_id)
        return render_template('product.html', product=product)
    
    
    # -------------------------------------------------------------------------
    # Try-On Feature (Synchronous Processing)
    # -------------------------------------------------------------------------
    
    @app.route('/try-on/<int:product_id>', methods=['POST'])
    @login_required
    def try_on(product_id):
        """
        Process try-on request synchronously.
        Simulates AI processing with a delay and generates a mock result.
        """
        product = Product.query.get_or_404(product_id)
        
        # Simulate processing delay (e.g., AI model inference)
        time.sleep(3)
        
        # Mock result generation: Copy product image to a new file
        # In production, this would be replaced with actual AI processing
        result_filename = f"result_{uuid.uuid4().hex}.jpg"
        result_path = os.path.join(app.config['UPLOAD_FOLDER'], result_filename)
        
        # Copy product image as mock result
        source_path = os.path.join(app.static_folder, product.image_path)
        if os.path.exists(source_path):
            shutil.copy(source_path, result_path)
        else:
            # If product image doesn't exist, create a placeholder
            # In production, handle this more gracefully
            flash('Product image not found.', 'warning')
            return redirect(url_for('product', product_id=product_id))
        
        # Store result path for display
        result_image_path = f"uploads/{result_filename}"
        
        return render_template(
            'result.html', 
            product=product, 
            result_image_path=result_image_path,
            user=current_user
        )
    
    
    # -------------------------------------------------------------------------
    # Appointment Booking
    # -------------------------------------------------------------------------
    
    @app.route('/book-appointment', methods=['POST'])
    @login_required
    def book_appointment():
        """Book a styling appointment."""
        date_time_text = request.form.get('date_time_text', '').strip()
        notes = request.form.get('notes', '').strip()
        
        if not date_time_text:
            flash('Please enter a preferred date and time.', 'danger')
            return redirect(request.referrer or url_for('home'))
        
        # Create appointment
        appointment = Appointment(
            user_id=current_user.id,
            date_time_text=date_time_text,
            notes=notes,
            status='pending'
        )
        db.session.add(appointment)
        db.session.commit()
        
        flash(f'Appointment booked for {date_time_text}! We will contact you soon.', 'success')
        return redirect(url_for('appointments'))
    
    
    @app.route('/appointments')
    @login_required
    def appointments():
        """View user's appointments."""
        user_appointments = Appointment.query.filter_by(user_id=current_user.id)\
            .order_by(Appointment.created_at.desc()).all()
        return render_template('appointments.html', appointments=user_appointments)
    
    
    # -------------------------------------------------------------------------
    # Admin Routes (for seeding demo data)
    # -------------------------------------------------------------------------
    
    @app.route('/admin/seed')
    def seed_data():
        """Seed demo products (for development only)."""
        # Check if products already exist
        if Product.query.count() > 0:
            flash('Demo data already exists.', 'info')
            return redirect(url_for('home'))
        
        # Create demo products
        demo_products = [
            Product(
                name='Elegant Summer Dress',
                image_path='uploads/demo_dress.jpg',
                price=89.99,
                description='A beautiful floral summer dress perfect for any occasion.'
            ),
            Product(
                name='Classic Denim Jacket',
                image_path='uploads/demo_jacket.jpg',
                price=129.99,
                description='Timeless denim jacket that pairs well with everything.'
            ),
            Product(
                name='Silk Evening Blouse',
                image_path='uploads/demo_blouse.jpg',
                price=79.99,
                description='Luxurious silk blouse for elegant evening wear.'
            ),
            Product(
                name='Tailored Wool Coat',
                image_path='uploads/demo_coat.jpg',
                price=249.99,
                description='Premium wool coat with impeccable tailoring.'
            ),
        ]
        
        for product in demo_products:
            db.session.add(product)
        
        db.session.commit()
        flash('Demo products created successfully!', 'success')
        return redirect(url_for('home'))


    # -------------------------------------------------------------------------
    # Admin Product Management Routes
    # -------------------------------------------------------------------------

    @app.route('/admin/products')
    @admin_required
    def admin_products():
        """Admin page to list all products."""
        products = Product.query.order_by(Product.created_at.desc()).all()
        return render_template('admin/products.html', products=products)


    @app.route('/admin/products/add', methods=['GET', 'POST'])
    @admin_required
    def admin_add_product():
        """Admin page to add a new product."""
        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            price = request.form.get('price', '').strip()
            description = request.form.get('description', '').strip()

            # Validation
            errors = []
            if not name:
                errors.append('Product name is required.')
            if not price:
                errors.append('Price is required.')
            else:
                try:
                    price = float(price)
                    if price < 0:
                        errors.append('Price must be a positive number.')
                except ValueError:
                    errors.append('Price must be a valid number.')

            # Check for image
            if 'product_image' not in request.files:
                errors.append('Product image is required.')
            else:
                file = request.files['product_image']
                if file.filename == '':
                    errors.append('Product image is required.')
                elif not allowed_file(file.filename):
                    errors.append('Invalid file type. Please upload an image (PNG, JPG, JPEG, GIF, WEBP).')

            if errors:
                for error in errors:
                    flash(error, 'danger')
                return render_template('admin/product_form.html', product=None)

            # Save the image
            image_path = save_uploaded_file(request.files['product_image'], prefix='product_')

            if not image_path:
                flash('Error uploading image. Please try again.', 'danger')
                return render_template('admin/product_form.html', product=None)

            # Create product
            product = Product(
                name=name,
                price=price,
                image_path=image_path,
                description=description or None
            )
            db.session.add(product)
            db.session.commit()

            flash(f'Product "{name}" added successfully!', 'success')
            return redirect(url_for('admin_products'))

        return render_template('admin/product_form.html', product=None)


    @app.route('/admin/products/<int:product_id>/edit', methods=['GET', 'POST'])
    @admin_required
    def admin_edit_product(product_id):
        """Admin page to edit an existing product."""
        product = Product.query.get_or_404(product_id)

        if request.method == 'POST':
            name = request.form.get('name', '').strip()
            price = request.form.get('price', '').strip()
            description = request.form.get('description', '').strip()

            # Validation
            errors = []
            if not name:
                errors.append('Product name is required.')
            if not price:
                errors.append('Price is required.')
            else:
                try:
                    price = float(price)
                    if price < 0:
                        errors.append('Price must be a positive number.')
                except ValueError:
                    errors.append('Price must be a valid number.')

            if errors:
                for error in errors:
                    flash(error, 'danger')
                return render_template('admin/product_form.html', product=product)

            # Handle image update (optional for edit)
            if 'product_image' in request.files:
                file = request.files['product_image']
                if file.filename != '':
                    if not allowed_file(file.filename):
                        flash('Invalid file type. Please upload an image (PNG, JPG, JPEG, GIF, WEBP).', 'danger')
                        return render_template('admin/product_form.html', product=product)

                    # Save new image
                    new_image_path = save_uploaded_file(file, prefix='product_')

                    if new_image_path:
                        # Delete old image
                        old_path = os.path.join(app.static_folder, product.image_path)
                        if os.path.exists(old_path):
                            os.remove(old_path)
                        product.image_path = new_image_path
                    else:
                        flash('Error uploading new image. Keeping existing image.', 'warning')

            # Update product
            product.name = name
            product.price = price
            product.description = description or None
            db.session.commit()

            flash(f'Product "{name}" updated successfully!', 'success')
            return redirect(url_for('admin_products'))

        return render_template('admin/product_form.html', product=product)


    @app.route('/admin/products/<int:product_id>/delete', methods=['POST'])
    @admin_required
    def admin_delete_product(product_id):
        """Admin route to delete a product."""
        product = Product.query.get_or_404(product_id)
        product_name = product.name

        # Delete product image
        image_path = os.path.join(app.static_folder, product.image_path)
        if os.path.exists(image_path):
            os.remove(image_path)

        # Delete product from database
        db.session.delete(product)
        db.session.commit()

        flash(f'Product "{product_name}" deleted successfully!', 'success')
        return redirect(url_for('admin_products'))


# =============================================================================
# Application Entry Point
# =============================================================================

app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
