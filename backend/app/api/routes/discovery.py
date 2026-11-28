"""Discovery routes for API endpoint management and OpenAPI/URL ingestion."""

import json
from typing import Any
import httpx
from fastapi import APIRouter, Depends, UploadFile, File, Body, status, HTTPException
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.api.dependencies.auth import get_current_user
from app.models.user import User
from app.models.project import Project
from app.models.endpoint import APIEndpoint
from app.core.exceptions import NotFoundError, ForbiddenError, BadRequestError
from app.core.url_utils import validate_and_normalize_url
from app.discovery.openapi_parser import OpenAPIParser
from app.discovery.url_analyzer import URLAnalyzer
from app.schemas.endpoint import (
    EndpointCreate,
    EndpointUpdate,
    EndpointResponse,
    EndpointListResponse,
)

router = APIRouter(prefix="/discovery", tags=["Discovery"])


def _verify_project(db: Session, project_id: str, user: User) -> Project:
    """Verify user owns the project."""
    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise NotFoundError("Project not found")
    if project.user_id != user.id:
        raise ForbiddenError("You do not own this project")
    return project


@router.post(
    "/upload/{project_id}",
    response_model=list[EndpointResponse],
    summary="Upload OpenAPI / Swagger Specification",
)
async def upload_specification(
    project_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EndpointResponse]:
    """Parse an uploaded OpenAPI/Swagger JSON or YAML file and persist discovered endpoints."""
    project = _verify_project(db, project_id, current_user)

    content_bytes = await file.read()
    content_str = content_bytes.decode("utf-8", errors="replace")

    filename = file.filename or ""
    is_json = filename.endswith(".json") or content_str.strip().startswith("{")
    spec_format = "json" if is_json else "yaml"

    try:
        parser = OpenAPIParser(content_str, spec_format=spec_format)
        extracted = parser.get_endpoints()
    except Exception as e:
        raise BadRequestError(f"Failed to parse OpenAPI specification: {str(e)}")

    created_endpoints = []
    for ep in extracted:
        # Check if already exists in this project
        existing = db.query(APIEndpoint).filter(
            APIEndpoint.project_id == project.id,
            APIEndpoint.path == ep["path"],
            APIEndpoint.method == ep["method"],
        ).first()

        if not existing:
            new_ep = APIEndpoint(
                project_id=project.id,
                path=ep["path"],
                method=ep["method"],
                description=ep.get("description", ""),
                parameters=ep.get("parameters", {}),
                request_schema=ep.get("request_schema", {}),
                response_schema=ep.get("response_schema", {}),
                authentication_required=ep.get("authentication_required", False),
            )
            db.add(new_ep)
            created_endpoints.append(new_ep)
        else:
            created_endpoints.append(existing)

    db.commit()
    for ep in created_endpoints:
        db.refresh(ep)

    return [EndpointResponse.model_validate(e) for e in created_endpoints]


