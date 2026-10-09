FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY api ./api
COPY mcp_server ./mcp_server
COPY workflow ./workflow
COPY rag_service ./rag_service
COPY content_analysis_agent ./content_analysis_agent
COPY question_generation_agent ./question_generation_agent
COPY question_validation_agent ./question_validation_agent
COPY answer_evaluation_agent ./answer_evaluation_agent
EXPOSE 8000
CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
