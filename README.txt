SMARTCAREER AI - UPDATED PROJECT
Run locally: py -m venv venv; activate it; pip install -r requirements.txt; python app.py
Open http://127.0.0.1:5000

Includes 46 illustrative role profiles; skill matching; top 20 roles in resume analysis; optional city-text filter or Anywhere in India; detected-skills chart; sidebar-inspired dashboard; application tracker; in-app notifications when a status changes; Gunicorn dependency and PORT-aware startup.

Limitations: job/company combinations are sample data, not live vacancies or endorsements. Location filtering matches city text, not GPS or distance. Match percentage is skill keyword coverage, not hiring probability or an official ATS score. The skills chart shows keyword detection, not proficiency. The app cannot know a company's decision unless an authorized user updates the application status; email alerts require an email provider. Before public deployment, configure persistent database/private file storage, secure SECRET_KEY, HTTPS, CSRF protection, file scanning, retention/deletion controls, rate limits and a privacy notice.
