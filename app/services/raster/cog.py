from pathlib import Path
from tempfile import NamedTemporaryFile
import warnings

import rasterio
from rasterio import shutil as rio_shutil
from rasterio.errors import NotGeoreferencedWarning, RasterioIOError


from app.services.storage.minio import MinioStorage, ObjectNotFoundError


def validate_geotiff(
    storage: MinioStorage,
    bucket: str,
    object_key: str,
) -> tuple[bool, str | None]:
    local_path: Path | None = None

    try:
        local_path = storage.download_to_temp(
            bucket=bucket,
            object_key=object_key,
            suffix=".tif",
        )

        with warnings.catch_warnings():
            warnings.simplefilter("error", NotGeoreferencedWarning)

            with rasterio.open(local_path) as dataset:
                return _validate_dataset(dataset)

    except NotGeoreferencedWarning:
        return False, "Raster is not georeferenced"

    except ObjectNotFoundError:
        return False, "Uploaded object not found"

    except (RasterioIOError, ValueError) as exc:
        return False, str(exc)

    finally:
        if local_path is not None:
            local_path.unlink(missing_ok=True)


def _validate_dataset(dataset) -> tuple[bool, str | None]:
    if dataset.count < 1:
        return False, "Raster has no readable bands"

    if dataset.width < 1 or dataset.height < 1:
        return False, "Raster has invalid dimensions"

    if dataset.driver != "GTiff":
        return False, f"Unsupported raster driver: {dataset.driver}"

    if dataset.crs is None:
        return False, "Raster has no CRS"

    if dataset.transform is None or dataset.transform.is_identity:
        return False, "Raster has no geotransform"

    return True, None


def generate_cog(storage: MinioStorage, source_bucket: str, source_key: str, target_bucket: str, target_key: str) -> None:
    source_path = storage.download_to_temp(source_bucket, source_key)
    target_tmp = NamedTemporaryFile(delete=False, suffix=".tif")
    target_path = Path(target_tmp.name)
    target_tmp.close()
    try:
        with rasterio.open(source_path) as src:
            rio_shutil.copy(
                src,
                target_path,
                driver="COG",
                compress="deflate",
                overview_resampling="nearest",
            )
        storage.upload_file(target_bucket, target_key, target_path, content_type="image/tiff")
    finally:
        source_path.unlink(missing_ok=True)
        target_path.unlink(missing_ok=True)
