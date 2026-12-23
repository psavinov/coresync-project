# File storage

One interface, two backends: GridFS in MongoDB (default) or any S3-compatible service.

| File | Contents |
|------|----------|
| [`__init__.py`](__init__.py) | `get_storage()` with `put`, `get`, `delete` and signed links |
| [`gridfs_backend.py`](gridfs_backend.py), [`s3.py`](s3.py) | The backends |
| [`controller.py`](controller.py) | Signed upload and download links for GridFS |
| [`avatars.py`](avatars.py) | Profile pictures: upload, re-encode, private links |

Uploaded pictures are always re-encoded, which removes location data and anything hidden in the file.
