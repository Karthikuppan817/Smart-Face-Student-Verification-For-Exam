from app import app, generate_pdf_for_id

student_ids = ["S001"]

with app.app_context():  # Important: wrap ALL calls within one context block
    for sid in student_ids:
        path = generate_pdf_for_id(sid)
        print(f"Generated: {path}")
