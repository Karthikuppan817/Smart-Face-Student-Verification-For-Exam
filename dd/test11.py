import pdfkit

path_wkhtmltopdf = r"C:\Program Files\wkhtmltopdf\bin\wkhtmltopdf.exe"
config = pdfkit.configuration(wkhtmltopdf=path_wkhtmltopdf)


html="""
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>Student Hall Ticket</title>
  <style>
    body {
      font-family: Arial, sans-serif;
      background: #f4f4f4;
      padding: 20px;
    }
    .ticket {
      max-width: 800px;
      margin: auto;
      background: #fff;
      padding: 30px;
      border: 2px solid #000;
      border-radius: 10px;
    }
    .header {
      text-align: center;
      border-bottom: 2px solid #000;
      padding-bottom: 15px;
      margin-bottom: 20px;
    }
    .header h1 {
      margin: 0;
      font-size: 24px;
    }
    .student-info {
      display: flex;
      justify-content: space-between;
      margin-bottom: 20px;
    }
    .photo {
      width: 100px;
      height: 120px;
      border: 1px solid #000;
      background: #eee;
      text-align: center;
      line-height: 120px;
      font-size: 12px;
    }
    .details {
      flex: 1;
      padding-left: 20px;
    }
    .details p {
      margin: 5px 0;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      margin-bottom: 20px;
    }
    th, td {
      border: 1px solid #000;
      padding: 8px;
      text-align: left;
    }
    th {
      background: #f0f0f0;
    }
    .instructions {
      border-top: 2px solid #000;
      padding-top: 15px;
      margin-top: 20px;
    }
    .instructions ul {
      margin: 0;
      padding-left: 20px;
    }
    .instructions li {
      margin-bottom: 5px;
    }
    .signatures {
      display: flex;
      justify-content: space-between;
      margin-top: 40px;
    }
    .signature-block {
      text-align: center;
      width: 45%;
    }
    .signature-block .line {
      border-top: 1px solid #000;
      margin-top: 50px;
      padding-top: 5px;
    }
  </style>
</head>
<body>
 <div id="ticket">


<div class="ticket">
  <div class="header">
    <h1>XSS</h1>
    <p>Student Hall Ticket - Board</p>
  </div>

  <div class="student-info">
    <div class="photo"><img src="static/photo/S001.jpg" width="100" height="120"></div>
    <div class="details">
      <p><strong>Name:</strong> Raj</p>
      <p><strong>Register No:</strong> S001</p>
      <p><strong>Department:</strong> CSE</p>
      <p><strong>Batch:</strong> 2021-2025</p>
    </div>
  </div>

  <h3>Exam Schedule</h3>
  <table>
    <thead>
      <tr>
        <th>Subject Code</th>
        <th>Subject Name</th>
        <th>Exam Date</th>
        <th>Time</th>
      </tr>
    </thead>
    <tbody>
	
      <tr>
        <td>SE1</td>
        <td>Python</td>
        <td>22-04-2025</td>
        <td>10:00 AM - 1:00 PM</td>
      </tr>
	
   
    </tbody>
  </table>

  <div class="instructions">
    <h3>Instructions to Candidates</h3>
    <ul>
      <li>Carry this hall ticket and a valid photo ID to the exam center.</li>
      <li>Report to the exam hall 30 minutes before the exam starts.</li>
      <li>Mobile phones, smart watches, and electronic gadgets are strictly prohibited.</li>
      <li>No student will be allowed to enter the exam hall after 30 minutes of the exam start time.</li>
    </ul>
  </div>

  <div class="signatures">
    <div class="signature-block">
      <div class="line">Controller of Examinations</div>
    </div>
    <div class="signature-block">
      <div class="line">Signature of Student</div>
    </div>
  </div>
</div>



 </div>
 
</body>
</html>

"""

pdfkit.from_string(html, "output.pdf", configuration=config)
