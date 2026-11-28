"""Project service layer."""

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, ForbiddenError
from app.core.url_utils import validate_and_normalize_url
from app.models.project import Project
from app.models.user import User
from app.schemas.project import ProjectCreate, ProjectUpdate, ProjectResponse, ProjectListResponse


class ProjectService:
    """Handles project CRUD operations with ownership enforcement."""

    def __init__(self, db: Session):
        self.db = db

    def _get_project_or_404(self, project_id: str, user: User) -> Project:
        """Fetch a project by ID, ensuring it belongs to the user."""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            raise NotFoundError("Project not found")
        if project.user_id != user.id:
            raise ForbiddenError("You do not own this project")
        return project

    def list_projects(self, user: User) -> ProjectListResponse:
        """List all projects belonging to the user."""
        projects = (
            self.db.query(Project)
            .filter(Project.user_id == user.id)
            .order_by(Project.created_at.desc())
            .all()
        )
        return ProjectListResponse(
            projects=[ProjectResponse.model_validate(p) for p in projects],
            total=len(projects),
        )

    def create_project(self, data: ProjectCreate, user: User) -> ProjectResponse:
        """Create a new project."""
        normalized_url = validate_and_normalize_url(data.base_url)
        project = Project(
            user_id=user.id,
            name=data.name.strip(),
            description=(data.description or "").strip(),
            base_url=normalized_url,
            specification_path=(data.specification_path or "").strip(),
        )
        self.db.add(project)
        self.db.commit()
        self.db.refresh(project)
        return ProjectResponse.model_validate(project)

    def get_project(self, project_id: str, user: User) -> ProjectResponse:
        """Get a single project by ID (owned by user)."""
        project = self._get_project_or_404(project_id, user)
        return ProjectResponse.model_validate(project)

    def update_project(
        self, project_id: str, data: ProjectUpdate, user: User
    ) -> ProjectResponse:
        """Update a project (owned by user)."""
        project = self._get_project_or_404(project_id, user)
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if field == "base_url" and value is not None:
                value = validate_and_normalize_url(value)
            setattr(project, field, value)
        self.db.commit()
        self.db.refresh(project)
        return ProjectResponse.model_validate(project)

    def delete_project(self, project_id: str, user: User) -> None:
        """Delete a project (owned by user) with cascade."""
        project = self._get_project_or_404(project_id, user)
        self.db.delete(project)
        self.db.commit()
