import os, re, sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from pypdf import PdfReader
from docx import Document
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "change-this-secret-key")
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
DB = "smartcareer.db"

# Demo dataset only. These are not verified live vacancies.
JOBS = [
    {'title': 'Python Developer', 'company': 'TCS', 'location': 'Bengaluru', 'skills': ['python', 'sql', 'flask', 'git'], 'level': 'Fresher / Experienced'},
    {'title': 'Junior Data Analyst', 'company': 'Infosys', 'location': 'Pune', 'skills': ['python', 'sql', 'excel', 'power bi'], 'level': 'Fresher / Experienced'},
    {'title': 'Frontend Developer', 'company': 'Wipro', 'location': 'Hyderabad', 'skills': ['html', 'css', 'javascript', 'react'], 'level': 'Fresher / Experienced'},
    {'title': 'Machine Learning Engineer', 'company': 'IBM', 'location': 'Bengaluru', 'skills': ['python', 'machine learning', 'pandas', 'scikit-learn'], 'level': 'Experienced'},
    {'title': 'Java Developer', 'company': 'Cognizant', 'location': 'Chennai', 'skills': ['java', 'oops', 'sql', 'spring'], 'level': 'Fresher / Experienced'},
    {'title': 'Cybersecurity Analyst', 'company': 'Tech Mahindra', 'location': 'Pune', 'skills': ['networking', 'linux', 'cybersecurity', 'python'], 'level': 'Fresher / Experienced'},
    {'title': 'UI/UX Designer', 'company': 'Capgemini', 'location': 'Mumbai', 'skills': ['figma', 'ui design', 'wireframing', 'prototyping'], 'level': 'Fresher / Experienced'},
    {'title': 'Cloud Engineer', 'company': 'Amazon', 'location': 'Hyderabad', 'skills': ['aws', 'linux', 'python', 'networking'], 'level': 'Experienced'},
    {'title': 'Database Administrator', 'company': 'Oracle', 'location': 'Bengaluru', 'skills': ['sql', 'database', 'linux', 'python'], 'level': 'Fresher / Experienced'},
    {'title': 'Business Analyst', 'company': 'Deloitte', 'location': 'Gurugram', 'skills': ['excel', 'sql', 'communication', 'data analysis'], 'level': 'Fresher / Experienced'},
    {'title': 'DevOps Engineer', 'company': 'LTIMindtree', 'location': 'Chennai', 'skills': ['linux', 'python', 'git', 'docker'], 'level': 'Experienced'},
    {'title': 'Android Developer', 'company': 'Samsung', 'location': 'Noida', 'skills': ['java', 'kotlin', 'git', 'android'], 'level': 'Fresher / Experienced'},
    {'title': 'Software Tester', 'company': 'HCLTech', 'location': 'Noida', 'skills': ['python', 'java', 'sql', 'testing'], 'level': 'Fresher / Experienced'},
    {'title': 'Network Engineer', 'company': 'Cisco', 'location': 'Bengaluru', 'skills': ['networking', 'linux', 'cybersecurity'], 'level': 'Fresher / Experienced'},
    {'title': 'Data Scientist', 'company': 'Fractal Analytics', 'location': 'Mumbai', 'skills': ['python', 'machine learning', 'pandas', 'sql'], 'level': 'Experienced'},
    {'title': 'HR Analyst', 'company': 'Genpact', 'location': 'Gurugram', 'skills': ['excel', 'communication', 'data analysis'], 'level': 'Fresher / Experienced'},
    {'title': 'Graphic Designer', 'company': 'Adobe', 'location': 'Noida', 'skills': ['figma', 'photoshop', 'ui design'], 'level': 'Fresher / Experienced'},
    {'title': 'Technical Support Engineer', 'company': 'Dell', 'location': 'Hyderabad', 'skills': ['networking', 'linux', 'communication'], 'level': 'Fresher / Experienced'},
    {'title': 'Full Stack Developer', 'company': 'Persistent Systems', 'location': 'Pune', 'skills': ['html', 'css', 'javascript', 'python', 'sql'], 'level': 'Fresher / Experienced'},
    {'title': 'C++ Developer', 'company': 'L&T Technology Services', 'location': 'Vadodara', 'skills': ['c++', 'oops', 'data structures', 'git'], 'level': 'Fresher / Experienced'},
    {'title': 'Python Intern', 'company': 'Zoho', 'location': 'Chennai', 'skills': ['python', 'sql', 'git'], 'level': 'Internship / Fresher'},
    {'title': 'React Developer', 'company': 'Mphasis', 'location': 'Bengaluru', 'skills': ['javascript', 'react', 'html', 'css'], 'level': 'Fresher / Experienced'},
    {'title': 'Power BI Developer', 'company': 'WNS', 'location': 'Pune', 'skills': ['power bi', 'sql', 'excel', 'data analysis'], 'level': 'Fresher / Experienced'},
    {'title': 'AI Engineer', 'company': 'NVIDIA', 'location': 'Pune', 'skills': ['python', 'machine learning', 'deep learning'], 'level': 'Experienced'},
    {'title': 'Information Security Analyst', 'company': 'Quick Heal', 'location': 'Pune', 'skills': ['cybersecurity', 'networking', 'linux'], 'level': 'Fresher / Experienced'},
    {'title': 'PHP Developer', 'company': 'Indus Net Technologies', 'location': 'Kolkata', 'skills': ['php', 'html', 'css', 'mysql'], 'level': 'Fresher / Experienced'},
    {'title': 'iOS Developer', 'company': 'Tata Elxsi', 'location': 'Bengaluru', 'skills': ['swift', 'ios', 'git'], 'level': 'Fresher / Experienced'},
    {'title': 'Product Analyst', 'company': 'Flipkart', 'location': 'Bengaluru', 'skills': ['sql', 'excel', 'data analysis', 'communication'], 'level': 'Fresher / Experienced'},
    {'title': 'Technical Writer', 'company': 'Infosys', 'location': 'Mysuru', 'skills': ['communication', 'documentation', 'technical writing'], 'level': 'Fresher / Experienced'},
    {'title': 'System Administrator', 'company': 'NTT DATA', 'location': 'Chennai', 'skills': ['linux', 'networking', 'windows'], 'level': 'Fresher / Experienced'},
    {'title': 'Salesforce Developer', 'company': 'Accenture', 'location': 'Mumbai', 'skills': ['salesforce', 'java', 'sql'], 'level': 'Fresher / Experienced'},
    {'title': 'Data Engineer', 'company': 'Google', 'location': 'Hyderabad', 'skills': ['python', 'sql', 'data engineering', 'cloud'], 'level': 'Experienced'},
    {'title': 'Game Developer', 'company': 'Ubisoft', 'location': 'Pune', 'skills': ['c++', 'unity', 'c#'], 'level': 'Fresher / Experienced'},
    {'title': 'Digital Marketing Executive', 'company': 'MakeMyTrip', 'location': 'Gurugram', 'skills': ['seo', 'content marketing', 'analytics'], 'level': 'Fresher / Experienced'},
    {'title': 'Content Designer', 'company': 'Swiggy', 'location': 'Bengaluru', 'skills': ['content writing', 'communication', 'figma'], 'level': 'Fresher / Experienced'},
    {'title': 'Electrical Design Engineer', 'company': 'Tata Technologies', 'location': 'Pune', 'skills': ['autocad', 'electrical', 'matlab'], 'level': 'Fresher / Experienced'},
    {'title': 'Mechanical Design Engineer', 'company': 'Mahindra', 'location': 'Mumbai', 'skills': ['solidworks', 'autocad', 'mechanical'], 'level': 'Fresher / Experienced'},
    {'title': 'Embedded Systems Engineer', 'company': 'Bosch', 'location': 'Bengaluru', 'skills': ['embedded c', 'c', 'microcontroller'], 'level': 'Fresher / Experienced'},
    {'title': 'QA Automation Engineer', 'company': 'BrowserStack', 'location': 'Mumbai', 'skills': ['python', 'selenium', 'testing', 'java'], 'level': 'Fresher / Experienced'},
    {'title': 'Research Analyst', 'company': 'KPMG', 'location': 'Gurugram', 'skills': ['excel', 'research', 'data analysis'], 'level': 'Fresher / Experienced'},
    {'title': 'Technical Recruiter', 'company': 'Randstad', 'location': 'Bengaluru', 'skills': ['communication', 'recruitment', 'excel'], 'level': 'Fresher / Experienced'},
    {'title': 'Product Support Associate', 'company': 'Freshworks', 'location': 'Chennai', 'skills': ['communication', 'sql', 'troubleshooting'], 'level': 'Fresher / Experienced'},
    {'title': 'Blockchain Developer', 'company': 'Polygon Labs', 'location': 'Remote', 'skills': ['solidity', 'javascript', 'blockchain'], 'level': 'Experienced'},
    {'title': 'Prompt Engineer', 'company': 'Persistent Systems', 'location': 'Pune', 'skills': ['python', 'generative ai', 'communication'], 'level': 'Fresher / Experienced'},
    {'title': 'Cloud Support Associate', 'company': 'Amazon', 'location': 'Bengaluru', 'skills': ['aws', 'linux', 'networking'], 'level': 'Fresher / Experienced'},
    {'title': 'Technical Support Intern', 'company': 'Dell', 'location': 'Remote', 'skills': ['networking', 'communication', 'linux'], 'level': 'Internship / Fresher'}
]
SKILLS = ["python","java","c++","c programming","sql","html","css","javascript","react","flask","django","git","excel","power bi","machine learning","scikit-learn","pandas","data analysis","communication","problem solving","networking","linux","cybersecurity","figma","ui design","wireframing","prototyping","oops","spring","aws","docker","android","kotlin","testing","data structures","photoshop","php","mysql","swift","ios","deep learning","windows","salesforce","data engineering","cloud","unity","c#","seo","content marketing","analytics","content writing","autocad","electrical","matlab","solidworks","mechanical","embedded c","microcontroller","selenium","research","recruitment","troubleshooting","solidity","blockchain","generative ai","documentation","technical writing","c","unity"]

