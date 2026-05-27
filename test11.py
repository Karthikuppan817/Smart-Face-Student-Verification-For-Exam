from flask import Flask, render_template_string, send_file
import imgkit
from io import BytesIO

app = Flask(__name__)

# Sample HTML content
html_content = """
<!DOCTYPE html>
<html>
<head>
    <style>
        table, th, td {
            border: 1px solid black;
            border-collapse: collapse;
        }
        th, td {
            padding: 10px;
        }
    </style>
</head>
<body>
    <h2>Employee Table</h2>
    <table>
        <tr><th>Name</th><th>Age</th><th>Department</th></tr>
        <tr><td>Alice</td><td>24</td><td>HR</td></tr>
        <tr><td>Bob</td><td>27</td><td>Engineering</td></tr>
        <tr><td>Charlie</td><td>22</td><td>Sales</td></tr>
    </table>
</body>
</html>
"""

@app.route('/html-to-image')
def html_to_image():
    options = {
        'format': 'png',
        'encoding': "UTF-8",
    }

    # Convert HTML to image
    img_data = imgkit.from_string(html_content, False, options=options)

    return send_file(BytesIO(img_data), mimetype='image/png', download_name='html_page.png')

if __name__ == '__main__':
    app.run(debug=True)
