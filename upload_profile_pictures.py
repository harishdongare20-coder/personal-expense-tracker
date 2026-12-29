from google.cloud import storage
import os

BUCKET_NAME = "personal-expense-tracker-uploads-2026"
UPLOAD_FOLDER = "static/uploads"

client = storage.Client()
bucket = client.bucket(BUCKET_NAME)

for filename in os.listdir(UPLOAD_FOLDER):

    file_path = os.path.join(UPLOAD_FOLDER, filename)

    if os.path.isfile(file_path):

        blob = bucket.blob(f"profile_pictures/{filename}")

        blob.upload_from_filename(file_path)

        print(f"Uploaded successfully: {filename}")

print("\nAll profile pictures uploaded!")
