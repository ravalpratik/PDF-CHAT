from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.dependencies import get_document_service
from app.models.schemas import DocumentInfo
from app.services.document_service import (
    DocumentService,
    EmptyFileError,
    FileTooLargeError,
    InvalidFileTypeError,
)

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentInfo, status_code=202)
async def upload_document(
    file: UploadFile = File(...),
    service: DocumentService = Depends(get_document_service),
) -> DocumentInfo:
    try:
        content = await file.read()
        return service.upload(file.filename or "document.pdf", content)
    except InvalidFileTypeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except EmptyFileError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileTooLargeError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc


@router.get("", response_model=list[DocumentInfo])
async def list_documents(
    service: DocumentService = Depends(get_document_service),
) -> list[DocumentInfo]:
    return service.list_documents()


@router.get("/{document_id}", response_model=DocumentInfo)
async def get_document(
    document_id: str,
    service: DocumentService = Depends(get_document_service),
) -> DocumentInfo:
    document = service.get(document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


@router.delete("/{document_id}", status_code=204)
async def delete_document(
    document_id: str,
    service: DocumentService = Depends(get_document_service),
) -> None:
    if not service.delete(document_id):
        raise HTTPException(status_code=404, detail="Document not found")