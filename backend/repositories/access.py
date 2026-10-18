from db.models import Project


def find_project(db, project_id):
    return db.query(Project).filter(Project.id == project_id).first()
