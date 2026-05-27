Smart Face Student Verification
AI-powered digital hall ticket verification using facial recognition for secure exam access control

--- ----

exam-verification/ ├── database/ # Student records (name, roll no, photo) ├── dataset/ # Face training image samples ├── dd/ # Detected/processed data store ├── detect/ # Haarcascade / detection models ├── face_detector/ # Core face recognition module ├── camera.py # Live webcam capture ├── camera11.py # Multi-stream camera handler ├── camera1a.py # Alternate camera config ├── camera2.py # Secondary camera support ├── main.py # Entry point — exam gate ├── output.pdf # Generated digital hall ticket ├── test11.py # Unit tests ├── testimg.py # Image pipeline tests └── user.txt # Registered student list

--- ---

How it works
📷 Capture face
→
🔍 Detect landmarks
→
🧠 Encode face
→
🗃 Match database
→
📄 Generate hall ticket
1
Student registration
Admin registers students by storing name, roll number, subject list, and reference face photo into the database/ and dataset/ folders. Face encodings are pre-computed.

2
Live face capture
camera.py opens webcam feed, detects face using Haar cascade from detect/, and crops the face ROI for processing.

3
Face recognition
face_detector/ encodes the live face using dlib's 128-d descriptor and compares it against all registered encodings using Euclidean distance with a threshold of 0.5.

4
Identity verification
main.py cross-checks the matched student against user.txt to confirm enrollment, exam eligibility, and fee/attendance status.

5
Digital hall ticket generation
On successful verification, a PDF hall ticket is generated with student photo, name, roll number, exam schedule, and QR code. Output saved to output.pdf.


--- ---

Prerequisites
pip install face_recognition opencv-python dlib
pip install reportlab pillow numpy
pip install qrcode[pil]
