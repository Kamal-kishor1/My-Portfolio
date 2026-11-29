from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import RedirectResponse, StreamingResponse
from sqlalchemy.orm import Session
from botocore.exceptions import ClientError

from app.core.database import get_db
from app.models.resume_entry import ResumeEntry
from app.models.media import Media
from app.models.site_setting import SiteSetting
from app.schemas.resume_entry import ResumeEntryOut
from app.services.object_storage import head_object, presigned_download_url, stream_object

router = APIRouter(prefix="/api/resume", tags=["public:resume"])


@router.get("/", response_model=list[ResumeEntryOut])
def get_resume(db: Session = Depends(get_db)):
    """Public: resume has no draft/published distinction - it's all public by nature."""
    return db.query(ResumeEntry).order_by(ResumeEntry.sort_order, ResumeEntry.id).all()


@router.get("/download", include_in_schema=True)
def download_resume(db: Session = Depends(get_db)):
    """Redirect visitors to a fresh, signed download of the configured PDF."""
    setting = db.query(SiteSetting).filter(SiteSetting.key == "resume_pdf").first()
    media = (
        db.query(Media)
        .filter(Media.id == setting.media_id, Media.content_type == "application/pdf")
        .first()
        if setting and setting.media_id
        else None
    )
    if not media or not media.storage_key:
        raise HTTPException(status_code=404, detail="Résumé PDF is not available")

    url = presigned_download_url(media.storage_key, filename="Kamal_Kishor_Resume.pdf")
    return RedirectResponse(url=url, status_code=302)


@router.get("/preview", include_in_schema=True)
def preview_resume(db: Session = Depends(get_db)):
    """Stream the PDF through the API, avoiding browser-side signed storage URLs."""
    media = _resume_pdf(db)
    try:
        obj = stream_object(media.storage_key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code in {"NoSuchKey", "NotFound", "404"}:
            raise HTTPException(status_code=404, detail="Résumé PDF is not available") from exc
        raise HTTPException(status_code=503, detail="Résumé preview is unavailable") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Résumé preview is unavailable") from exc

    body = obj["Body"]

    def chunks():
        try:
            while chunk := body.read(64 * 1024):
                yield chunk
        finally:
            body.close()

    headers = {
        "Content-Disposition": 'inline; filename="Kamal_Kishor_Resume.pdf"',
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    }
    if obj.get("ETag"):
        headers["ETag"] = obj["ETag"]
    if obj.get("ContentLength") is not None:
        headers["Content-Length"] = str(obj["ContentLength"])
    return StreamingResponse(chunks(), media_type="application/pdf", headers=headers)


@router.head("/preview", include_in_schema=False)
def check_resume_preview(db: Session = Depends(get_db)):
    media = _resume_pdf(db)
    try:
        result = head_object(media.storage_key)
    except ClientError as exc:
        code = exc.response.get("Error", {}).get("Code")
        if code in {"NoSuchKey", "NotFound", "404"}:
            raise HTTPException(status_code=404, detail="Résumé PDF is not available") from exc
        raise HTTPException(status_code=503, detail="Résumé preview is unavailable") from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail="Résumé preview is unavailable") from exc
    headers = {
        "Content-Type": "application/pdf",
        "Content-Disposition": 'inline; filename="Kamal_Kishor_Resume.pdf"',
        "Content-Length": str(result.get("ContentLength", 0)),
        "Cache-Control": "private, no-store",
        "X-Content-Type-Options": "nosniff",
    }
    if result.get("ETag"):
        headers["ETag"] = result["ETag"]
    return Response(status_code=200, headers=headers)


def _resume_pdf(db: Session) -> Media:
    setting = db.query(SiteSetting).filter(SiteSetting.key == "resume_pdf").first()
    media = (
        db.query(Media)
        .filter(Media.id == setting.media_id, Media.content_type == "application/pdf")
        .first()
        if setting and setting.media_id
        else None
    )
    if not media or not media.storage_key:
        raise HTTPException(status_code=404, detail="Résumé PDF is not available")
    return media
