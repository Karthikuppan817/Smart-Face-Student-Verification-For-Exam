import pdfkit

path_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)

html = """
<html>
  <body>
    <h1>Test PDF</h1>
    <p>Generated using wkhtmltopdf!</p>
  </body>
</html>
"""

pdfkit.from_string(html, "output.pdf", configuration=config)
