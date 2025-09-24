from flask import render_template, redirect, url_for, flash, request
from app import app, db
from app.forms import RegistrationForm, LoginForm, TaskForm
from app.models import User, Task, Timer
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import csv
import os
from collections import defaultdict

@app.route('/')
@login_required
def home():
    tasks = Task.query.filter_by(user_id=current_user.id).all()

    task_data = []
    all_durations = []
    period_count = {'Morning': 0, 'Afternoon': 0, 'Evening': 0}
    long_sessions = 0
    total_weekly_minutes = 0

    for task in tasks:
        total_seconds = 0
        timers = Timer.query.filter_by(task_id=task.id).all()
        for timer in timers:
            if timer.end_time:
                duration = (timer.end_time - timer.start_time).total_seconds()
                total_seconds += duration
                all_durations.append(duration / 60)

                hour = timer.start_time.hour
                if 6 <= hour < 12:
                    period_count['Morning'] += 1
                elif 12 <= hour < 18:
                    period_count['Afternoon'] += 1
                else:
                    period_count['Evening'] += 1

                if duration / 60 > 90:
                    long_sessions += 1

                total_weekly_minutes += duration / 60

        total_minutes = round(total_seconds / 60, 2)
        task_data.append({'task': task, 'total_minutes': total_minutes})

    ai_messages = []

    if all_durations:
        avg_duration = sum(all_durations) / len(all_durations)
        if avg_duration > 60:
            ai_messages.append("You're spending on average more than 1 hour per task. Try splitting tasks into smaller parts.")
        else:
            ai_messages.append("Your average task durations look healthy.")

    most_active = max(period_count, key=period_count.get)
    ai_messages.append(f"Your most active work period is: {most_active}.")

    if total_weekly_minutes > 50 * 60:
        ai_messages.append("⚠️ You're working very long hours this week. Watch out for burnout!")

    if total_weekly_minutes < 5 * 60:
        ai_messages.append("You have very little work logged this week. Try staying more consistent.")

    if long_sessions > 0:
        ai_messages.append(f"You had {long_sessions} very long work sessions (>90 minutes). Try taking short breaks!")

    return render_template('home.html', task_data=task_data, ai_messages=ai_messages)

@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegistrationForm()
    if form.validate_on_submit():
        hashed_pw = generate_password_hash(form.password.data)
        user = User(username=form.username.data, password=hashed_pw)
        db.session.add(user)
        db.session.commit()
        flash('Registration successful! Please log in.', 'success')
        return redirect(url_for('login'))
    return render_template('register.html', form=form)

@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password, form.password.data):
            login_user(user)
            return redirect(url_for('home'))
        else:
            flash('Invalid credentials. Please try again.', 'danger')
    return render_template('login.html', form=form)

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/add_task', methods=['GET', 'POST'])
@login_required
def add_task():
    form = TaskForm()
    if form.validate_on_submit():
        task = Task(title=form.title.data, description=form.description.data, user_id=current_user.id)
        db.session.add(task)
        db.session.commit()
        flash('Task added successfully!', 'success')
        return redirect(url_for('home'))
    return render_template('add_task.html', form=form)

@app.route('/edit_task/<int:task_id>', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    task = Task.query.get_or_404(task_id)
    form = TaskForm(obj=task)
    if form.validate_on_submit():
        task.title = form.title.data
        task.description = form.description.data
        db.session.commit()
        flash('Task updated successfully!', 'success')
        return redirect(url_for('home'))
    return render_template('edit_task.html', form=form, task=task)

@app.route('/delete_task/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    task = Task.query.get_or_404(task_id)
    db.session.delete(task)
    db.session.commit()
    flash('Task deleted successfully!', 'success')
    return redirect(url_for('home'))

@app.route('/start_timer/<int:task_id>', methods=['POST'])
@login_required
def start_timer(task_id):
    new_timer = Timer(task_id=task_id, start_time=datetime.now())
    db.session.add(new_timer)
    db.session.commit()
    flash('Timer started!', 'success')
    return redirect(url_for('home'))

@app.route('/stop_timer/<int:task_id>', methods=['POST'])
@login_required
def stop_timer(task_id):
    timer = Timer.query.filter_by(task_id=task_id, end_time=None).first()
    if timer:
        timer.end_time = datetime.now()
        db.session.commit()
        flash('Timer stopped!', 'success')
    return redirect(url_for('home'))

@app.route('/export_data')
@login_required
def export_data():
    export_file = os.path.join(app.instance_path, 'productivity_data.csv')
    with open(export_file, 'w', newline='') as csvfile:
        fieldnames = ['task_title', 'start_time', 'end_time', 'duration_minutes']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        tasks = Task.query.filter_by(user_id=current_user.id).all()
        for task in tasks:
            timers = Timer.query.filter_by(task_id=task.id).all()
            for timer in timers:
                duration = 0
                if timer.end_time:
                    duration = (timer.end_time - timer.start_time).total_seconds() / 60
                writer.writerow({
                    'task_title': task.title,
                    'start_time': timer.start_time,
                    'end_time': timer.end_time,
                    'duration_minutes': round(duration, 2)
                })
    flash('Data exported successfully!', 'success')
    return redirect(url_for('home'))

@app.route('/weekly_report')
@login_required
def weekly_report():
    weekly_data = defaultdict(float)
    tasks = Task.query.filter_by(user_id=current_user.id).all()
    for task in tasks:
        timers = Timer.query.filter_by(task_id=task.id).all()
        for timer in timers:
            if timer.end_time:
                week_number = timer.start_time.isocalendar()[1]
                weekly_data[week_number] += (timer.end_time - timer.start_time).total_seconds() / 60

    report_file = os.path.join(app.instance_path, 'weekly_report.csv')
    with open(report_file, 'w', newline='') as csvfile:
        fieldnames = ['Week Number', 'Total Minutes']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()

        for week, minutes in weekly_data.items():
            writer.writerow({'Week Number': week, 'Total Minutes': round(minutes, 2)})

    flash('Weekly Report generated successfully!', 'success')
    return redirect(url_for('home'))
