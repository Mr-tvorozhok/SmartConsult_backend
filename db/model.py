from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


class Corpus(db.Model):
    __tablename__ = "corpus"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)

    classrooms = db.relationship("Classroom", backref="corpus", lazy=True)


class Classroom(db.Model):
    __tablename__ = "classroom"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)
    corpus_id = db.Column("corpus", db.Integer, db.ForeignKey("corpus.id"))


class Faculty(db.Model):
    __tablename__ = "faculty"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)
    classroom_id = db.Column("classroom", db.Integer, db.ForeignKey("classroom.id"))

    classroom = db.relationship("Classroom")
    teachers = db.relationship("Teacher", backref="faculty", lazy=True)
    subjects = db.relationship("Subject", backref="faculty", lazy=True)


class Group(db.Model):
    __tablename__ = "group"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)

    students = db.relationship("Student", backref="group", lazy=True)


class Student(db.Model):
    __tablename__ = "student"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)
    group_id = db.Column("group", db.Integer, db.ForeignKey("group.id"))

    registrations = db.relationship("ConsultRegistration", backref="student", lazy=True)


class Teacher(db.Model):
    __tablename__ = "teacher"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)
    faculty_id = db.Column("faculty", db.Integer, db.ForeignKey("faculty.id"))

    timetables = db.relationship("Timetable", backref="teacher", lazy=True)


class Subject(db.Model):
    __tablename__ = "subject"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)
    faculty_id = db.Column("faculty", db.Integer, db.ForeignKey("faculty.id"))


class Timetable(db.Model):
    __tablename__ = "timetable"

    id = db.Column(db.Integer, primary_key=True)

    time = db.Column(db.Integer)

    group_id = db.Column("group", db.Integer, db.ForeignKey("group.id"))
    teacher_id = db.Column("teacher", db.Integer, db.ForeignKey("teacher.id"))
    classroom_id = db.Column("classroom", db.Integer, db.ForeignKey("classroom.id"))
    subject_id = db.Column("subject", db.Integer, db.ForeignKey("subject.id"))

    type_id = db.Column("type", db.Integer)

    classroom = db.relationship("Classroom")
    subject = db.relationship("Subject")

    groups = db.relationship("TimetableGroup", backref="timetable", lazy=True)
    consult = db.relationship("Consult", backref="timetable", uselist=False)


class Consult(db.Model):
    __tablename__ = "consult"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.Text)
    classroom_id = db.Column("classroom", db.Integer, db.ForeignKey("classroom.id"))
    teacher_id = db.Column("teacher", db.Integer, db.ForeignKey("teacher.id"))
    timetable_id = db.Column("timetable", db.Integer, db.ForeignKey("timetable.id"))

    count_place = db.Column(db.Integer)

    start_time = db.Column(db.DateTime)
    end_time = db.Column(db.DateTime)

    max_students = db.Column(db.Integer)

    classroom = db.relationship("Classroom")
    teacher = db.relationship("Teacher")

    registrations = db.relationship("ConsultRegistration", backref="consult", lazy=True)


class User(db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.Text)

    type_id = db.Column("type", db.Integer)

    link = db.Column(db.Integer)


class ConsultRegistration(db.Model):
    __tablename__ = "consult_registrations"

    consult_id = db.Column(db.Integer, db.ForeignKey("consult.id"), primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey("student.id"), primary_key=True)

    registration_time = db.Column(
        db.DateTime,
        default=datetime.now()
    )


class TimetableGroup(db.Model):
    __tablename__ = "timetable_groups"

    timetable_id = db.Column(
        db.Integer,
        db.ForeignKey("timetable.id"),
        primary_key=True
    )

    group_id = db.Column(
        db.Integer,
        db.ForeignKey("group.id"),
        primary_key=True
    )

    group = db.relationship("Group")
def save_commit_session(logging=''):
    try:
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        if logging != '':
            logging.error(f'Ошибка при сохранении данных в БД: {e}')
        print("Ошибка добавления в БД",e)
        return False
    return True