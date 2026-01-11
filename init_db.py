"""
Database Initialization Script
Run this script to create all database tables.
"""

from app import app, db
from models import User, Product, Appointment

def init_database():
    """Initialize the database and create all tables."""
    with app.app_context():
        # Create all tables
        db.create_all()
        print("✅ Database tables created successfully!")
        
        # Display table info
        print("\nCreated tables:")
        for table in db.metadata.tables:
            print(f"  - {table}")

def seed_demo_data():
    """Seed the database with demo products."""
    with app.app_context():
        # Check if products already exist
        if Product.query.count() > 0:
            print("⚠️  Demo data already exists. Skipping seed.")
            return
        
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
        print("✅ Demo products seeded successfully!")

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == '--seed':
        init_database()
        seed_demo_data()
    else:
        init_database()
        print("\nTo seed demo data, run: python init_db.py --seed")
