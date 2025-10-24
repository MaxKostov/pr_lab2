FROM python:3.11-slim
WORKDIR /app
COPY server_mt.py /app/server_mt.py
COPY site /srv
EXPOSE 8000
ENTRYPOINT ["python","-u","/app/server_mt.py"]
CMD ["8000","/srv","--workers","8"]
