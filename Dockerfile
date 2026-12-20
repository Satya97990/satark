FROM python:3.13-slim

# tesseract reads the screenshots people send to the WhatsApp bot
# (on the website the phone reads the screenshot itself, the image is never uploaded)
RUN apt-get update \
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-osd tesseract-ocr-hin \
      tesseract-ocr-kan tesseract-ocr-tam tesseract-ocr-tel \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# most hosts (Render, Railway, HF Spaces) pass the port in $PORT
ENV PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
