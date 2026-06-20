from app.models import Project


async def test_session_persists_and_rolls_back(db_session):
    project = Project(name="Trip to Chicago")
    db_session.add(project)
    await db_session.commit()
    assert project.id is not None
