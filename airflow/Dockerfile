FROM apache/airflow:3.4.0-python3.11

COPY requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir \
    "apache-airflow==3.4.0" \
    -r /tmp/requirements.txt \
    && pip check

COPY airflow/minio_init.py /opt/airflow/minio_init.py
