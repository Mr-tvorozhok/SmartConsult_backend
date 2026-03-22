import datetime

from flask import request,Flask,abort,jsonify,json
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

print('connected')
@app.before_request
def check_secret():

    if CHECK_PASSWORD:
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
    print(data)
    try:

        if subject == "faculty":
            found = Faculty.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject':subject,'code':'7','message':'Already exits','id':found.id})
            classroom_id = data.get('classroom')
            new = Faculty(name=data['name'],classroom_id=int(classroom_id) if classroom_id else None)
        elif subject == 'classroom':
            found = Classroom.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id})
            corpus_id = data.get('corpus')
            new = Classroom(name=data['name'], corpus_id=int(corpus_id) if corpus_id else None)
        elif subject == 'corpus':
            found = Corpus.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id})
            new = Corpus(name=data['name'])
        elif subject == 'teacher':
            found = Teacher.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id})
            faculty_id = data.get('faculty')
            new = Teacher(name=data['name'], faculty_id=int(faculty_id) if faculty_id else None)
        elif subject == 'group':
            found = Group.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id})
            new = Group(name=data['name'])
        elif subject == 'student':
            found = Student.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id})
            group_id = data.get('group')
            new = Student(name=data['name'], group_id=int(group_id) if group_id else None)
        elif subject == 'subject':
            found = Subject.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits', 'id': found.id})
            faculty_id = data.get('faculty')
            new = Subject(name=data['name'], faculty_id=int(faculty_id) if faculty_id else None)
        elif subject == 'timetable':
            try:
                data['time'] = int(data['time'])
                data['type'] = int(data['type'])
            except (KeyError, ValueError):
                return abort(400,f"Invalid data")
            if data['time'] > 8:
                return abort(400,jsonify({'subject': subject, 'code': '3','message':'Too long time'}))
            params = {
            'time': data['time'],
            'teacher_id': data.get('teacher'),
            'classroom_id': data.get('classroom'),
            'subject_id': data.get('subject'),
            'type_id': data['type']
            }
            new = Timetable(**normalize_params(params))


        elif subject == 'user':
            new = User(login=data['login'],type_id=int(data['type']))
        elif subject == 'consult':
            params = {
            'name': data['name'],
            'teacher_id': data.get('teacher'),
            'classroom_id': data.get('classroom'),
            'timetable_id': data.get('subject'),
            'count_place': data.get('count_place'),
            'start_time': data.get('start_time'),
            'end_time': data.get('end_time')
            }
            if params['start_time'] is not None:
                if params['start_time']< datetime.now():
                        return abort(400, description="start_time is last")
            if params['end_time']  is not None:
                if params['end_time']  < datetime.now():
                    return abort(400, description="end_time is last")
            new = Consult(**normalize_params(params))
        elif subject == 'consult_registrations':
            found = ConsultRegistration.query.filter_by(consult_id=data['consult'],student_id=data['student']).first()

            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits'})
            new = ConsultRegistration(consult_id=data['consult'],student_id=data['student'])
        elif subject == "timetable_groups":
            found = TimetableGroup.query.filter_by(timetable_id=data['timetable'],
                                                        group_id=data['group']).first()

            if found:
                return jsonify({'subject': subject, 'code': '7', 'message': 'Already exits'})
            new = TimetableGroup(timetable_id=data['timetable'], group_id=data['group'])

        else:
            return abort(400, description="Subject is not found")
        db.session.add(new)
        save_commit_session()
        if subject == 'consult_registrations' or subject == 'timetable_groups':
            return jsonify({'subject': subject, 'code': '0'})
        return jsonify({'subject':subject,'code':'0','id':new.id})
    except KeyError as e:
        print(1212)
        return abort(400,f"Invalid data {e}")
    except BaseException and FloatingPointError as e:
        print(e)
        db.session.rollback()
        return jsonify({'subject':str(subject),'code':'error','text':str(e)})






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


