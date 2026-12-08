FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt gunicorn
ENV NLTK_DATA=/usr/share/nltk_data
COPY sentiment/vader_lexicon.zip /usr/share/nltk_data/sentiment/vader_lexicon.zip
COPY app.py ./
EXPOSE 5000
CMD ["sh", "-c", "exec gunicorn app:app --bind 0.0.0.0:${PORT:-5000}"]
