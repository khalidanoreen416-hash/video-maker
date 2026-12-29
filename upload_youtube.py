import os
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

VIDEO_FILE = "promo_video.mp4"

def upload_to_youtube():
    if os.path.exists("meta.txt"):
        with open("meta.txt", "r", encoding="utf-8") as f:
            lines = f.read().splitlines()
            product_name = lines[0] if len(lines) > 0 else "Trending Product"
            product_price = lines[1] if len(lines) > 1 else "Special Offer"
    else:
        product_name = "Trending Product"
        product_price = "Special Offer"

    yt_title = f"{product_name} Only {product_price} 🔥 #Shorts"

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
                "#Pakistan #OnlineShopping #CashOnDelivery #Shorts #ViralProducts #DarazFinds"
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

    print(f"Video Uploaded! Title: {yt_title} | Video ID: {response['id']}")

if __name__ == "__main__":
    upload_to_youtube()