def connect():
    if "db" not in g:
        g.db = sqlite3.connect(DB)
        g.db.row_factory = sqlite3.Row
    return g.db

@app.teardown_appcontext
def close_db(error=None):
    db = g.pop("db", None)
    if db: db.close()

def init_db():
    con = sqlite3.connect(DB)
    con.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, email TEXT UNIQUE, password TEXT);
    CREATE TABLE IF NOT EXISTS analyses(id INTEGER PRIMARY KEY, user_id INTEGER, filename TEXT, score INTEGER, skills TEXT, suggestions TEXT, created TEXT);
    CREATE TABLE IF NOT EXISTS applications(id INTEGER PRIMARY KEY, user_id INTEGER, title TEXT, company TEXT, status TEXT DEFAULT 'Interested', created TEXT);
    CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER, message TEXT, created TEXT, is_read INTEGER DEFAULT 0);
    """)
    con.commit(); con.close()

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get("uid"):
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapped

def extract_resume(path):
    if path.lower().endswith(".pdf"):
        return "\n".join(p.extract_text() or "" for p in PdfReader(path).pages)
    return "\n".join(p.text for p in Document(path).paragraphs)

def analyze_text(text):
    low = text.lower()
    found = sorted({s for s in SKILLS if s in low})
    words = re.findall(r"\b[\w+#.-]+\b", text)
    sections = ["education", "skills", "experience", "projects"]
    score = min(100, len(found)*7 + sum(s in low for s in sections)*8 +
                bool(re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text))*8 +
                bool(re.search(r"\+?\d[\d\s-]{8,}\d", text))*5 + min(len(words)//35, 15))
    tips = []
    if "education" not in low: tips.append("Add a clearly labelled Education section.")
    if "experience" not in low: tips.append("Add experience, internships or relevant practical work.")
    if "projects" not in low: tips.append("Include projects and explain your contribution.")
    if "skills" not in low: tips.append("Add a dedicated Skills section.")
    if not re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text): tips.append("Add a professional email address.")
    if len(words) < 100: tips.append("Add more detail about projects, achievements and responsibilities.")
    return score, found, tips

def match_jobs(skills, text="", location_mode="anywhere", preferred_city=""):
    candidate = {s.lower() for s in skills}
    output = []
    for job in JOBS:
        required = {s.lower() for s in job["skills"]}
        matched = sorted(candidate & required)
        missing = sorted(required - candidate)
        pct = round(100 * len(matched) / max(1, len(required)))
        item = {**job, "match": pct, "matched": matched, "missing": missing}
        if location_mode == "nearby" and preferred_city:
            city = preferred_city.strip().lower()
            if city not in job["location"].lower() and job["location"].lower() != "remote":
                continue
        output.append(item)
    return sorted(output, key=lambda x: (x["match"], len(x["matched"])), reverse=True)

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name=request.form.get("name","").strip()
        email=request.form.get("email","").strip().lower()
        password=request.form.get("password","")
        if not name or not email or len(password)<8:
            flash("Enter all details. Password must be at least 8 characters.", "danger")
        else:
            try:
                connect().execute("INSERT INTO users(name,email,password) VALUES(?,?,?)",
                    (name,email,generate_password_hash(password)))
                connect().commit()
                flash("Account created. Please log in.", "success")
                return redirect(url_for("login"))
            except sqlite3.IntegrityError: flash("Email is already registered.", "danger")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        user=connect().execute("SELECT * FROM users WHERE email=?",(request.form.get("email","").lower(),)).fetchone()
        if user and check_password_hash(user["password"],request.form.get("password","")):
            session.clear(); session["uid"]=user["id"]; session["name"]=user["name"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("auth.html",mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("home"))

@app.route("/dashboard")
@login_required
def dashboard():
    db=connect(); uid=session["uid"]
    analyses=db.execute("SELECT * FROM analyses WHERE user_id=? ORDER BY id DESC LIMIT 5",(uid,)).fetchall()
    apps=db.execute("SELECT * FROM applications WHERE user_id=? ORDER BY id DESC LIMIT 5",(uid,)).fetchall()
    total=db.execute("SELECT COUNT(*) n FROM analyses WHERE user_id=?",(uid,)).fetchone()["n"]
    return render_template("dashboard.html",analyses=analyses,applications=apps,total=total,jobs_count=len(JOBS))

@app.route("/analyze",methods=["GET","POST"])
@login_required
def analyze():
    result=None
    if request.method=="POST":
        f=request.files.get("resume")
        if not f or not f.filename: flash("Choose a resume file.","danger")
        elif not (f.filename.lower().endswith(".pdf") or f.filename.lower().endswith(".docx")):
            flash("Only PDF and DOCX files are supported.","danger")
        else:
            name=secure_filename(f.filename)
            path=os.path.join(app.config["UPLOAD_FOLDER"],f"{session['uid']}_{datetime.now().strftime('%Y%m%d%H%M%S')}_{name}")
            f.save(path)
            try:
                text=extract_resume(path)
                if not text.strip(): raise ValueError("No readable text found. Scanned PDFs need OCR.")
                score,skills,tips=analyze_text(text)
                jobs=match_jobs(skills,text)
                missing=sorted({s for j in jobs[:3] for s in j["skills"]}-set(skills))
                connect().execute("INSERT INTO analyses(user_id,filename,score,skills,suggestions,created) VALUES(?,?,?,?,?,?)",
                    (session["uid"],name,score,", ".join(skills),"\n".join(tips),datetime.now().isoformat(timespec="minutes")))
                connect().commit()
                result={"filename":name,"score":score,"skills":skills,"tips":tips,"missing":missing,"jobs":jobs[:20],"skill_labels":skills,"skill_values":[1 for _ in skills]}
            except Exception as e:
                flash(f"Could not read resume: {e}","danger")
                if os.path.exists(path): os.remove(path)
    return render_template("analyze.html",result=result)

@app.route("/jobs")
@login_required
def jobs():
    row=connect().execute("SELECT * FROM analyses WHERE user_id=? ORDER BY id DESC LIMIT 1",(session["uid"],)).fetchone()
    skills=row["skills"].split(", ") if row and row["skills"] else []
    mode=request.args.get("location_mode","anywhere")
    city=request.args.get("city","").strip()
    if mode not in ["anywhere","nearby"]: mode="anywhere"
    matches=match_jobs(skills,location_mode=mode,preferred_city=city)
    return render_template("jobs.html",jobs=matches,has_resume=bool(row),location_mode=mode,city=city,total_jobs=len(matches))

@app.route("/history")
@login_required
def history():
    rows=connect().execute("SELECT * FROM analyses WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
    return render_template("history.html",rows=rows)

@app.route("/applications",methods=["GET","POST"])
@login_required
def applications():
    if request.method=="POST":
        connect().execute("INSERT INTO applications(user_id,title,company,created) VALUES(?,?,?,?)",
            (session["uid"],request.form["title"],request.form["company"],datetime.now().isoformat(timespec="minutes")))
        connect().commit(); flash("Job added to your tracker.","success")
        return redirect(url_for("applications"))
    rows=connect().execute("SELECT * FROM applications WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
    return render_template("applications.html",rows=rows)

@app.route("/applications/<int:app_id>",methods=["POST"])
@login_required
def update_application(app_id):
    status=request.form.get("status","Interested")
    if status not in ["Interested","Applied","Interview","Offer","Rejected"]: status="Interested"
    db=connect()
    existing=db.execute("SELECT title,company,status FROM applications WHERE id=? AND user_id=?",(app_id,session["uid"])).fetchone()
    db.execute("UPDATE applications SET status=? WHERE id=? AND user_id=?",(status,app_id,session["uid"]))
    if existing and existing["status"] != status:
        message=f"Your application status for {existing['title']} at {existing['company']} changed to {status}."
        db.execute("INSERT INTO notifications(user_id,message,created) VALUES(?,?,?)",(session["uid"],message,datetime.now().isoformat(timespec="minutes")))
    db.commit()
    return redirect(url_for("applications"))

@app.route("/notifications")
@login_required
def notifications():
    rows=connect().execute("SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC",(session["uid"],)).fetchall()
    connect().execute("UPDATE notifications SET is_read=1 WHERE user_id=?",(session["uid"],))
    connect().commit()
    return render_template("notifications.html",rows=rows)

@app.route("/career")
@login_required
def career():
    row=connect().execute("SELECT * FROM analyses WHERE user_id=? ORDER BY id DESC LIMIT 1",(session["uid"],)).fetchone()
    skills=row["skills"].split(", ") if row and row["skills"] else []
    paths=[("Python Developer",["python","sql","flask","git"]),("Data Analyst",["python","sql","excel","power bi"]),
           ("Frontend Developer",["html","css","javascript","react"]),("ML Engineer",["python","machine learning","pandas","scikit-learn"])]
    return render_template("career.html",skills=skills,paths=paths,has_resume=bool(row))

@app.errorhandler(413)
def too_large(e):
    flash("File too large. Maximum upload size is 5 MB.","danger")
    return redirect(url_for("analyze"))

init_db()

if __name__=="__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
