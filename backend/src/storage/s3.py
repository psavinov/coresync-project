"""S3-compatible backend (I-05.11): boto3 against RustFS locally or any S3 service in production."""
import logging

from storage import GET_EXPIRES, PUT_EXPIRES, StorageError, StoredObject, check_key, check_prefix

log = logging.getLogger(__name__)


class S3Storage:
    name = "s3"

    def __init__(self, bucket, client, presign_client=None, create_bucket=False, cors_origins=None):
        if not bucket:
            raise StorageError("STORAGE_BUCKET is required for the s3 backend")
        self.bucket = bucket
        self.client = client
        self.presign_client = presign_client or client       # signs with the address browsers reach
        if create_bucket:
            self.ensure_bucket(cors_origins)

    @classmethod
    def from_config(cls, config):
        import boto3
        from botocore.config import Config
        common = {
            "region_name": config.get("storage_region") or "us-east-1",
            "aws_access_key_id": config.get("storage_access_key") or None,
            "aws_secret_access_key": config.get("storage_secret_key") or None,
            # Path-style works with RustFS/MinIO-style servers and with AWS; SigV4 for presigned URLs.
            "config": Config(signature_version="s3v4", s3={"addressing_style": "path"},
                             retries={"max_attempts": 3, "mode": "standard"}, connect_timeout=5, read_timeout=30),
        }
        endpoint = config.get("storage_endpoint") or None
        public = config.get("storage_public_endpoint") or endpoint
        client = boto3.client("s3", endpoint_url=endpoint, **common)
        presign = boto3.client("s3", endpoint_url=public, **common) if public != endpoint else client
        return cls(config.get("storage_bucket"), client, presign,
                   create_bucket=bool(config.get("storage_create_bucket")), cors_origins=config.get("cors_origins"))

    def ensure_bucket(self, cors_origins=None):
        """Local setup: create the bucket and let the SPA's origins PUT presigned uploads and GET objects from the
        browser (avatars, I-05.12). In production the bucket and its CORS rule are set up with the platform."""
        from botocore.exceptions import ClientError
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except ClientError:
            self.client.create_bucket(Bucket=self.bucket)
            log.info("created storage bucket %s", self.bucket)
        origins = [cors_origins] if isinstance(cors_origins, str) else list(cors_origins or [])
        if not origins:
            return
        try:
            self.client.put_bucket_cors(Bucket=self.bucket, CORSConfiguration={"CORSRules": [{
                "AllowedOrigins": origins, "AllowedMethods": ["PUT", "GET"], "AllowedHeaders": ["Content-Type"],
                "MaxAgeSeconds": 3600}]})
        except ClientError as exc:                      # not every S3-compatible server supports bucket CORS
            log.warning("couldn't set CORS on bucket %s: %s", self.bucket, exc)

    def put(self, key, data, content_type):
        self.client.put_object(Bucket=self.bucket, Key=check_key(key), Body=data, ContentType=content_type)
        return StoredObject(key, content_type, len(data))

    def head(self, key):
        from botocore.exceptions import ClientError
        try:
            meta = self.client.head_object(Bucket=self.bucket, Key=check_key(key))
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return None
            raise
        return StoredObject(key, meta.get("ContentType") or "application/octet-stream", meta["ContentLength"])

    def get(self, key):
        from botocore.exceptions import ClientError
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=check_key(key))
        except ClientError as exc:
            if exc.response.get("Error", {}).get("Code") in ("404", "NoSuchKey", "NotFound"):
                return None
            raise
        data = obj["Body"].read()
        return StoredObject(key, obj.get("ContentType") or "application/octet-stream", len(data), data)

    def delete(self, key):
        self.client.delete_object(Bucket=self.bucket, Key=check_key(key))

    def delete_prefix(self, prefix):
        removed = 0
        paginator = self.client.get_paginator("list_objects_v2")
        for page in paginator.paginate(Bucket=self.bucket, Prefix=check_prefix(prefix)):
            keys = [{"Key": o["Key"]} for o in page.get("Contents") or []]
            if keys:
                self.client.delete_objects(Bucket=self.bucket, Delete={"Objects": keys, "Quiet": True})
                removed += len(keys)
        return removed

    def presigned_put(self, key, content_type, expires=PUT_EXPIRES, size=None):
        params = {"Bucket": self.bucket, "Key": check_key(key), "ContentType": content_type}
        if size is not None:
            params["ContentLength"] = int(size)     # SF-020: signed, so S3 rejects any other body length
        url = self.presign_client.generate_presigned_url("put_object", Params=params, ExpiresIn=expires, HttpMethod="PUT")
        return {"url": url, "method": "PUT", "headers": {"Content-Type": content_type}, "expires_in": expires}

    def presigned_get(self, key, expires=GET_EXPIRES):
        return self.presign_client.generate_presigned_url(
            "get_object", Params={"Bucket": self.bucket, "Key": check_key(key)}, ExpiresIn=expires)
