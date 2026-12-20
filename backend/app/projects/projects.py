from unittest import result
import io
import logging
import os
from uuid import uuid4

import boto3
from botocore.exceptions import BotoCoreError, ClientError
from PIL import Image, UnidentifiedImageError
from starlette.concurrency import run_in_threadpool

from app.database import get_db
from app.projects.models import Project
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from app.auth.dependencies import get_owner
from .schemas import ProjectCreateRequest, ProjectUpdateRequest

router = APIRouter(
  prefix="/projects",
  tags=["projects"],
)
logger = logging.getLogger(__name__)
MAX_IMAGE_BYTES = 10 * 1024 * 1024
IMAGE_TYPES = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}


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


def projects_with_images(rows):
    projects = {}
    for row in rows:
        values = dict(row._mapping)
        image_id = values.pop("image_id")
        image_url = values.pop("image_url")
        alt_text = values.pop("image_alt_text")
        sort_order = values.pop("image_sort_order")
        project = projects.setdefault(values["id"], {**values, "images": []})
        if image_id is not None:
            project["images"].append({
                "id": image_id,
                "image_url": image_url,
                "alt_text": alt_text,
                "sort_order": sort_order,
            })
    return list(projects.values())


PROJECTS_WITH_IMAGES = """
    SELECT p.*, i.id AS image_id, i.image_url AS image_url,
           i.alt_text AS image_alt_text, i.sort_order AS image_sort_order
    FROM projects p
    LEFT JOIN project_images i ON i.project_id = p.id
"""


# get all projects
@router.get("/")
async def get_all_projects(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(text(
        PROJECTS_WITH_IMAGES
        + " WHERE p.id IN (SELECT id FROM projects ORDER BY id LIMIT :limit OFFSET :offset)"
        + " ORDER BY p.id, i.sort_order, i.id"
    ), {"limit": limit, "offset": offset})
    return projects_with_images(result.fetchall())

# get project by Id
@router.get("/{project_id}")
async def get_project_by_id(project_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        text(PROJECTS_WITH_IMAGES + " WHERE p.id = :id ORDER BY i.sort_order, i.id"),
        {"id": project_id},
    )
    projects = projects_with_images(result.fetchall())
    if not projects:
        raise HTTPException(status_code=404, detail="Project not found")
    return projects[0]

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
@router.post("/{project_id}/images/upload", dependencies=[Depends(get_owner)])
async def upload_project_image(project_id: int, file: UploadFile = File(...), db: AsyncSession = Depends(get_db)):
    result = await db.execute(text("SELECT id FROM projects WHERE id = :id"), {"id": project_id})
    if result.first() is None:
        raise HTTPException(status_code=404, detail="Project not found")
    endpoint = os.getenv("R2_ENDPOINT_URL")
    bucket = os.getenv("R2_BUCKET")
    access_key = os.getenv("R2_ACCESS_KEY_ID")
    secret = os.getenv("R2_SECRET_ACCESS_KEY")
    public_url = os.getenv("R2_PUBLIC_BASE_URL", "").rstrip("/")
    if not all((endpoint, bucket, access_key, secret, public_url)) or not public_url.startswith("https://"):
        logger.error("R2 storage is not configured")
        raise HTTPException(status_code=503, detail="Image storage is not configured")
    content = await file.read(MAX_IMAGE_BYTES + 1)
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="Image exceeds the 10 MB limit")
    try:
        with Image.open(io.BytesIO(content)) as image:
            image_type = IMAGE_TYPES.get(image.format or "")
            if image_type is None or image.width * image.height > 25_000_000:
                raise HTTPException(status_code=400, detail="Use a JPEG, PNG or WebP image up to 25 megapixels")
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise HTTPException(status_code=400, detail="Invalid image file")
    extension, content_type = image_type
    key = f"projects/{project_id}/{uuid4().hex}.{extension}"
    client = boto3.client("s3", endpoint_url=endpoint, aws_access_key_id=access_key, aws_secret_access_key=secret, region_name="auto")
    try:
        await run_in_threadpool(client.put_object, Bucket=bucket, Key=key, Body=content, ContentType=content_type)
    except (BotoCoreError, ClientError):
        logger.exception("Could not upload project image")
        raise HTTPException(status_code=502, detail="Could not upload image to storage")
    try:
        await db.execute(
            text("INSERT INTO project_images (project_id, image_url, alt_text) VALUES (:project_id, :image_url, NULL)"),
            {"project_id": project_id, "image_url": f"{public_url}/{key}"},
        )
        await db.commit()
    except Exception:
        await db.rollback()
        try:
            await run_in_threadpool(client.delete_object, Bucket=bucket, Key=key)
        except (BotoCoreError, ClientError):
            logger.exception("Could not clean up uploaded project image %s", key)
        raise
    return {"message": "Image added successfully"}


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