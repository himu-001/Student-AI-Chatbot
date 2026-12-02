import logging

from database import Database

logger = logging.getLogger(__name__)

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS chat_logs (
    id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_chat_logs_user (user_id, id)
)
"""


class ChatHistory:
    """Saves and reads each user's question/answer history."""

    def __init__(self):
        self._table_ready = False

    @staticmethod
    def _connection():
        return Database().get_connection()

    def _ensure_table(self):
        if self._table_ready:
            return
        connection = self._connection()
        cursor = connection.cursor()
        try:
            cursor.execute(CREATE_TABLE_SQL)
            connection.commit()
            self._table_ready = True
        finally:
            cursor.close()
            connection.close()

    def save(self, user_id, question, answer):
        self._ensure_table()
        connection = self._connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "INSERT INTO chat_logs (user_id, question, answer) "
                "VALUES (%s, %s, %s)",
                (user_id, question, answer),
            )
            connection.commit()
        finally:
            cursor.close()
            connection.close()

    def recent(self, user_id, limit=50):
        """Newest `limit` items, returned oldest first."""
        self._ensure_table()
        connection = self._connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT question, answer, created_at FROM chat_logs "
                "WHERE user_id = %s ORDER BY id DESC LIMIT %s",
                (user_id, int(limit)),
            )
            rows = cursor.fetchall()
        finally:
            cursor.close()
            connection.close()

        rows.reverse()
        return [
            {
                "question": row["question"],
                "answer": row["answer"],
                "created_at": row["created_at"].isoformat(),
            }
            for row in rows
        ]

    def clear(self, user_id):
        self._ensure_table()
        connection = self._connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                "DELETE FROM chat_logs WHERE user_id = %s", (user_id,)
            )
            connection.commit()
        finally:
            cursor.close()
            connection.close()
