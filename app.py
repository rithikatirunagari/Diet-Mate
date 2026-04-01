from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from functions import calculate_calory_from_profile, recomanded_food
from flask import jsonify
import requests


app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'mysql://root:rithvik1234@localhost:3306/DietMeat_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'your_secret_key' 
db = SQLAlchemy(app)

migrate = Migrate(app, db)

# User model
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)

class UserProfile(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), unique=True, nullable=False)
    gender = db.Column(db.String(10))
    height = db.Column(db.Integer)
    weight = db.Column(db.Integer)
    age = db.Column(db.Integer)
    goal = db.Column(db.String(50))
    bmi = db.Column(db.Float)
    activity_level = db.Column(db.Integer)
    user = db.relationship('User', backref=db.backref('profile', uselist=False))

@app.route('/')
def home():
    return render_template('Start-Page.html')


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password): 
            session['user_id'] = user.id
            return redirect(url_for("dashboard"))
        else: 
            if user: 
                flash("Incorrect password. Please try again.", "danger")
                return render_template('login-page.html')
            else:
                flash("Email not found. Please sign up.", "danger")
                return redirect(url_for("signup"))
    return render_template('login-page.html')    

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match. Please try again.", "danger")
            return render_template('SignUpPage.html')

        existing_user = User.query.filter_by(username=username).first()
        existing_email = User.query.filter_by(email=email).first()
        if existing_email:
            flash("Email already exists. Please choose a different one.", "danger")
            return render_template('SignUpPage.html')
        if existing_user:
            flash("Username already exists. Please choose a different one.", "danger")
            return render_template('SignUpPage.html')

        hashed_password = generate_password_hash(password, method='pbkdf2:sha256')
        new_user = User(username=username, email=email, password=hashed_password)
        db.session.add(new_user)
        db.session.commit()
        
        new_profile = UserProfile(user_id=new_user.id)
        db.session.add(new_profile)
        db.session.commit()
        flash("Account created successfully! please log-in", "success")
        return redirect(url_for("login"))
    return render_template('SignUpPage.html')

@app.route("/logout")
def logout():
    session.pop('user_id', None)
    flash("You have been logged out successfully.", "success")
    return redirect("/")

@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if 'user_id' not in session:
        flash("You need to log in first.", "warning")
        return redirect(url_for("login"))
    
    user = User.query.get(session['user_id'])
    profile = UserProfile.query.filter_by(user_id=user.id).first()
    if not profile:
        profile = UserProfile(user_id=user.id)
        db.session.add(profile)
        db.session.commit()

    # Step-by-step profile completion
    if not profile.gender:
        return redirect(url_for("gender"))
    if not (profile.height and profile.weight and profile.age):
        return redirect(url_for("hwa"))
    if not profile.goal:
        return redirect(url_for("goal"))
    if not profile.activity_level:
        return redirect(url_for("plans"))

    # Now it's safe to calculate
    calories_goal = calculate_calory_from_profile(profile)['cal']
    calories_consumed = 1200  # Replace with actual logic

    if calories_goal:
        calorie_percent = int((calories_consumed / calories_goal) * 100)
    else:
        calorie_percent = 0

    return render_template(
        'DashBoard.html',
        username=user.username,
        calories_consumed=calories_consumed,
        calories_goal=calories_goal,
        calorie_percent=calorie_percent,
        bmi=profile.bmi
    )
    
@app.route('/set_goal', methods=['POST'])
def set_goal():
    if 'user_id' not in session:
        flash("Please log in first.", "warning")
        return redirect(url_for('login'))
    goal = request.form.get('goal')
    user = User.query.get(session['user_id'])
    if goal and user:
        user.goal = goal  # Make sure your User model has a 'goal' column
        db.session.commit()
    else:
        flash("Please select a goal.", "danger")
    return redirect(url_for('dashboard'))

@app.route('/gender', methods=['GET', 'POST'])
def gender():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    profile = UserProfile.query.filter_by(user_id=session['user_id']).first()
    if not profile:
        profile = UserProfile(user_id=session['user_id'])
        db.session.add(profile)
    if request.method == 'POST':
        profile.gender = request.form.get('gender')
        db.session.commit()
        return redirect(url_for('hwa'))
    return render_template('gender.html', gender=profile.gender if profile else None)

@app.route('/hwa', methods=['GET', 'POST'])
def hwa():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    profile = UserProfile.query.filter_by(user_id=session['user_id']).first()
    if not profile:
        profile = UserProfile(user_id=session['user_id'])
        db.session.add(profile)
    if request.method == 'POST':
        profile.height = request.form.get('height')
        profile.weight = request.form.get('weight')
        profile.age = request.form.get('age')
        # Calculate BMI if height and weight are provided
        try:
            height_m = float(profile.height) / 100  # convert cm to meters
            weight_kg = float(profile.weight)
            if height_m > 0:
                profile.bmi = round(weight_kg / (height_m ** 2), 2)
        except (TypeError, ValueError):
            profile.bmi = None
        db.session.commit()
        return redirect(url_for('goal'))
    return render_template('hwa.html', profile=profile)

@app.route('/goal', methods=['GET', 'POST'])
def goal():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    profile = UserProfile.query.filter_by(user_id=session['user_id']).first()
    if not profile:
        profile = UserProfile(user_id=session['user_id'])
        db.session.add(profile)
    if request.method == 'POST':
        profile.goal = request.form.get('goal')
        db.session.commit()
        return redirect(url_for('dashboard'))
    return render_template('Goal.html', goal=profile.goal if profile else None)

@app.route('/myplan', methods=['GET'])
def myplan():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    profile = UserProfile.query.filter_by(user_id=user.id).first()
    if not user or not profile:
        return redirect(url_for('login'))

    calory_data = calculate_calory_from_profile(profile)
    data = recomanded_food(calory_data)
    return render_template(
        'my_plan.html',
        data=data,
        username=user.username
)

@app.route('/plans', methods=['GET', 'POST'])
def plans():
    activity_map = {
    "sedentary": 1,
    "lightly_active": 2,
    "moderately_active": 3,
    "very_active": 4,
    "super_active": 5
}
    if 'user_id' not in session:
        return redirect(url_for('login'))
    user = User.query.get(session['user_id'])
    profile = UserProfile.query.filter_by(user_id=user.id).first()
    if not user or not profile:
        return redirect(url_for('login'))
    if request.method == 'POST':
        activity_level_str = request.form.get('activity_level')
        if activity_level_str:
            profile.activity_level = activity_map.get(activity_level_str)
        db.session.commit()
        return redirect(url_for('dashboard'))
    return render_template('plans.html', username=user.username, activity_level=profile.activity_level)

import requests
from flask import jsonify

@app.route('/api/chat', methods=['POST'])
def chat():
    user_question = request.json.get('question')
    user_id = session.get('user_id')
    # Optionally, use user profile data here for personalization
    # profile = UserProfile.query.filter_by(user_id=user_id).first()

    api_url = 'https://api.perplexity.ai/chat/completions'
    api_key = 'YOUR_API_KEY'

    payload = {
        "model": "sonar",
        "messages": [
            {"role": "user", "content": user_question}
        ],
        "max_tokens": 500
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}"
    }

    response = requests.post(api_url, json=payload, headers=headers)
    data = response.json()
    answer = data.get('choices', [{}])[0].get('message', {}).get('content', 'No answer received.')
    return jsonify({"answer": answer})
    
@app.route('/ai')
def ai_assistance():
    return render_template('AI.html')

if __name__ == '__main__':
    app.run(debug=True)