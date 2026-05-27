from flask import Flask, render_template
import pdfkit

app = Flask(__name__)
path_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)

@app.route('/generate-pdf')
def generate_pdf():
    # Render the HTML from a template
    rendered = render_template('test2.html', sid='S001')
    print(rendered)
    # Convert HTML to PDF and save
    pdfkit.from_string(rendered, 'output1.pdf',configuration=config)

    return "PDF generated and saved as output.pdf"
