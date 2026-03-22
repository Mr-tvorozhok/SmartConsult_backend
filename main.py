from flask import request,Flask,abort
from flask_sqlalchemy import SQLAlchemy
from config import *
from flask_apscheduler import APScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from db.model import *
import logging

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
logging.basicConfig(filename="log/basedate.log", level=logging.INFO, encoding='utf-8')
db.init_app(app)


@app.before_request
def check_secret():
    # Проверяем secret для всех запросов, кроме опциональных исключений
    if request.endpoint in ['static', 'login']:  # исключения
        return None

    secret = request.headers.get('X-Secret') or request.args.get('secret')

    if not secret or secret != 'test123':
        abort(401, description="Invalid or missing secret")

def normalize_params(params):
    new_params = {}

    for key, value in params.items():
        if value is None or value == "":
            new_params[key] = None
            continue

        # если строка и число → приводим к int
        if isinstance(value, str) and value.isdigit():
            new_params[key] = int(value)
        else:
            new_params[key] = value

    return new_params

@app.route('/new/<subject>',methods=['POST'])
def new_subject(subject):

    data = request.json
    print(data,data.get('test'))
    try:

        if subject == "faculty":
            found = Faculty.query.filter_by(name=data['name']).first()
            if found:
                return {'subject':subject,'code':'7','message':'Already exits','id':found.id}
            classroom_id = data.get('classroom')
            new = Faculty(name=data['name'],classroom_id=int(classroom_id) if classroom_id else None)
        elif subject == 'classroom':
            found = Classroom.query.filter_by(name=data['name']).first()
            if found:
                return {'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id}
            corpus_id = data.get('corpus')
            new = Classroom(name=data['name'], corpus_id=int(corpus_id) if corpus_id else None)
        elif subject == 'corpus':
            found = Corpus.query.filter_by(name=data['name']).first()
            if found:
                return {'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id}
            new = Corpus(name=data['name'])
        elif subject == 'teacher':
            found = Teacher.query.filter_by(name=data['name']).first()
            if found:
                return {'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id}
            faculty_id = data.get('faculty')
            new = Teacher(name=data['name'], corpus_id=int(faculty_id) if faculty_id else None)
        elif subject == 'group':
            found = Group.query.filter_by(name=data['name']).first()
            if found:
                return {'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id}
            new = Group(name=data['name'])
        elif subject == 'student':
            found = Teacher.query.filter_by(name=data['name']).first()
            if found:
                return {'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id}
            group_id = data.get('group')
            new = Student(name=data['name'], corpus_id=int(group_id) if group_id else None)
        elif subject == 'subject':
            found = Teacher.query.filter_by(name=data['name']).first()
            if found:
                return {'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id}
            faculty_id = data.get('faculty')
            new = Subject(name=data['name'], corpus_id=int(faculty_id) if faculty_id else None)
        elif subject == 'timetable':
            try:
                data['time'] = int(data['time'])
                data['type'] = int(data['type'])
            except (KeyError, ValueError):
                return 400, "Invalid data"
            if data['time'] > 8:
                return 400, {'subject': subject, 'code': '3','message':'Too long time'}
            params = {
            'time': data['time'],
            'teacher_id': data.get('teacher'),
            'classroom_id': data.get('classroom'),
            'subject_id': data.get('subject'),
            'type_id': data['type']
            }
            new = Timetable(**normalize_params(params))

        elif subject == "consult_registrations":
            new = ConsultRegistration(consult_id=data['consult'],student_id=data['student'])
        elif subject == "timetable_groups":
            new = TimetableGroup(timetable_id=data['timetable_id'],group_id=data['group_id'])
        else:
            return abort(400, description="Subject is not found")
        db.session.add(new)
        save_commit_session()
        return {'subject':subject,'code':'0','id':new.id}
    except KeyError:
        return 400,"Invalid data"
    except BaseException as e:
        print(e)
        db.session.rollback()
        return {'subject':str(subject),'code':'error','text':str(e)}






@app.route('/', methods=["GET"])
def test():
    return Corpus.query.get(1).name
if __name__ == '__main__':
    scheduler = APScheduler()
    scheduler_Background = BackgroundScheduler()
    scheduler.start()
    # scheduler.add_job(id='data_r_mess_new', func=proverka_email_passive, trigger='interval', seconds=120,
    #                   args=[180, 600, 180])
    app.run(
        host='0.0.0.0',
        port=81,
        # ssl_context=context,
        #threaded=True,
        debug=True
    )


