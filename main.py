import datetime
from datetime import date
import os

from flask import request, Flask, abort, jsonify, json
from flask_sqlalchemy import SQLAlchemy
from config import *
from flask_apscheduler import APScheduler
from apscheduler.schedulers.background import BackgroundScheduler
from db.model import *
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from func.search import universal_search
from  func.Parse_week import parse_week_param
import logging

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
app = Flask(__name__)
if DB_LOCAL:
    app.config['SQLALCHEMY_DATABASE_URI'] = f"sqlite:///{os.path.join(BASE_DIR, 'db', 'server_bd.db')}"
else:
    app.config["SQLALCHEMY_DATABASE_URI"] = f'postgresql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
logging.basicConfig(filename="log/basedate.log", level=logging.INFO, encoding='utf-8')
db.init_app(app)

print('connected')

# для доках апи
from flasgger import Swagger
swagger = Swagger(app)


@app.before_request
def check_secret():
    if PRINT_REQUESTS:
        print("headers:", dict(request.headers))
        print("content_type:", request.content_type)
        print("raw:", request.data)
        print("json:", request.get_json(silent=True))
        print()
    if CHECK_PASSWORD:

        # Проверяем secret для всех запросов, кроме опциональных исключений
        if request.endpoint in ['static', 'login']:  # исключения
            return None

        secret = request.headers.get('X-Secret') or request.args.get('secret')

        if not secret or secret != 'test123':
            abort(401, description="Invalid or missing secret")


def normalize_params(params, del_none=False):
    new_params = {}

    for key, value in params.items():
        if value is None or value == "":
            if not del_none:
                new_params[key] = None
            continue

        # если строка и число → приводим к int
        if isinstance(value, str) and value.isdigit():
            new_params[key] = int(value)
        else:
            new_params[key] = value

    return new_params
@app.route("/check_password_user",methods=['GET'])
def check_password_user():
    """
    Проверка пароля пользователя
    ---
    tags:
      - Авторизация
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          required: [login, passwd]
          properties:
            login:
              type: string
              example: ivan123
            passwd:
              type: string
              example: qwerty
    responses:
      200:
        description: Результат проверки
        schema:
          type: object
          properties:
            code:
              type: integer
              description: "0 — успех, 1 — неверный пароль, 2 — пользователь не найден"
            message:
              type: string
    """
    data = request.json
    found = User.query.filter_by(login=data['login']).first()
    if found:
        if check_password_hash(found.password, data["passwd"]):
            return jsonify({'code':0})
        else:
            return jsonify({'code': 1,"message":"not true passwd"})
    else:
        return jsonify({'code': 2, "message": "not found"})

@app.route("/get/count/<subject>", methods=['GET'])
def get_count_subject(subject):
    """
        Подсчёт количества сущностей по критериям
        ---
        tags:
          - Поиск
        parameters:
          - in: path
            name: subject
            type: string
            required: true
            enum: [consult_registrations]
            description: Тип сущности для подсчёта
          - in: body
            name: body
            schema:
              type: object
              properties:
                params:
                  type: object
                  description: Параметры поиска
        responses:
          200:
            description: Количество найденных записей
            schema:
              type: object
              properties:
                subject:
                  type: string
                code:
                  type: integer
                count:
                  type: integer
          400:
            description: Неизвестный subject
        """
    data = request.json
    if subject == 'consult_registrations':
        found = universal_search(
            ConsultRegistration,
            data["params"],
        )
        if found['total']!=0:
            return {'subject': subject, 'code': 0, 'count': found['total']}

        return {'subject': subject, 'code': 2, 'count': 0}
    else:
        return abort(400, description="Subject is not found")

