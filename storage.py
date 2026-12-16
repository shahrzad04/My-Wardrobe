import os
import uuid
import boto3


S3_ENDPOINT = os.environ.get("S3_ENDPOINT")
S3_ACCESS_KEY = os.environ.get("S3_ACCESS_KEY")
S3_SECRET_KEY = os.environ.get("S3_SECRET_KEY")
S3_BUCKET_NAME = os.environ.get("S3_BUCKET_NAME")


if not all([S3_ENDPOINT, S3_ACCESS_KEY, S3_SECRET_KEY, S3_BUCKET_NAME]):
    raise RuntimeError("S3 environment variables are missing.")


s3 = boto3.client(
    "s3",
    endpoint_url=S3_ENDPOINT,
    aws_access_key_id=S3_ACCESS_KEY,
    aws_secret_access_key=S3_SECRET_KEY,
    region_name="auto"
)


def upload_image(file, content_type):
    extension = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{extension}"

    s3.upload_fileobj(
        file,
        S3_BUCKET_NAME,
        filename,
        ExtraArgs={"ContentType": content_type}
    )

    return filename


def delete_image(filename):
    if filename:
        s3.delete_object(
            Bucket=S3_BUCKET_NAME,
            Key=filename
        )


def get_image_url(filename):
    if not filename:
        return ""

    return s3.generate_presigned_url(
        "get_object",
        Params={
            "Bucket": S3_BUCKET_NAME,
            "Key": filename
        },
        ExpiresIn=3600
    )