import os
import json
import logging
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from api.request_models import ActivityRequest, EvaluationRequest
from api.response_models import ActivityResponse, EvaluationResponse
from mcp_server.google_drive import (
    search_pdf,
    read_google_drive,
    upload_pdf_to_google_drive,
    KNOWN_FOLDERS
)
from workflow.workflow_manager import WorkflowManager
from content_analysis_agent.gemini_client import ask_llm

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

app = FastAPI(
    title="AI Activity Generation API",
    version="1.0.0",
    description="AI Multi-Agent Educational Platform"
)

# Enable CORS for all frontends and services
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

workflow = WorkflowManager()

# Resilient Redis cache client
redis_client = None
try:
    import redis
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    redis_client = redis.Redis(
        host=redis_host,
        port=redis_port,
        db=0,
        decode_responses=True,
        socket_connect_timeout=2
    )
    redis_client.ping()
    log.info(f"Connected to Redis cache at {redis_host}:{redis_port}")
except Exception as e:
    log.warning(f"Redis cache unavailable ({e}); running without caching.")
    redis_client = None


@app.get("/")
def home():
    return {
        "message": "AI Activity Generation API",
        "redis_connected": redis_client is not None
    }


@app.get("/health")
def health():
    return {
        "status": "UP",
        "redis": "CONNECTED" if redis_client is not None else "DISCONNECTED"
    }


@app.post(
    "/generate-activity",
    response_model=ActivityResponse
)
def generate_activity(request: ActivityRequest):
    grade = request.gradeLevel or "GRADE_3"
    difficulty = request.difficultyLevel or "EASY"

    # 1. Check Redis Cache (keyed by subject, topic, activityType, grade, difficulty, question count)
    cache_key = f"ai:activity:{request.subject.strip().lower()}:{request.topic.strip().lower()}:{request.activityType.strip().upper()}:{grade.strip().upper()}:{difficulty.strip().upper()}:{request.numberOfQuestions}"
    if redis_client:
        try:
            cached_val = redis_client.get(cache_key)
            if cached_val:
                log.info(f"Cache HIT for key: {cache_key}")
                data = json.loads(cached_val)
                return ActivityResponse(**data)
        except Exception as e:
            log.warning(f"Redis cache read error: {e}")

    # 2. Retrieve lesson content (Google Drive via MCP by Grade & Subject folder, with intelligent AI fallback)
    lesson = request.lessonContent
    if not lesson or not str(lesson).strip():
        try:
            file_id = search_pdf(
                request.subject,
                request.topic,
                grade=grade
            )
            lesson = read_google_drive(file_id)
            log.info(f"Retrieved lesson content from Google Drive (file_id: {file_id}, length: {len(lesson)} chars)")
        except Exception as e:
            log.info(f"Drive search note: {e}. Synthesizing lesson content via AI fallback for {grade} {request.subject} - {request.topic} ({difficulty}).")
            lesson = ask_llm(
                f"Provide comprehensive, accurate educational lesson content for {grade} school students on subject '{request.subject}', topic '{request.topic}'. "
                f"The content depth, vocabulary, and concepts must match a {difficulty} difficulty level for {grade} students. "
                f"Include main concepts, definitions, key facts, and clear explanations suitable for generating test activities."
            )

    # 3. Execute 4-Agent Pipeline
    questions = workflow.run(
        lesson=lesson,
        activity_type=request.activityType,
        number_of_questions=request.numberOfQuestions,
        grade_level=grade,
        difficulty_level=difficulty,
        subject=request.subject,
        topic=request.topic
    )

    for q in questions:
        if isinstance(q, dict) and "type" not in q:
            q["type"] = request.activityType

    response = ActivityResponse(
        status="SUCCESS",
        activityType=request.activityType,
        questions=questions
    )

    # 4. Store in Redis Cache (24-hour TTL)
    if redis_client:
        try:
            redis_client.setex(cache_key, 86400, response.model_dump_json())
            log.info(f"Cached activity to Redis with key: {cache_key}")
        except Exception as e:
            log.warning(f"Redis cache write error: {e}")

    return response


@app.post("/evaluate-answer")
def evaluate_answer(request: EvaluationRequest):

    result = workflow.evaluate(
        request.student_answer,
        request.correct_answer
    )

    return EvaluationResponse(
        score=result.score,
        feedback=result.feedback,
        correct_answer=request.correct_answer
    )


@app.post("/upload-pdf")
async def upload_pdf(
    file: UploadFile = File(...),
    subject: str = Form(...),
    grade: str = Form(...)
):
    """
    Uploads a course PDF to Google Drive organized inside the folder for the given Grade and Subject.
    Supported grades: Grade 3, Grade 4, Grade 5.
    Supported subjects: Mathematics, Environmental Studies, ICT.
    """
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Invalid file type. Only PDF files (.pdf) are allowed."
        )

    try:
        content = await file.read()
        if not content:
            raise HTTPException(status_code=400, detail="Uploaded file is empty.")

        max_size = 50 * 1024 * 1024  # 50MB
        if len(content) > max_size:
            raise HTTPException(status_code=400, detail="File size exceeds maximum limit of 50MB.")

        log.info(f"Uploading PDF '{file.filename}' for subject '{subject}', grade '{grade}'")
        upload_result = upload_pdf_to_google_drive(
            file_content=content,
            filename=file.filename,
            subject=subject,
            grade=grade
        )

        return upload_result
    except HTTPException:
        raise
    except Exception as e:
        log.error(f"Error handling PDF upload: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to process PDF upload: {str(e)}")


@app.get("/drive-folders")
def get_drive_folders():
    """Returns available supported subjects and grades with Google Drive folder mapping."""
    return {
        "supportedGrades": ["Grade 3", "Grade 4", "Grade 5"],
        "supportedSubjects": ["Mathematics", "Environmental Studies", "ICT"],
        "folderStructure": KNOWN_FOLDERS
    }


