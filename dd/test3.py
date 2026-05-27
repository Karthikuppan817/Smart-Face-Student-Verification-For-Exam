from flask import Flask, render_template, make_response
import pdfkit
import os

app = Flask(__name__)

# Path where PDF will be saved
PDF_SAVE_PATH = os.path.join(os.getcwd(), 'saved_page.pdf')

@app.route('/')
def home():
    return render_template('template.html')

@app.route('/generate-pdf')
def generate_pdf():
    rendered = render_template('template.html')
    pdf = pdfkit.from_string(rendered, False)  # False returns binary content

    # Save PDF to root directory
    with open(PDF_SAVE_PATH, 'wb') as f:
        f.write(pdf)

    return f"PDF saved as: {PDF_SAVE_PATH}"

if __name__ == '__main__':
    app.run(debug=True)
