from flask import Flask, render_template, request, redirect, url_for, flash
from flask_socketio import SocketIO, join_room, leave_room, emit
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from models import db, User, Document 

#for demo purpose only
app = Flask(__name__)
app.config['SECRET_KEY'] = 'group-5'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

#initialization
db.init_app(app)
socketio = SocketIO(app, cors_allowed_origins="*") 
#login Manager
login = LoginManager()
login.login_view = 'login'
login.init_app(app)
@login.user_loader
def load_user(id):
    return User.query.get(int(id))

@app.route('/')
def index():
    if current_user.is_authenticated:
        docs = Document.query.all()
        return render_template('index.html', docs=docs)
    return redirect(url_for('login'))
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            login_user(user)
            return redirect(url_for('index'))
        else:
            flash('Invalid credentials')
            
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        # normal check
        if User.query.filter_by(username=username).first():
            flash('Username already exists')
        else:
            new_user = User(username=username, password=generate_password_hash(password))
            db.session.add(new_user)
            db.session.commit()
            login_user(new_user)
            return redirect(url_for('index'))   
    return render_template('register.html')

@app.route('/create_doc', methods=['POST'])
@login_required
def create_doc():
    title = request.form.get('title')
    new_doc = Document(title=title, content="")
    db.session.add(new_doc)
    db.session.commit()
    return redirect(url_for('editor',doc_id=new_doc.id))

@app.route('/doc/<int:doc_id>')
@login_required
def editor(doc_id):
    doc = Document.query.get_or_404(doc_id)
    return render_template('editor.html',doc=doc)
#realtime manager 
@socketio.on('join')
def on_join(data):
    room = data['room']
    join_room(room)
    print(f"User {current_user.username} joined room: {room}") 
@socketio.on('text_update')
def on_text_update(data):
    room = data['room']
    content = data['content']
    emit('text_update', {'content': content},room=room,include_self=False)
@socketio.on('save_doc')
#autosave
def on_save(data):
    doc_id = data['room']
    content = data['content']
    doc = Document.query.get(doc_id)
    if doc:
        doc.content = content
        db.session.commit()
        print(f"Auto-saved document {doc_id}")

if __name__ == '__main__':
    with app.app_context():
        db.create_all() 
    socketio.run(app, debug=True)