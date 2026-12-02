
import logging
import threading
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse, Response
from pydantic import BaseModel, Field

from chat_controller import ChatController
from chat_history import ChatHistory
from auth_routes import router as auth_router, get_current_user


logger = logging.getLogger("student_ai.api")

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

FRONTEND_FILES = ("dashboard_front.html", "student-ai-dashboard.html")

MAX_QUESTION_LENGTH = 1000


# --------------------------------------------------------------------------
# Chat controller
# --------------------------------------------------------------------------

_chat_controller = None
_controller_lock = threading.Lock()


def get_chat_controller():
    global _chat_controller

    if _chat_controller is None:
        with _controller_lock:
            if _chat_controller is None:
                try:
                    _chat_controller = ChatController()
                except Exception as error:
                    raise RuntimeError(
                        "Could not start the chat controller."
                    ) from error

    return _chat_controller


_chat_history = ChatHistory()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    try:
        get_chat_controller()
    except RuntimeError:
        logger.exception(
            "Chat controller failed to start. It will retry on the next request."
        )

    yield


# --------------------------------------------------------------------------
# FastAPI application
# --------------------------------------------------------------------------

app = FastAPI(
    title="Student AI Dashboard API",
    lifespan=lifespan
)

# Register authentication routes
app.include_router(auth_router)


# --------------------------------------------------------------------------
# Models
# --------------------------------------------------------------------------

class AskRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=MAX_QUESTION_LENGTH
    )


class Source(BaseModel):
    category: str
    title: str
    source: str


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


# --------------------------------------------------------------------------
# Error handling
# --------------------------------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request,
    exc: RequestValidationError
):
    message = "Please enter a question."

    for error in exc.errors():
        error_type = str(error.get("type", ""))

        if "too_long" in error_type or "max_length" in error_type:
            message = (
                f"Please keep your question under "
                f"{MAX_QUESTION_LENGTH} characters."
            )
            break

    return JSONResponse(
        status_code=422,
        content={"detail": message}
    )


@app.exception_handler(Exception)
async def unexpected_error_handler(
    _request: Request,
    exc: Exception
):
    logger.exception(
        "Unexpected error while handling a request",
        exc_info=exc
    )

    return JSONResponse(
        status_code=500,
        content={
            "detail": "Something went wrong while answering. Please try again."
        },
    )


# --------------------------------------------------------------------------
# Frontend routes
# --------------------------------------------------------------------------

def _find_frontend_file():
    for name in FRONTEND_FILES:
        path = FRONTEND_DIR / name

        if path.is_file():
            return path

    return None


@app.get("/", include_in_schema=False)
def dashboard():
    frontend_file = _find_frontend_file()

    if frontend_file is None:
        raise HTTPException(
            status_code=404,
            detail=f"Dashboard file not found. Put {FRONTEND_FILES[0]} in {FRONTEND_DIR}.",
        )

    return FileResponse(
        frontend_file,
        media_type="text/html",
        headers={"Cache-Control": "no-cache"},
    )


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)


@app.get("/health")
def health_check():
    return {"status": "ok"}


# --------------------------------------------------------------------------
# Protected chatbot route
# --------------------------------------------------------------------------

@app.post("/ask", response_model=AskResponse)
def ask(
    request: AskRequest,
    current_user: dict = Depends(get_current_user)
):
    question = request.question.strip()

    if not question:
        raise HTTPException(
            status_code=422,
            detail="Please enter a question."
        )

    try:
        result = get_chat_controller().ask(
            question,
            user_email=current_user.get("email"),
        )

    except RuntimeError as error:
        logger.exception(
            "The chatbot database could not be used"
        )

        raise HTTPException(
            status_code=503,
            detail="The chatbot database is currently unavailable.",
        ) from error

    # Saving history must never break the answer itself.
    try:
        _chat_history.save(current_user["id"], question, result["answer"])
    except Exception:
        logger.exception("Could not save the chat history")

    return result


@app.get("/history")
def get_history(current_user: dict = Depends(get_current_user)):
    try:
        items = _chat_history.recent(current_user["id"])
    except Exception:
        logger.exception("Could not load the chat history")
        items = []
    return {"items": items}


@app.delete("/history")
def clear_history(current_user: dict = Depends(get_current_user)):
    try:
        _chat_history.clear(current_user["id"])
    except Exception as error:
        logger.exception("Could not clear the chat history")
        raise HTTPException(
            status_code=503,
            detail="Could not clear the history right now.",
        ) from error
    return {"message": "History cleared."}
