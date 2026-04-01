from app import db, app

if __name__ == "__main__":
    with app.app_context():
        db.drop_all()  # Drops all tables
        db.create_all()  # Recreates all tables based on the models
        print("Database tables dropped and recreated successfully!")