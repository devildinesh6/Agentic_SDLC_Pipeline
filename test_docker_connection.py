import docker

client = docker.from_env()

try:
    img = client.images.get("sdlc-sandbox")
    print("Found:", img.tags)
except Exception as e:
    print("Error type:", type(e).__name__)
    print("Error message:", e)