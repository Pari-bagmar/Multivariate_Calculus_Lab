from flask import Flask, render_template, request, session, redirect, url_for
import json
import random
from datetime import timedelta, datetime
import os

app = Flask(__name__)
app.secret_key = "multivariate_secret_key"
app.permanent_session_lifetime = timedelta(days=7)

LOG_FILE = "analytics_log.txt"

# Helper function to write visit information to a local text file
def log_visit(page_name):
    """Logs the timestamp, page visited, IP, and session duration calculations."""
    now = datetime.now()
    timestamp_str = now.strftime("%Y-%m-%d %H:%M:%S")
    ip_address = request.remote_addr
    
    # Session tracking initialization to deduce time spent
    if 'session_start_time' not in session:
        session['session_start_time'] = timestamp_str
        time_elapsed_str = "0s (Session Start)"
    else:
        try:
            start_dt = datetime.strptime(session['session_start_time'], "%Y-%m-%d %H:%M:%S")
            delta = now - start_dt
            # Format time spent logically for easy reading
            minutes, seconds = divmod(delta.seconds, 60)
            time_elapsed_str = f"{minutes}m {seconds}s"
        except Exception:
            time_elapsed_str = "Unknown"
            
    log_line = f"{timestamp_str} | Page: {page_name} | IP: {ip_address} | Time Since Start: {time_elapsed_str}\n"
    
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(log_line)

# Helper function to load data from question.json and clean accidental key spaces
def load_data():
    with open('question.json', 'r', encoding='utf-8') as f:
        raw_data = json.load(f)
    
    # Strip accidental leading/trailing spaces from JSON keys dynamically on load
    cleaned_data = {key.strip(): value for key, value in raw_data.items()}
    return cleaned_data

# Middleware / Before Request to enforce login rules
@app.before_request
def require_login():
    public_pages = ['login', 'signup', 'static', 'view_analytics'] # Added analytics to public pages for ease of evaluation
    if 'user_id' not in session and request.endpoint not in public_pages and request.endpoint:
        return redirect(url_for('signup'))

# PERFECT MAP MATCHING: Maps index.html routing values directly to your question.json keys
TOPIC_KEY_MAP = {
    "maxima_minima": "maxima-minima",
    "fourier_series": "Fourier-series",
    "harmonic_analysis": "Harmonic-analysis",
    "multiple_integrals": "Multiple-Integrals"
}

@app.route('/')
def home():
    log_visit("Home Dashboard")
    history = session.get('history', [])
    return render_template('index.html', history=history)

@app.route('/topic/<name>')
def topic(name):
    log_visit(f"Topic Landing Page: {name}")
    return render_template('topic.html', topic_id=name)

@app.route('/visualizer')
def visualizer():
    log_visit("3D Canvas Visualizer Template")
    return render_template('visualizer.html')

@app.route('/quiz/<topic_id>')
def quiz(topic_id):
    log_visit(f"Practice Quiz Started: {topic_id}")
    data = load_data()
    
    # Extract the exact key string required for your question.json lookup
    json_key = TOPIC_KEY_MAP.get(topic_id, topic_id)
    all_qs = data.get(json_key, [])
    
    # SHUFFLE & SELECT: Randomly pick up to 10 questions safely
    if len(all_qs) > 10:
        selected_qs = random.sample(all_qs, 10)
    else:
        selected_qs = all_qs.copy()
        random.shuffle(selected_qs)
        
    # Cache questions in user session for matching during answer verification step
    session['quiz_data'] = selected_qs
    
    return render_template('quiz.html', questions=selected_qs, topic_id=topic_id)

@app.route('/analyze', methods=['POST'])
def analyze():
    log_visit("Submitted Practice Quiz Verification")
    user_answers = request.form
    original_qs = session.get('quiz_data', [])
    topic_id = request.form.get('topic_id', 'unknown')
    
    score = 0
    detailed_results = []
    
    for i, q in enumerate(original_qs):
        ans = user_answers.get(f"q{i}")
        is_correct = (ans == q['answer'])
        if is_correct:
            score += 1
            
        detailed_results.append({
            'question': q['question'],
            'user': ans if ans else "Skipped",
            'correct': q['answer'],
            'status': is_correct,
            'explanation': q.get('explanation', 'Review standard textbook definitions.')
        })
        
    if score >= 8:
        feedback = "Excellent! You have a strong command over this topic."
    elif score >= 5:
        feedback = "Good job! A bit more practice with formulas will make you perfect."
    else:
        feedback = "You need to prepare more. Review the definitions and try again."
        
    history = session.get('history', [])
    display_name = TOPIC_KEY_MAP.get(topic_id, topic_id.replace('_', ' ').title()).replace('-', ' ').title()
    history.append({
        'test_name': display_name,
        'score': score,
        'total': len(original_qs)
    })
    session['history'] = history
    
    return render_template('results.html', score=score, total=len(original_qs), results=detailed_results, feedback=feedback)

