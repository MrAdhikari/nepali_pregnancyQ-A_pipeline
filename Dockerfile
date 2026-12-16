FROM apache/airflow:2.10.5-python3.12

USER root
RUN mkdir -p /opt/airflow/hf-cache && \
    chown airflow:root /opt/airflow/hf-cache

USER airflow
RUN pip install --no-cache-dir \
    "pandas>=2.1.2,<2.2" \
    "psycopg[binary]>=3.2.10" \
    "python-calamine>=0.10.0" \
    "sentencepiece>=0.2.0" \
    "torch==2.6.0" \
    "transformers==4.46.3" \
    "xlrd>=2.0.2"
