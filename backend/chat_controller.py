import logging

from query_processor import QueryProcessor
from document_retriever import DocumentRetriever
from result_ranker import ResultRanker
from response_builder import ResponseBuilder


logger = logging.getLogger(__name__)

EMPTY_QUESTION_MESSAGE = "Please enter a question."
UNCLEAR_QUESTION_MESSAGE = "Please enter a meaningful question."
NO_ANSWER_MESSAGE = (
    "I couldn't find that in the student information. "
    "Try rephrasing your question."
)

# Default replies live here in code, so no database is needed for them.
SUGGESTIONS = (
    "You can ask me about:\n"
    "- Attendance rules and your attendance\n"
    "- Fees and tuition\n"
    "- Library and hostel rules\n"
    "- Exam notices and exam rules\n"
    "- Scholarships, courses and the academic calendar"
)

GREETING_MESSAGE = (
    "Hello! I'm your Student AI assistant.\n\n" + SUGGESTIONS
)
THANKS_MESSAGE = "You're welcome! Ask me anything else about your college."
BYE_MESSAGE = "Goodbye! Come back whenever you have a question."
HELP_MESSAGE = SUGGESTIONS
FALLBACK_MESSAGE = (
    "Sorry, I couldn't find an answer to that in the student information.\n\n"
    + SUGGESTIONS
)

GREETINGS = {"hi", "hii", "hiii", "hello", "hey", "heyy", "hola", "namaste",
             "good morning", "good afternoon", "good evening", "yo", "sup"}
THANKS = {"thanks", "thank you", "thankyou", "thx", "ty"}
BYES = {"bye", "goodbye", "see you", "cya", "good night"}
HELPS = {"help", "menu", "options", "what can you do", "who are you"}


class ChatController:
    """Runs a question through the pipeline and returns the API's response shape.

    ask() always returns:
        {
            "answer": "<non-empty text>",
            "sources": [{"category": str, "title": str, "source": str}, ...]
        }

    It raises RuntimeError only when the database cannot be searched, which
    the API turns into a 503 message for the dashboard.
    """

    def __init__(self):
        self.query_processor = QueryProcessor()
        self.document_retriever = DocumentRetriever()
        self.result_ranker = ResultRanker(top_k=5)
        self.response_builder = ResponseBuilder()

    def ask(self, question, user_email=None):
        if not question or not question.strip():
            return self._reply(EMPTY_QUESTION_MESSAGE)

        small_talk = self._small_talk(question)
        if small_talk:
            return self._reply(small_talk)

        processed_query = self.query_processor.preprocess(question)

        if not processed_query:
            return self._reply(UNCLEAR_QUESTION_MESSAGE)

        # Only the database search is treated as "database unavailable".
        # A bug in ranking or formatting should surface as a normal error.
        try:
            student_id = self._student_id_for(user_email)
            results = self.document_retriever.search(
                processed_query, student_id=student_id
            )
        except Exception as error:
            logger.exception("Searching the student database failed")
            raise RuntimeError("The chatbot database is unavailable.") from error

        top_results = self.result_ranker.get_top_k(results)

        if not top_results:
            return self._reply(FALLBACK_MESSAGE)

        response = self.response_builder.format(top_results)
        return self._normalize(response)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _small_talk(question):
        text = " ".join(
            "".join(c if c.isalnum() or c.isspace() else " " for c in question.lower()).split()
        )
        if text in GREETINGS:
            return GREETING_MESSAGE
        if text in THANKS:
            return THANKS_MESSAGE
        if text in BYES:
            return BYE_MESSAGE
        if text in HELPS:
            return HELP_MESSAGE
        return None

    def _student_id_for(self, user_email):
        """Look up the student linked to this login. Never fatal."""
        if not user_email:
            return None
        try:
            student = self.document_retriever.get_student_by_email(user_email)
        except Exception:
            logger.exception("Could not look up the student for this user")
            return None
        return student["student_id"] if student else None

    @staticmethod
    def _reply(answer, sources=None):
        return {"answer": answer, "sources": sources or []}

    @staticmethod
    def _text(value):
        return "" if value is None else str(value).strip()

    @staticmethod
    def _read(item, name):
        if isinstance(item, dict):
            return item.get(name)
        return getattr(item, name, None)

    @classmethod
    def _normalize(cls, response):
        """Turn whatever ResponseBuilder returns into {"answer", "sources"}."""
        if isinstance(response, str):
            answer, sources = response, None
        else:
            answer = cls._read(response, "answer")
            sources = cls._read(response, "sources")

        answer = cls._text(answer) or NO_ANSWER_MESSAGE
        return cls._reply(answer, cls._normalize_sources(sources))

    @classmethod
    def _normalize_sources(cls, sources):
        if not isinstance(sources, (list, tuple)):
            return []

        normalized = []
        for item in sources:
            if item is None:
                continue
            if isinstance(item, str):
                normalized.append({"category": "", "title": item.strip(), "source": ""})
                continue
            normalized.append(
                {
                    "category": cls._text(cls._read(item, "category")),
                    "title": cls._text(cls._read(item, "title")),
                    "source": cls._text(cls._read(item, "source")),
                }
            )
        return normalized