@app.route("/get/<subject>", methods=['GET'])
def get_subject(subject):
    """
        Получение сущностей с фильтрацией по критериям
        ---
        tags:
          - CRUD
        parameters:
          - in: path
            name: subject
            type: string
            required: true
            enum: [faculty, classroom, corpus, teacher, group, student, subject, timetable, user, consult, consult_registrations, timetable_groups]
            description: Тип запрашиваемой сущности
          - in: body
            name: body
            required: true
            schema:
              type: object
              required: [params]
              properties:
                params:
                  type: object
                  description: |
                    Параметры поиска. Поддерживается поиск по id и по текстовым полям (например, name)
                    с частичным совпадением. Пустой объект вернёт все записи.
                  example:
                    name: "Иванов"
                code:
                  type: string
                  description: Код доступа (требуется для некоторых сущностей)
                  example: "test123"
        responses:
          200:
            description: Результат поиска
            schema:
              type: object
              properties:
                subject:
                  type: string
                code:
                  type: integer
                  description: "0 — найдено, 2 — ничего не найдено"
                items:
                  type: object
                  description: Словарь найденных сущностей по id
          400:
            description: Отсутствуют params или неизвестный subject
        """
    # User.query.filter(User.login.ilike("%alex%")).all()
    data = request.json
    if not data or "params" not in data:
        return abort(400, description='need "params" in request body')
    admin_code = "test123"

    def check_code(code):
        if code is None:
            return (False, 'for this subject need "code"')
        if code != admin_code:
            return (False, 'code is инвалид')
        return (True, '')

    primer = {'id': 1,
              'code': '123',  # для ограничения прав
              'params': {'id': 1, 'param2': 2},  # поиск параметров
              'func': test
              }
    del primer
    print(data)
    if subject == "faculty":
        found = universal_search(
            Faculty,
            data["params"],
            like_fields=["name"]
        )
        # p = data["params"]
        #
        # if p.get("id"):
        #     params.append(Faculty.id == p.get("id"))
        # if p.get("name"):
        #     params.append(Faculty.name.ilike(f"%{p.get('name')}%"))
        # if p.get("classroom_id"):
        #     params.append(Faculty.classroom_id == p.get("classroom_id"))
        #
        # found = Faculty.query.filter(*params).all()

        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            print(found)
            for i in found['items']:
                it = {
                    i.id: {
                        'name': i.name,
                        'classroom_id': i.classroom_id}
                }
                print(it)
                ret['items'].update(it.copy())
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'classroom':
        found = universal_search(
            Classroom,
            data["params"],
            like_fields=["name"]
        )

        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {i.id: {
                    'name': i.name,
                    'corpus_id': i.corpus_id,
                    'count': i.count,
                    'type': i.type,
                    'type_doska': i.type_doska,
                    'screen': i.screen,
                    'info': i.info,
                }
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'corpus':
        found = universal_search(
            Corpus,
            data["params"],
            like_fields=["name"]
        )
        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {
                    i.id: {
                    'name': i.name}
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'teacher':
        found = universal_search(
            Teacher,
            data["params"],
            like_fields=["name"]
        )

        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {
                    i.id: {

                        'name': i.name,
                        'faculty_id': i.faculty_id}
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'group':
        found = universal_search(
            Group,
            data["params"],
            like_fields=["name"]
        )

        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {
                    i.id: {

                        'name': i.name}
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'student':
        found = universal_search(
            Student,
            data["params"],
            like_fields=["name"]
        )

        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {
                    i.id: {

                        'name': i.name,
                        'group_id': i.group_id}
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'subject':
        found = universal_search(
            Subject,
            data["params"],
            like_fields=["name"]
        )
        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {
                    i.id: {

                        'name': i.name,
                        'faculty_id': i.faculty_id}
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'timetable':
        tt_params = dict(data["params"])

        week_filter = tt_params.pop('week', None)
        if week_filter:
            bounds = parse_week_param(week_filter)
            if bounds is None:
                return abort(400, description="invalid 'week' (use 'today' or 'YYYY-MM-DD')")
            monday, sunday = bounds
            tt_params['date__gte'] = monday.isoformat()
            tt_params['date__lte'] = sunday.isoformat()
        print(12121,tt_params)
        found = universal_search(
            Timetable,
            tt_params,
        )

        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                it = {
                    i.id: {
                    'time': i.time,
                    'teacher_id': i.teacher_id,
                    'day_of_week': i.day_of_week,
                    'classroom_id': i.classroom_id,
                    'subject_id': i.subject_id,
                    'date': date.strftime(i.date,'%Y-%m-%d'),
                    'type_id': i.type_id}
                }
                ret['items'].update(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'user':

        requested_type = data["params"].get('type_id')
        # запрещаем листинг админов (type_id=3), но не падаем если фильтр не задан
        if requested_type is not None and requested_type >= 3:
            return abort(403, description="cannot list users with type_id >= 3")

        found = universal_search(User, data["params"])

        if found['total'] != 0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                ret['items'][i.id] = {
                    'login': i.login,
                    'email': i.email,
                    'type_id': i.type_id,
                    'link': i.link,
                }
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'consult':
        found = universal_search(Consult, data["params"], like_fields=["name"])

        if found['total'] != 0:
            ret = {'subject': subject, 'code': 0, 'items': {}}
            for i in found['items']:
                ret['items'][i.id] = {
                    'name': i.name,
                    'timetable_id': i.timetable_id,
                    'teacher_id': i.teacher_id,
                    'classroom_id': i.classroom_id,
                    'count_place': i.count_place,
                    'start_time': i.start_time.isoformat() if i.start_time else None,
                    'end_time': i.end_time.isoformat() if i.end_time else None,
                }
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == 'consult_registrations':

        found = universal_search(
            ConsultRegistration,
            data["params"],
        )
        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': []}
            for i in found['items']:
                it = {
                    'consult_id': i.consult_id,
                    'student_id': i.student_id
                }
                ret['items'].append(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    elif subject == "timetable_groups":
        tt_params = dict(data["params"])

        week_filter = tt_params.pop('week', None)
        if week_filter:
            bounds = parse_week_param(week_filter)
            if bounds is None:
                return abort(400, description="invalid 'week' (use 'today' or 'YYYY-MM-DD')")
            monday, sunday = bounds
            tt_params['date__gte'] = monday.isoformat()
            tt_params['date__lte'] = sunday.isoformat()
        found = universal_search(
            TimetableGroup,
            tt_params,
        )
        if found['total']!=0:
            ret = {'subject': subject, 'code': 0, 'items': []}
            for i in found['items']:
                it = {
                    'timetable_id': i.timetable_id,
                    'group_id': i.group_id
                }
                ret['items'].append(it)
            return ret
        return {'subject': subject, 'code': 2, 'items': {}}
    else:
        return abort(400, description="Subject is not found")


@app.route("/edit/<subject>", methods=['POST'])
def edit_subject(subject):
    """
        Редактирование существующей сущности
        ---
        tags:
          - CRUD
        parameters:
          - in: path
            name: subject
            type: string
            required: true
            enum: [faculty, classroom, corpus, teacher, group, student, subject, timetable, user, consult]
            description: Тип редактируемой сущности (consult_registrations и timetable_groups редактировать нельзя)
          - in: body
            name: body
            required: true
            schema:
              type: object
              required: [id, code, params]
              properties:
                id:
                  type: integer
                  description: ID редактируемой сущности
                  example: 1
                code:
                  type: string
                  description: Код доступа (требуется для редактирования)
                  example: "test123"
                params:
                  type: object
                  description: Поля для обновления. Передавать только изменяемые поля.
                  example:
                    name: "Новое название"
        responses:
          200:
            description: Успешно обновлено
            schema:
              type: object
              properties:
                subject:
                  type: string
                code:
                  type: integer
          400:
            description: Неверные данные
          403:
            description: Нет прав или редактирование запрещено для этого subject
          404:
            description: Сущность с указанным id не найдена
        """
    admin_code = "test123"

    def check_code(code):
        if code is None:
            return (False, 'for this subject need "code"')
        if code != admin_code:
            return (False, 'code is инвалид')
        return (True, '')

    try:
        primer = {'id': 1,
                  'code': '123',  # для ограничения прав
                  'params': {'param1': 1, 'param2': 2},
                  'func': test
                  }
        del primer
        data = request.json
        if subject in ("consult_registrations", "timetable_groups"):
            return abort(403, description=f"edit is not allowed for {subject}")
        elif subject == "faculty":
            found = Faculty.query.get_or_404(data['id'])
            check = check_code(data.get('code'))

            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name'),
                'classroom_id': data["params"].get('classroom_id')
            }
            if params['classroom_id']:
                if not Classroom.query.get(params["classroom_id"]):
                    return abort(404, description=f"classroom {params['classroom_id']} is not found")
            found.update(**normalize_params(params, True))
        elif subject == 'classroom':

            found = Classroom.query.get_or_404(data['id'])
            check = check_code(data.get('code'))

            if not check[0]:
                return abort(403, description=check[1])

            params = {
                'name': data["params"].get('name'),
                'count': data["params"].get('count'),
                'type': data["params"].get('type'),
                'type_doska': data["params"].get('type_doska'),
                'screen': data["params"].get('screen'),
                'info': data["params"].get('info'),
                'corpus_id' : data["params"].get('corpus_id')
            }
            if params['corpus_id']:
                if not Corpus.query.get(params["corpus_id"]):
                    return abort(404, description=f"corpus {params['corpus_id']} is not found")
            print(normalize_params(params, True))
            found.update(**normalize_params(params, True))
        elif subject == 'corpus':

            found = Corpus.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name')
            }
            found.update(**normalize_params(params, True))
        elif subject == 'teacher':

            found = Teacher.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name'),
                'faculty_id': data["params"].get('faculty_id')
            }
            if params['faculty_id']:
                if not Faculty.query.get(params["faculty_id"]):
                    return abort(404, description=f"faculty {params['faculty_id']} is not found")
            found.update(**normalize_params(params, True))
        elif subject == 'group':
            found = Group.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name')
            }
            found.update(**normalize_params(params, True))
        elif subject == 'student':

            found = Student.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name'),
                'group_id': data["params"].get('group_id')
            }
            print(params)
            if params['group_id']:
                if not Group.query.get(params["group_id"]):
                    return abort(404, description=f"group {params['group_id']} is not found")
            found.update(**normalize_params(params, True))
        elif subject == 'subject':

            found = Subject.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name'),
                'faculty_id': data["params"].get('faculty_id')
            }
            if params['faculty_id']:
                if not Faculty.query.get(params["faculty_id"]):
                    return abort(404, description=f"faculty {params['faculty_id']} is not found")
            found.update(**normalize_params(params, True))
        elif subject == 'timetable':
            found = Timetable.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'time': data["params"].get('time'),
                'teacher_id': data["params"].get('teacher_id'),
                'classroom_id': data["params"].get('classroom_id'),
                'subject_id': data["params"].get('subject_id'),
                'type_id': data["params"].get('type')
            }
            if params['time'] > 8:
                return abort(400, jsonify({'subject': subject, 'code': '3', 'message': 'Too long time'}))
            if params['teacher_id']:
                if not Teacher.query.get(params["teacher_id"]):
                    return abort(404, description=f"faculty {params['teacher_id']} is not found")
            if params['classroom_id']:
                if not Classroom.query.get(params["classroom_id"]):
                    return abort(404, description=f"classroom {params['classroom_id']} is not found")
            if params['subject_id']:
                if not Subject.query.get(params["subject_id"]):
                    return abort(404, description=f"subject_id {params['subject_id']} is not found")
            found.update(**normalize_params(params, True))
        elif subject == 'user':
            found = User.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'type_id': data["params"].get('type_id'),
                'link': data["params"].get('link'),
                'password':data["params"].get('password'),
                'email':data["params"].get('email')
            }
            if params['type_id'] is None:
                params['type_id'] = User.type_id
            # 0 - нет 1 студент 2 учитель 3 админ
            if params['type_id'] > 3:
                return abort(400, description="type_id must be low 3")
            if params['type_id'] == 1:
                print(1)
                if not Student.query.get(params["link"]):
                    print(2)
                    return abort(404, description=f"student {params['link']} is not found")

            elif params['type_id'] == 2:
                if not Teacher.query.get(params["link"]):
                    return abort(404, description=f"teacher {params['link']} is not found")
            found.update(**normalize_params(params, True))
        elif subject == 'consult':

            found = Consult.query.get_or_404(data['id'])
            check = check_code(data.get('code'))
            if not check[0]:
                return abort(403, description=check[1])
            params = {
                'name': data["params"].get('name'),
                'teacher_id': data["params"].get('teacher'),
                'classroom_id': data["params"].get('classroom'),
                'timetable_id': data["params"].get('subject'),
                'count_place': data["params"].get('count_place'),
                'start_time': data["params"].get('start_time'),
                'end_time': data["params"].get('end_time')
            }
            if params['start_time'] is not None:
                if params['start_time'] < datetime.now():
                    return abort(400, description="start_time is last")
            if params['end_time'] is not None:
                if params['end_time'] < datetime.now():
                    return abort(400, description="end_time is last")
            if params['teacher_id']:
                if not Teacher.query.get(params["teacher_id"]):
                    return abort(404, description=f"faculty {params['teacher_id']} is not found")
            if params['classroom_id']:
                if not Classroom.query.get(params["classroom_id"]):
                    return abort(404, description=f"classroom {params['classroom_id']} is not found")
            if params['timetable_id']:
                if not Subject.query.get(params["subject_id"]):
                    return abort(404, description=f"subject_id {params['subject_id']} is not found")
            found.update(**normalize_params(params))
        save_commit_session()
        return jsonify({'subject': subject, 'code': 0})
    except KeyError as e:
        print(1212)
        return abort(400, f"Invalid data {e}")
    except BaseException and FloatingPointError as e:
        print(e)
        db.session.rollback()
        return jsonify({'subject': str(subject), 'code': 'error', 'text': str(e)})

