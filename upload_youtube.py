import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

VIDEO_FILE = "promo_video.mp4"

def upload_to_youtube():
    product_name = os.environ.get("PRODUCT_NAME", "M10 Wireless Earbuds").strip()
    product_price = os.environ.get("PRODUCT_PRICE", "Rs. 1340").strip()
    yt_title = os.environ.get("YT_TITLE", f"{product_name} Only {product_price} #Shorts").strip()
    if "#Shorts" not in yt_title and "#shorts" not in yt_title:
        yt_title = f"{yt_title} #Shorts"

    creds = Credentials(
        token=None,
        refresh_token=os.environ["YT_REFRESH_TOKEN"],
        token_uri="https://oauth2.googleapis." + "com/token",
        client_id=os.environ["YT_CLIENT_ID"],
        client_secret=os.environ["YT_CLIENT_SECRET"],
        scopes=["https://www.googleapis." + "com/auth/youtube.upload"]
    )

    youtube = build("youtube", "v3", credentials=creds)

    body = {
        "snippet": {
            "title": yt_title[:100],
            "description": (
                f"{product_name} - Only {product_price}!\n"
                "Order now with Cash on Delivery across Pakistan!\n\n"
                "#Pakistan #OnlineShopping #CashOnDelivery #Shorts #Gadgets #ViralProducts"
            ),
            "tags": [product_name, "Online Shopping Pakistan", "Shorts", "COD Pakistan"],
            "categoryId": "22"
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False
        }
    }

    media = MediaFileUpload(VIDEO_FILE, chunksize=-1, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)

    response = None
    while response is None:
        status, response = request.next_chunk()

    print(f"Video Uploaded! Video ID: {response['id']}")

if __name__ == "__main__":
    upload_to_youtube()
