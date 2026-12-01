from sqlalchemy.orm import Session
from models import base
from database import get_db, engine, SessionLocal
from fastapi import Depends

def init_db(db: Session = Depends(get_db)):
    available_labs = [
        {
            "id": 1,
            "name": "Simple Login",
            "description": "Northstar workspace: practice SQL injection and weak authentication against a realistic sign-in portal with a guided lab tutor.",
            "external_url": "https://login-system-6tla.onrender.com/",
        },
        {
            "id": 2,
            "name": "Blog",
            "description": "The Signal: practice reflected and stored XSS in search, posts, and comments with copy-ready test payloads and a reset button.",
            "external_url": "https://xss-blog-site.onrender.com/",
        },
        {
            "id": 3,
            "name": "Ecommerce",
            "description": "Arc Supply Co.: practice IDOR and missing authorization across order history, checkout, and an unprotected operations console.",
            "external_url": "https://e-commerce-b6wh.onrender.com/",
        },
        {
            "id": 4,
            "name": "File Upload",
            "description": "PixVault: practice unsafe file-upload validation with a safe, simulated execution report and an unprotected file console.",
            "external_url": "https://file-upload-mlnv.onrender.com/",
        },
    ]

    # Create or update lab records in database
    for lab_data in available_labs:
        db_lab = db.query(base.Lab).filter(base.Lab.id == lab_data['id']).first()
        if not db_lab:
            db_lab = base.Lab(
                id=lab_data['id'],
                name=lab_data['name'],
                description=lab_data['description'],
                external_url=lab_data['external_url']
            )
            print(f"Adding lab {lab_data['name']} to DB")
            db.add(db_lab)
        else:
            db_lab.name = lab_data['name']
            db_lab.description = lab_data['description']
            db_lab.external_url = lab_data['external_url']
            print(f"Updating lab {lab_data['name']} in DB")

    db.commit()
    print("Labs initialized in the Database.")

if __name__ == "__main__":
    base.Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        init_db(db)
    finally:
        db.close()