@app.route("/del/<subject>", methods=['DELETE'])
def del_subject(subject):
    """
        Удаление сущности
        ---
        tags:
          - CRUD
        parameters:
          - in: path
            name: subject
            type: string
            required: true
            enum: [faculty, classroom, corpus, teacher, group, student, subject, timetable, user, consult, consult_registrations, timetable_groups]
            description: Тип удаляемой сущности
          - in: body
            name: body
            required: true
            schema:
              type: object
              required: [params]
              properties:
                id:
                  type: integer
                  description: ID сущности (для большинства subject)
                  example: 1
                params:
                  type: object
                  description: |
                    Для связующих сущностей вместо id используются составные ключи:
                    для consult_registrations — {student, consult},
                    для timetable_groups — {group, timetable}.
                  example:
                    student: 1
                    consult: 2
        responses:
          200:
            description: Успешно удалено
            schema:
              type: object
              properties:
                subject:
                  type: string
                code:
                  type: integer
          400:
            description: Неизвестный subject или отсутствуют params
          404:
            description: Сущность не найдена
        """
    # User.query.filter(User.login.ilike("%alex%")).all()
    data = request.json
    if not data or "params" not in data:
        return abort(400, description='need "params" in request body')
    admin_code = "test123"

    def check_code(code):
        if code is None:
            return (False, 'for this subject need "code"')
        if code != admin_code:
            return (False, 'code is инвалид')
        return (True, '')

    primer = {'id': 1, # 0 если совместный id
              'code': '123',
              "params": {"consult_id":1,"student_id":1}
              }
    del primer
    print(data)
    if subject == "faculty":
        f = Faculty.query.get_or_404(data["id"])
    elif subject == 'classroom':
        f = Classroom.query.get_or_404(data["id"])

    elif subject == 'corpus':
        f = Corpus.query.get_or_404(data["id"])
    elif subject == 'teacher':
        f = Teacher.query.get_or_404(data["id"])
    elif subject == 'group':
        f=Group.query.get_or_404(data["id"])
    elif subject == 'student':
        f = Student.query.get_or_404(data["id"])
    elif subject == 'subject':
        f = Subject.query.get_or_404(data["id"])
    elif subject == 'timetable':
        f = Timetable.query.get_or_404(data["id"])
    elif subject == 'user':
        f = User.query.get_or_404(data["id"])
    elif subject == 'consult':
        f = Corpus.query.get_or_404(data["id"])
    elif subject == "timetable_groups":
        tt_params = dict(data["params"])
        params = {
            "group_id":tt_params["group"],
            "timetable_id": tt_params["timetable"]
        }
        f = TimetableGroup.query.filter_by(**params).first()
    elif subject == "consult_registrations":
        tt_params = dict(data["params"])
        params = {
            "student_id":tt_params["student"],
            "consult_id": tt_params["consult"]
        }
        f = ConsultRegistration.query.filter_by(**params).first()
    else:
        return abort(400, description="Subject is not found")
    if f:
        db.session.delete(f)
        db.session.commit()
        return {'subject': subject, 'code': 0}
    else:
        return abort(404)


