from unittest import result

from app.database import get_db
from app.projects.models import Project
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends, HTTPException
from app.auth.dependencies import get_owner
from .schemas import ProjectCreateRequest, ProjectUpdateRequest

router = APIRouter(
  prefix="/projects",
  tags=["projects"],
)


# Create a project 
@router.post("/", dependencies=[Depends(get_owner)])
async def create_project(request: ProjectCreateRequest, db: AsyncSession = Depends(get_db)):
    new_project = Project(
        title=request.title,
        summary=request.summary,
        github_url=request.github_url,
        deployed_url=request.deployed_url
    )
    db.add(new_project)
    await db.commit()
    await db.refresh(new_project)
    return new_project


# get all projects
@router.get("/")
async def get_all_projects(db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM projects"))
    projects = result.fetchall()
    return projects

# get project by Id
@router.get("/{project_id}")
async def get_project_by_id(project_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM projects WHERE id = :id"), {"id": project_id})
    project = result.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project

# update a project
@router.patch("/{project_id}", dependencies=[Depends(get_owner)])
async def update_project(project_id: int, request: ProjectUpdateRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM projects WHERE id = :id"), {"id": project_id})
    project = result.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.execute(
        text(
            "UPDATE projects SET title = :title, summary = :summary, github_url = :github_url, deployed_url = :deployed_url, updated_at = CURRENT_TIMESTAMP WHERE id = :id"
        ),
        {
            "id": project_id,
            "title": request.title,
            "summary": request.summary,
            "github_url": request.github_url,
            "deployed_url": request.deployed_url,
        },
    )
    await db.commit()
    return {"message": "Project updated successfully"}

# delete a project
@router.delete("/{project_id}", dependencies=[Depends(get_owner)])
async def delete_project(project_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM projects WHERE id = :id"), {"id": project_id})
    project = result.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.execute(text("DELETE FROM projects WHERE id = :id"), {"id": project_id})
    await db.commit()
    return {"message": "Project deleted successfully"}


# Add an image to a project
@router.post("/{project_id}/images", dependencies=[Depends(get_owner)])
async def add_project_image(project_id: int, image_url: str, alt_text: str | None = None, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM projects WHERE id = :id"), {"id": project_id})
    project = result.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.execute(
        text(
            "INSERT INTO project_images (project_id, image_url, alt_text) VALUES (:project_id, :image_url, :alt_text)"
        ),
        {
            "project_id": project_id,
            "image_url": image_url,
            "alt_text": alt_text,
        },
    )
    await db.commit()
    return {"message": "Image added successfully"}

# Remove an image from a project
@router.delete("/{project_id}/images/{image_id}", dependencies=[Depends(get_owner)])
async def remove_project_image(project_id: int, image_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT * FROM projects WHERE id = :id"), {"id": project_id})
    project = result.fetchone()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    result = await db.execute(text("SELECT * FROM project_images WHERE id = :id AND project_id = :project_id"), {"id": image_id, "project_id": project_id})
    image = result.fetchone()
    if not image:
        raise HTTPException(status_code=404, detail="Image not found")
    await db.execute(text("DELETE FROM project_images WHERE id = :id"), {"id": image_id})
    await db.commit()
    return {"message": "Image removed successfully"}