from database.connection import init_connection
import hashlib
import secrets
import string

def get_user_by_username(username):
    '''Fetch account from database using username'''
    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT user_id, username, passkey, role_id
            FROM dbo.users
            WHERE username = ?
            """,
            (username,)
        )

        user = cursor.fetchone()

        if user:
            return {
                "user_id": user[0],
                "username": user[1],
                "passkey": user[2],
                "role_id": user[3],
            }

        return None

    finally:
        cursor.close()
        conn.close()

def get_list_users():
    '''Return a list of all existing usernames'''
    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT username FROM dbo.users
            """
        )

        usernames = cursor.fetchall()

        return [user[0] for user in usernames]

    finally:
        cursor.close()
        conn.close()


def hash_password(password):
    """
    Hash password using PBKDF2-HMAC-SHA256.

    Format:
    algorithm$iterations$salt$hash
    """

    iterations = 600_000

    salt = secrets.token_hex(16)

    password_hash = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    ).hex()

    return f"pbkdf2_sha256${iterations}${salt}${password_hash}"


def verify_password(password, stored_hash):
    """Verify a password against its stored hash."""

    try:
        algorithm, iterations, salt, expected_hash = (
            stored_hash.split("$")
        )

        if algorithm != "pbkdf2_sha256":
            return False

        actual_hash = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            int(iterations),
        ).hex()

        return secrets.compare_digest(
            actual_hash,
            expected_hash,
        )

    except (ValueError, AttributeError):
        return False



def generate_referral_code(length=8):
    """Generate a random uppercase referral code."""

    characters = string.ascii_uppercase + string.digits

    return "".join(
        secrets.choice(characters)
        for _ in range(length)
    )



def get_leaderboard_scores():
    """
    Retrieve the top 6 personal best scores from dbo.balloon_score
    and dbo.bubble_results.
    """
    conn = init_connection()
    cursor = None

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT TOP 6
                username,
                MAX(score) AS best_score
            FROM dbo.balloon_score
            WHERE score > 0
            GROUP BY username
            ORDER BY best_score DESC
            """
        )
        balloon_rows = cursor.fetchall()

        cursor.execute(
            """
            SELECT TOP 6
                username,
                MAX(score) AS best_score
            FROM dbo.bubble_results
            WHERE score > 0
            GROUP BY username
            ORDER BY best_score DESC
            """
        )
        bubble_rows = cursor.fetchall()

        return {
            "balloon": [
                {"username": row[0], "score": int(row[1])}
                for row in balloon_rows
            ],
            "bubble": [
                {"username": row[0], "score": int(row[1])}
                for row in bubble_rows
            ],
        }

    finally:
        if cursor:
            cursor.close()
        conn.close()



def create_account(username, password, role_id, full_name, referral_code=None):
    """
    Create a patient profile, initialize their ROM record, and update the database
    """
    conn = None
    cursor = None

    try:
        # Opens a connection
        conn = init_connection()
        cursor = conn.cursor()

        # Check username availability
        cursor.execute(
            """
            SELECT user_id
            FROM dbo.users
            WHERE username = ?
            """,
            (username,),
        )

        existing_user = cursor.fetchone()

        if existing_user:
            raise ValueError(
                "This username is already taken. Please select a different username."
            )

        # Validate patient referral code, if it is given, whether it matches any of the physiotherapists'
        if referral_code is not None:
            cursor.execute(
                """
                SELECT therapist_id
                FROM dbo.therapists
                WHERE referral_code = ?
                """,
                (referral_code,),
            )

            therapist = cursor.fetchone()

            if not therapist:
                raise ValueError(
                    "Invalid therapist referral code. Please refer to your physician."
                )

        # Hash password
        password_hash = hash_password(password)

        # Insert into users table
        cursor.execute(
            """
            INSERT INTO dbo.users (
                username,
                passkey,
                role_id
            )
            OUTPUT INSERTED.user_id
            VALUES (?, ?, ?)
            """,
            (
                username,
                password_hash,
                role_id,
            ),
        )

        user_id = cursor.fetchone()[0]

        # Insert into corresponding patients table and capture patient_id
        cursor.execute(
            """
            INSERT INTO dbo.patients (
                user_id,
                referral_code,
                full_name
            )
            OUTPUT INSERTED.patient_id
            VALUES (?, ?, ?)
            """,
            (
                user_id,
                referral_code,
                full_name,
            ),
        )

        patient_id = cursor.fetchone()[0]

        # Initialize a row in dbo.rom with only patient_id (all other columns default to NULL)
        cursor.execute(
            """
            INSERT INTO dbo.rom (patient_id)
            VALUES (?)
            """,
            (patient_id,),
        )

        # Commit transaction
        conn.commit()

        return user_id

    except Exception:
        if conn:
            conn.rollback()
        raise

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()