@app.route('/new/<subject>', methods=['POST'])
def new_subject(subject):
    """
    Создание новой сущности
    ---
    tags:
      - CRUD
    parameters:
      - in: path
        name: subject
        type: string
        required: true
        enum: [faculty, classroom, corpus, teacher, group, student, subject, timetable, user, consult, consult_registrations, timetable_groups]
        description: Тип создаваемой сущности
      - in: body
        name: body
        required: true
        schema:
          type: object
          description: Поля зависят от subject. Минимум - name.
          example:
            name: "Иванов И.И."
            faculty: 1
    responses:
      200:
        description: Успешно создано
      400:
        description: Неверные данные
    """
    data = request.get_json()
    try:

        if subject == "faculty":
            found = Faculty.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            classroom_id = data.get('classroom')
            new = Faculty(name=data['name'], classroom_id=int(classroom_id) if classroom_id else None)
        elif subject == 'classroom':
            found = Classroom.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})

            params = {
                'name': data['name'],
                'count': data.get('count'),
                'type': data.get('type'),
                'type_doska': data.get('type_doska'),
                'screen': data.get('screen'),
                'info': data.get('info'),
                'corpus_id' : data.get('corpus')
            }
            new = Classroom(**normalize_params(params))
        elif subject == 'corpus':
            found = Corpus.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            new = Corpus(name=data['name'])
        elif subject == 'teacher':
            found = Teacher.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            faculty_id = data.get('faculty')
            new = Teacher(name=data['name'], faculty_id=int(faculty_id) if faculty_id else None)
        elif subject == 'group':
            found = Group.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            new = Group(name=data['name'])
        elif subject == 'student':
            found = Student.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            group_id = data.get('group')
            new = Student(name=data['name'], group_id=int(group_id) if group_id else None)
        elif subject == 'subject':
            found = Subject.query.filter_by(name=data['name']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            faculty_id = data.get('faculty')
            new = Subject(name=data['name'], faculty_id=int(faculty_id) if faculty_id else None)
        elif subject == 'timetable':
            try:
                data['time'] = int(data['time'])
                data['type'] = int(data['type'])
            except (KeyError, ValueError):
                return abort(400, f"Invalid data")
            if data['time'] > 8:
                return abort(400, jsonify({'subject': subject, 'code': '3', 'message': 'Too long time'}))
            if not data.get('date'):
                return abort(400, description="date required (YYYY-MM-DD)")
            try:
                date = datetime.fromisoformat(data['date']).date()
            except (ValueError, TypeError):
                return abort(400, description="invalid date, use YYYY-MM-DD")
            params = {
                'time': data['time'],
                'date': date,
                'teacher_id': data.get('teacher'),
                'classroom_id': data.get('classroom'),
                'subject_id': data.get('subject'),
                'type_id': data['type']
            }
            new = Timetable(**normalize_params(params))


        elif subject == 'user':
            found = User.query.filter_by(login=data['login']).first()
            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits', 'id': found.id})
            params = {
                'login': data['login'],
                'email': data.get('email'),
                'password': generate_password_hash(data['password']),
            }
            if params['email'] is not None:
                found = User.query.filter_by(email=params['email']).first()
                if found:
                    return jsonify({'subject': subject, 'code': 8, 'message': 'Already exits', 'id': found.id})

            new = User(**normalize_params(params))
        elif subject == 'consult':
            params = {
                'name': data['name'],
                'teacher_id': data.get('teacher'),
                'classroom_id': data.get('classroom'),
                'timetable_id': data.get('subject'),
                'count_place': data.get('count_place'),
                'start_time': datetime.fromisoformat(data['start_time']),
                'end_time': datetime.fromisoformat(data['end_time'])
            }
            if params['start_time'] is not None:
                if params['start_time'] < datetime.now():
                    return abort(400, description="start_time is last")
            if params['end_time'] is not None:
                if params['end_time'] < datetime.now():
                    return abort(400, description="end_time is last")
            new = Consult(**normalize_params(params))
        elif subject == 'consult_registrations':
            found = ConsultRegistration.query.filter_by(consult_id=data['consult'], student_id=data['student']).first()

            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits'})
            if Consult.query.get(data['consult']):
                if Student.query.get(data['student']):
                    new = ConsultRegistration(consult_id=data['consult'], student_id=data['student'])
                else:
                    return abort(404, description=f"student {data['student']} is not found")
            else:
                return abort(404, description=f"consult {data['consult']} is not found")

        elif subject == "timetable_groups":
            found = TimetableGroup.query.filter_by(timetable_id=data['timetable'],
                                                   group_id=data['group']).first()

            if found:
                return jsonify({'subject': subject, 'code': 7, 'message': 'Already exits'})
            found_tt = Timetable.query.get(data['timetable'])
            if found_tt:
                if Group.query.get(data['group']):

                    new = TimetableGroup(timetable_id=data['timetable'], group_id=data['group'],date=found_tt.date)
                else:
                    return abort(404, description=f"group {data['group']} is not found")
            else:
                return abort(404, description=f"timetable {data['timetable']} is not found")


        else:
            return abort(400, description="Subject is not found")
        db.session.add(new)
        save_commit_session()
        if subject == 'consult_registrations' or subject == 'timetable_groups':
            return jsonify({'subject': subject, 'code': 0})
        return jsonify({'subject': subject, 'code': 0, 'id': new.id})
    except KeyError as e:
        print(1212)
        return abort(400, f"Invalid data {e}")
    except BaseException and FloatingPointError as e:
        print(e)
        db.session.rollback()
        return jsonify({'subject': str(subject), 'code': 'error', 'text': str(e)})


@app.route('/', methods=["GET"])
def test():
    return Corpus.query.get(1).name


if __name__ == '__main__':
    if DB_LOCAL:
        with app.app_context():
            db.create_all()
    scheduler = APScheduler()
    scheduler_Background = BackgroundScheduler()
    scheduler.start()
    # scheduler.add_job(id='data_r_mess_new', func=proverka_email_passive, trigger='interval', seconds=120,
    #                   args=[180, 600, 180])
    app.run(
        host='0.0.0.0',
        port=81,
        # ssl_context=context,
        # threaded=True,
        debug=True
    )
