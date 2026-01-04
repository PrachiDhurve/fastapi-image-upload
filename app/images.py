from dotenv import load_dotenv
from imagekitio import ImageKit
import os

load_dotenv()

# Only provide `base_url` if a proper ImageKit API base URL is set. Many projects
# set a delivery URL (url_endpoint) in `IMAGEKIT_URL` which is not the same as the
# API base URL and will cause CloudFront 403s when used here. Use
# `IMAGEKIT_BASE_URL` if you need to override the API base URL.
imagekit = ImageKit(
    private_key=os.getenv("IMAGEKIT_PRIVATE_KEY"),
    base_url=os.getenv("IMAGEKIT_BASE_URL") or None,
)

# from dotenv import load_dotenv
# from imagekitio import ImageKit

load_dotenv()

# IMAGEKIT_BASE_URL should point to the ImageKit API base (e.g. https://api.imagekit.io).
# Some projects store the delivery URL (e.g. https://ik.imagekit.io/<your_id>) which is
# a CDN endpoint that only accepts GETs — sending uploads there causes CloudFront 403s.
raw_base = os.getenv("IMAGEKIT_BASE_URL")
base_url = None
if raw_base:
    try:
        from urllib.parse import urlparse

        parsed = urlparse(raw_base)
        # If the URL has a path component (like '/<account_id>') and hostname contains
        # 'imagekit.io', it's very likely a delivery URL — ignore it.
        if parsed.hostname and parsed.hostname.endswith("imagekit.io") and parsed.path.strip("/"):
            print("WARNING: IMAGEKIT_BASE_URL appears to be a delivery URL; ignoring it to avoid upload 403s.")
            base_url = None
        else:
            base_url = raw_base
    except Exception:
        base_url = raw_base

imagekit = ImageKit(
    private_key=os.getenv("IMAGEKIT_PRIVATE_KEY"),
    base_url=base_url,
)
