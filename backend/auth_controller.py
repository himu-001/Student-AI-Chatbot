from datetime import datetime

import mysql.connector
from mysql.connector import IntegrityError

from database import Database
from auth_utils import hash_password, verify_password, token_fingerprint


class AuthController:
    """Database operations for users and refresh-token sessions."""

    @staticmethod
    def _connection():
        return Database().get_connection()

    def register_user(self, name: str, email: str, password: str) -> dict:
        connection = self._connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                INSERT INTO users (name, email, password_hash)
                VALUES (%s, %s, %s)
                """,
                (name.strip(), email.strip().lower(), hash_password(password)),
            )
            user_id = cursor.lastrowid
            connection.commit()
            return {"id": user_id, "name": name.strip(), "email": email.strip().lower()}
        except IntegrityError as exc:
            connection.rollback()
            raise ValueError("An account with this email already exists.") from exc
        finally:
            cursor.close()
            connection.close()

    def authenticate_user(self, email: str, password: str):
        connection = self._connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, name, email, password_hash FROM users WHERE email = %s",
                (email.strip().lower(),),
            )
            user = cursor.fetchone()
            if not user or not verify_password(password, user["password_hash"]):
                return None
            return {"id": user["id"], "name": user["name"], "email": user["email"]}
        finally:
            cursor.close()
            connection.close()

    def get_user(self, user_id: int):
        connection = self._connection()
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, name, email FROM users WHERE id = %s",
                (user_id,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
            connection.close()

    def save_refresh_token(self, user_id: int, token: str, expires_at: datetime):
        connection = self._connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO refresh_tokens (user_id, token_hash, expires_at)
                VALUES (%s, %s, %s)
                """,
                (user_id, token_fingerprint(token), expires_at),
            )
            connection.commit()
        finally:
            cursor.close()
            connection.close()

    def refresh_token_is_active(self, token: str) -> bool:
        connection = self._connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                SELECT id FROM refresh_tokens
                WHERE token_hash = %s
                  AND revoked_at IS NULL
                  AND expires_at > UTC_TIMESTAMP()
                """,
                (token_fingerprint(token),),
            )
            return cursor.fetchone() is not None
        finally:
            cursor.close()
            connection.close()

    def revoke_refresh_token(self, token: str):
        connection = self._connection()
        cursor = connection.cursor()
        try:
            cursor.execute(
                """
                UPDATE refresh_tokens
                SET revoked_at = UTC_TIMESTAMP()
                WHERE token_hash = %s AND revoked_at IS NULL
                """,
                (token_fingerprint(token),),
            )
            connection.commit()
        finally:
            cursor.close()
            connection.close()
