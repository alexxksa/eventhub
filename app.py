import os
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed, FileRequired
from wtforms import StringField, SelectField, TextAreaField, DateField, TimeField, FloatField, BooleanField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Length
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['SECRET_KEY'] = 'super-secret-key-12345'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///events.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER'] = os.path.join('static', 'uploads')
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

db = SQLAlchemy(app)

# ==========================================
# МОДЕЛЬ БАЗЫ ДАННЫХ
# ==========================================
class Event(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    event_type = db.Column(db.String(20), nullable=False)
    description = db.Column(db.Text, nullable=False)
    event_date = db.Column(db.Date, nullable=False)
    event_time = db.Column(db.Time, nullable=False)
    location = db.Column(db.String(150), nullable=False)
    image = db.Column(db.String(255), nullable=False)
    price = db.Column(db.Float, default=0.0)
    is_free = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

# ==========================================
# ФОРМА С ВАЛИДАЦИЕЙ
# ==========================================
class EventForm(FlaskForm):
    title = StringField('Назва події', validators=[DataRequired(), Length(max=100)])
    event_type = SelectField('Тип події', choices=[
        ('movie', 'Кіно'),
        ('book', 'Книга/Презентація'),
        ('other', 'Інший захід')
    ], validators=[DataRequired()])
    description = TextAreaField('Опис події', validators=[DataRequired()])
    event_date = DateField('Дата проведення', format='%Y-%m-%d', validators=[DataRequired()])
    event_time = TimeField('Час проведення', format='%H:%M', validators=[DataRequired()])
    location = StringField('Місце проведення', validators=[DataRequired(), Length(max=150)])
    image = FileField('Зображення афіші', validators=[
        FileRequired(),
        FileAllowed(['jpg', 'jpeg', 'png', 'webp'], 'Тільки зображення (jpg, png, webp)!')
    ])
    price = FloatField('Ціна квитка (якщо платна)', default=0.0, validators=[NumberRange(min=0)])
    is_free = BooleanField('Це безкоштовна подія')
    submit = SubmitField('Додати подію в афішу')

# ==========================================
# МАРШРУТЫ САЙТА
# ==========================================
@app.route('/')
def index():
    recent_events = Event.query.order_by(Event.created_at.desc()).limit(3).all()
    return render_template('index.html', events=recent_events)

@app.route('/about')
def about():
    return render_template('about.html')

@app.route('/events')
def events():
    selected_type = request.args.get('type')
    if selected_type in ['movie', 'book', 'other']:
        all_events = Event.query.filter_by(event_type=selected_type).order_by(Event.event_date.asc()).all()
    else:
        all_events = Event.query.order_by(Event.event_date.asc()).all()
    return render_template('events.html', events=all_events, selected_type=selected_type)

@app.route('/add-event', methods=['GET', 'POST'])
def add_event():
    form = EventForm()
    if form.validate_on_submit():
        file = form.image.data
        filename = secure_filename(file.filename)
        unique_filename = f"{int(datetime.utcnow().timestamp())}_{filename}"
        
        if not os.path.exists(app.config['UPLOAD_FOLDER']):
            os.makedirs(app.config['UPLOAD_FOLDER'])
            
        file.save(os.path.join(app.config['UPLOAD_FOLDER'], unique_filename))
        event_price = 0.0 if form.is_free.data else (form.price.data or 0.0)

        new_event = Event(
            title=form.title.data,
            event_type=form.event_type.data,
            description=form.description.data,
            event_date=form.event_date.data,
            event_time=form.event_time.data,
            location=form.location.data,
            image=unique_filename,
            price=event_price,
            is_free=form.is_free.data
        )
        db.session.add(new_event)
        db.session.commit()
        
        flash('Подію успішно додано до афіші!', 'success')
        return redirect(url_for('events'))
        
    return render_template('add_event.html', form=form)

with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
