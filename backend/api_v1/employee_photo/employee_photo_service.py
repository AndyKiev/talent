import io

from PIL import Image, UnidentifiedImageError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api_v1.app_setting.app_setting_service import (
    get_bool_setting,
    get_int_setting,
)
from backend.api_v1.base.base_service import BaseService
from backend.api_v1.base.mutation_response import MutationResponse
from backend.api_v1.employee.employee_schema import EmployeeSchema
from backend.api_v1.employee_photo.employee_photo_messages import (
    EmployeePhotoDeleteSuccess,
    EmployeePhotoInvalidType,
    EmployeePhotoNotFound,
    EmployeePhotoSaveSuccess,
    EmployeePhotosDisabled,
    EmployeePhotoTooLarge,
)
from backend.api_v1.employee_photo.employee_photo_model import EmployeePhoto
from backend.api_v1.employee_photo.employee_photo_repository import (
    EmployeePhotoRepository,
)
from backend.api_v1.employee_photo.employee_photo_schema import EmployeePhotoMeta

MAX_RAW_BYTES = 8 * 1024 * 1024
MAX_DIMENSION = 320
JPEG_QUALITY = 80

PHOTOS_ENABLED_SETTING_KEY = "employee_photos_enabled"
PHOTOS_EMPLOYEES_MENU_KEY = "employee_photos_employees_menu"
PHOTOS_PEOPLE_REVIEW_KEY = "employee_photos_people_review"
PHOTOS_PRESENTATION_SESSION_KEY = "employee_photos_presentation_session"
PHOTOS_PRESENTATION_INDIVIDUAL_KEY = "employee_photos_presentation_individual"
PHOTOS_PRESENTATION_PPTX_KEY = "employee_photos_presentation_pptx"


class EmployeePhotoService(BaseService):
    def __init__(
        self,
        repository: EmployeePhotoRepository,
        user: EmployeeSchema | None = None,
        session: AsyncSession | None = None,
    ):
        super().__init__(repository, user=user, session=session)

    async def _get_by_employee(self, employee_id: int) -> EmployeePhoto | None:
        return await self.repository.get_by_field("employee_id", employee_id)

    async def get_photo(self, employee_id: int) -> EmployeePhoto | None:
        return await self._get_by_employee(employee_id)

    def _process_image(
        self,
        raw: bytes,
        max_bytes: int = MAX_RAW_BYTES,
        max_dimension: int = MAX_DIMENSION,
        jpeg_quality: int = JPEG_QUALITY,
    ) -> tuple[bytes, str]:
        if len(raw) > max_bytes:
            raise EmployeePhotoTooLarge(max_bytes // (1024 * 1024))
        try:
            img = Image.open(io.BytesIO(raw))
            img.load()
        except (UnidentifiedImageError, OSError, ValueError):
            raise EmployeePhotoInvalidType()

        has_alpha = img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info)
        img.thumbnail((max_dimension, max_dimension))
        out = io.BytesIO()
        if has_alpha:
            img.convert("RGBA").save(out, format="PNG", optimize=True)
            content_type = "image/png"
        else:
            img.convert("RGB").save(out, format="JPEG", quality=jpeg_quality, optimize=True)
            content_type = "image/jpeg"
        return out.getvalue(), content_type

    async def upsert_photo(self, employee_id: int, raw: bytes) -> MutationResponse[EmployeePhotoMeta]:
        if not await get_bool_setting(self.session, PHOTOS_ENABLED_SETTING_KEY, default=True):
            raise await self._resolve_domain_error(EmployeePhotosDisabled())
        max_mb = await get_int_setting(self.session, "employee_photo_max_mb", 8)
        max_dimension = await get_int_setting(self.session, "employee_photo_max_dimension", 320)
        jpeg_quality = await get_int_setting(self.session, "employee_photo_jpeg_quality", 80)
        try:
            data, content_type = self._process_image(
                raw,
                max_bytes=max_mb * 1024 * 1024,
                max_dimension=max_dimension,
                jpeg_quality=jpeg_quality,
            )
        except (EmployeePhotoInvalidType, EmployeePhotoTooLarge) as exc:
            raise await self._resolve_domain_error(exc)

        record = await self._get_by_employee(employee_id)
        if record is None:
            record = EmployeePhoto(
                employee_id=employee_id,
                content_type=content_type,
                data=data,
                size=len(data),
            )
            self.session.add(record)
        else:
            record.content_type = content_type
            record.data = data
            record.size = len(data)
        await self.session.commit()
        await self.session.refresh(record)

        detail = await self._resolve_domain_success(EmployeePhotoSaveSuccess())
        return MutationResponse(detail=detail, data=EmployeePhotoMeta.model_validate(record))

    async def delete_photo(self, employee_id: int) -> MutationResponse[None]:
        record = await self._get_by_employee(employee_id)
        if record is None:
            raise EmployeePhotoNotFound(employee_id)
        await self.session.delete(record)
        await self.session.commit()
        detail = await self._resolve_domain_success(EmployeePhotoDeleteSuccess())
        return MutationResponse(detail=detail, data=None)
