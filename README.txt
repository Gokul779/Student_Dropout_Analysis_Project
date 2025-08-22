Project Folder Structure:

student_dropout_analysis_login/
│
├── backend/
│   └── app.py              # Flask backend with login and analytics
│
├── database/
│   └── schema.sql          # SQL schema with sample data
│
├── frontend/
│   └── index.html          # HTML + Chart.js + login interface
│
└── README.txt              # Project blueprint and usage

Run Instructions:
1. Import 'schema.sql' into MySQL
2. Install Python dependencies:
   pip install flask flask-cors mysql-connector-python
3. Run backend:
   python app.py
4. Open 'frontend/index.html' in a browser