@router.post(
    "/url/{project_id}",
    response_model=list[EndpointResponse],
    summary="Discover API Endpoints from URL",
)
async def discover_from_url(
    project_id: str,
    payload: dict[str, str] = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[EndpointResponse]:
    """Inspect an API URL for OpenAPI/Swagger documentation and extract endpoints."""
    project = _verify_project(db, project_id, current_user)
    raw_target_url = payload.get("url") or project.base_url
    target_url = validate_and_normalize_url(raw_target_url)

    discovery_urls = [
        f"{target_url}/openapi.json",
        f"{target_url}/swagger.json",
        f"{target_url}/api/openapi.json",
        f"{target_url}/docs",
    ]

    discovered_endpoints = []
    spec_found = False

    async with httpx.AsyncClient(verify=False, timeout=8.0) as client:
        for probe_url in discovery_urls:
            try:
                resp = await client.get(probe_url)
                if resp.status_code == 200 and ("openapi" in resp.text.lower() or "swagger" in resp.text.lower() or "paths" in resp.text.lower()):
                    try:
                        parser = OpenAPIParser(resp.text, spec_format="json" if probe_url.endswith(".json") else "yaml")
                        extracted = parser.get_endpoints()
                        if extracted:
                            spec_found = True
                            for ep in extracted:
                                existing = db.query(APIEndpoint).filter(
                                    APIEndpoint.project_id == project.id,
                                    APIEndpoint.path == ep["path"],
                                    APIEndpoint.method == ep["method"],
                                ).first()
                                if not existing:
                                    new_ep = APIEndpoint(
                                        project_id=project.id,
                                        path=ep["path"],
                                        method=ep["method"],
                                        description=ep.get("description", ""),
                                        parameters=ep.get("parameters", {}),
                                        request_schema=ep.get("request_schema", {}),
                                        response_schema=ep.get("response_schema", {}),
                                        authentication_required=ep.get("authentication_required", False),
                                    )
                                    db.add(new_ep)
                                    discovered_endpoints.append(new_ep)
                                else:
                                    # Update existing endpoint definition from OpenAPI spec
                                    existing.description = ep.get("description", existing.description)
                                    existing.parameters = ep.get("parameters", existing.parameters)
                                    existing.request_schema = ep.get("request_schema", existing.request_schema)
                                    existing.response_schema = ep.get("response_schema", existing.response_schema)
                                    existing.authentication_required = ep.get("authentication_required", existing.authentication_required)
                                    discovered_endpoints.append(existing)
                            db.commit()
                            break
                    except Exception:
                        continue
            except Exception:
                continue

    # If no spec automatically discovered, raise clear error rather than silently fabricating dummy endpoints
    if not spec_found or not discovered_endpoints:
        raise BadRequestError(
            f"Could not discover OpenAPI/Swagger specification at '{target_url}'. "
            "Please ensure the API is running and serves an OpenAPI specification (e.g. /openapi.json), "
            "or upload an OpenAPI specification file directly."
        )

    for ep in discovered_endpoints:
        db.refresh(ep)

    return [EndpointResponse.model_validate(e) for e in discovered_endpoints]


@router.get(
    "/projects/{project_id}/endpoints",
    response_model=EndpointListResponse,
    summary="List discovered endpoints",
)
def list_endpoints(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EndpointListResponse:
    """List all discovered API endpoints for a project."""
    _verify_project(db, project_id, current_user)
    endpoints = (
        db.query(APIEndpoint)
        .filter(APIEndpoint.project_id == project_id)
        .order_by(APIEndpoint.path, APIEndpoint.method)
        .all()
    )
    return EndpointListResponse(
        endpoints=[EndpointResponse.model_validate(e) for e in endpoints],
        total=len(endpoints),
    )


@router.post(
    "/projects/{project_id}/endpoints",
    response_model=EndpointResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Add an endpoint",
)
def create_endpoint(
    project_id: str,
    data: EndpointCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EndpointResponse:
    """Manually add an API endpoint to a project."""
    _verify_project(db, project_id, current_user)
    endpoint = APIEndpoint(
        project_id=project_id,
        path=data.path,
        method=data.method.upper(),
        description=data.description or "",
        parameters=data.parameters or {},
        request_schema=data.request_schema or {},
        response_schema=data.response_schema or {},
        authentication_required=data.authentication_required,
    )
    db.add(endpoint)
    db.commit()
    db.refresh(endpoint)
    return EndpointResponse.model_validate(endpoint)


@router.get(
    "/endpoints/{endpoint_id}",
    response_model=EndpointResponse,
    summary="Get an endpoint",
)
def get_endpoint(
    endpoint_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EndpointResponse:
    """Get details of a specific endpoint."""
    endpoint = db.query(APIEndpoint).filter(APIEndpoint.id == endpoint_id).first()
    if not endpoint:
        raise NotFoundError("Endpoint not found")
    _verify_project(db, endpoint.project_id, current_user)
    return EndpointResponse.model_validate(endpoint)


@router.put(
    "/endpoints/{endpoint_id}",
    response_model=EndpointResponse,
    summary="Update an endpoint",
)
def update_endpoint(
    endpoint_id: str,
    data: EndpointUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> EndpointResponse:
    """Update an endpoint's details."""
    endpoint = db.query(APIEndpoint).filter(APIEndpoint.id == endpoint_id).first()
    if not endpoint:
        raise NotFoundError("Endpoint not found")
    _verify_project(db, endpoint.project_id, current_user)

    update_data = data.model_dump(exclude_unset=True)
    if "method" in update_data and update_data["method"]:
        update_data["method"] = update_data["method"].upper()
    for field, value in update_data.items():
        setattr(endpoint, field, value)
    db.commit()
    db.refresh(endpoint)
    return EndpointResponse.model_validate(endpoint)


@router.delete(
    "/endpoints/{endpoint_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete an endpoint",
)
def delete_endpoint(
    endpoint_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> None:
    """Delete an endpoint."""
    endpoint = db.query(APIEndpoint).filter(APIEndpoint.id == endpoint_id).first()
    if not endpoint:
        raise NotFoundError("Endpoint not found")
    _verify_project(db, endpoint.project_id, current_user)
    db.delete(endpoint)
    db.commit()