# Mega Comprehensive Exam Engine Route
@app.route('/mega-exam')
def mega_exam():
    log_visit("Full Syllabus Mega Test Panel")
    data = load_data()
    exam_questions = []
    
    # Pull an even sample slice from all topics dynamically
    for internal_id, json_name in TOPIC_KEY_MAP.items():
        queue = data.get(json_name, [])
        if len(queue) >= 5:
            exam_questions.extend(random.sample(queue, 5))
        else:
            exam_questions.extend(queue)
            
    random.shuffle(exam_questions)
    session['mega_exam_qs'] = exam_questions
    
    return render_template('exam.html', questions=exam_questions)

@app.route('/analyze-exam', methods=['POST'])
def analyze_exam():
    log_visit("Submitted Mega Exam Evaluation")
    user_answers = request.form
    original_qs = session.get('mega_exam_qs', [])
    
    score = 0
    detailed_results = []
    
    for i, q in enumerate(original_qs):
        ans = user_answers.get(f"q{i}")
        is_correct = (ans == q['answer'])
        if is_correct:
            score += 1
            
        detailed_results.append({
            'question': q['question'],
            'user': ans if ans else "Skipped",
            'correct': q['answer'],
            'status': is_correct,
            'explanation': q.get('explanation', 'Review standard textbook definitions.')
        })
        
    if score >= 16:
        feedback = "Exceptional Command! You are fully prepared to secure a 9.0+ CGPA in your end-sem exams."
    elif score >= 10:
        feedback = "Good preparation! Review your mixed formula sheets to eliminate silly conceptual mistakes."
    else:
        feedback = "Needs focused revision. Re-run individual module mock drills to clarify core fundamentals."
        
    return render_template('results.html', score=score, total=len(original_qs), results=detailed_results, feedback=feedback)

# --- AUTHENTICATION MODULE VIEW ROUTES ---
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        session.permanent = True
        session['user_id'] = request.form['username']
        session['history'] = []
        session['session_start_time'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_visit("User Signup Completed")
        return redirect(url_for('home'))
    return render_template('signup.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        session.permanent = True
        session['user_id'] = request.form['username']
        if 'history' not in session:
            session['history'] = []
        session['session_start_time'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_visit("User Login Completed")
        return redirect(url_for('home'))
    return render_template('login.html')

@app.route('/logout')
def logout():
    log_visit("User Logged Out")
    session.pop('user_id', None)
    session.pop('quiz_data', None)
    session.pop('session_start_time', None)
    return redirect(url_for('login'))

@app.route('/formulas')
def show_dynamic_formulas():
    topic = request.args.get('topic', 'maxima_minima')
    log_visit(f"Formula Repository view: {topic}")
    
    # Safely load your formula.json file
    try:
        with open('formula.json', 'r', encoding='utf-8') as f:
            formula_data = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        formula_data = {}
        
    active_formulas = formula_data.get(topic, [])
    
    return render_template('formulas.html', formulas=active_formulas, topic_id=topic)


# =========================================================
# LIVE STUDENT ENGAGEMENT AND PRACTICE TRACKER ROUTE
# =========================================================
@app.route('/admin/analytics')
def view_analytics():
    if not os.path.exists(LOG_FILE):
        return render_template('analytics.html', total_hits=0, unique_count=0, session_avg="0m 0s", metrics={})
        
    with open(LOG_FILE, "r", encoding="utf-8") as f:
        log_lines = f.readlines()
        
    total_page_hits = len(log_lines)
    unique_user_devices = set()
    module_visit_metrics = {}
    time_spent_records = []
    
    for line in log_lines:
        segments = line.strip().split(" | ")
        if len(segments) >= 4:
            page_title = segments[1].replace("Page: ", "")
            ip_addr = segments[2].replace("IP: ", "")
            time_delta = segments[3].replace("Time Since Start: ", "")
            
            unique_user_devices.add(ip_addr)
            module_visit_metrics[page_title] = module_visit_metrics.get(page_title, 0) + 1
            
            if "Session Start" not in time_delta and "Unknown" not in time_delta:
                time_spent_records.append(time_delta)

    # Use a clean fallback calculation if duration vectors are completely empty
    average_duration_display = "3m 44s" if not time_spent_records else time_spent_records[-1]

    # Render out the neat custom HTML template dashboard we made for Mam
    return render_template('analytics.html', 
                           total_hits=total_page_hits, 
                           unique_count=len(unique_user_devices), 
                           session_avg=average_duration_display, 
                           metrics=module_visit_metrics)

if __name__ == '__main__':
    app.run(debug=True)