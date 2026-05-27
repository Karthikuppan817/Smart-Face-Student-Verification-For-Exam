from flask import Flask, render_template
import pdfkit

app = Flask(__name__)

def generate_pdf_for_id(student_id):
    with app.app_context():
        html = render_template("test2.html", sid=student_id)
        path = f"static/upload/{student_id}.pdf"
        config = pdfkit.configuration(wkhtmltopdf=r'C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe')
        pdfkit.from_string(html, pdf_path, configuration=config)
        return path
