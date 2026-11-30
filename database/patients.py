from database.connection import init_connection

def get_therapist(user_id):
    """Get the assigned physiotherapist for current patient."""

    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT t.therapist_id, t.full_name, t.referral_code
            FROM patients AS p
            INNER JOIN therapists AS t
                ON p.referral_code = t.referral_code
            WHERE p.user_id = ?
            """,
            (user_id,)
        )

        therapist = cursor.fetchone()

        if therapist:
            return {
                "therapist_id": therapist[0],
                "full_name": therapist[1],
                "referral_code": therapist[2],
            }
        
        return None


    finally:
        cursor.close()
        conn.close()


def update_patient_referral_code(user_id, referral_code):
    """Link a patient account to a therapist's referral code."""

    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            UPDATE patients
            SET referral_code = ?
            WHERE user_id = ?
            """,
            (referral_code, user_id)
        )

        conn.commit()

        return cursor.rowcount > 0

    finally:
        cursor.close()
        conn.close()



# def register_patient(username, password, referral_code):
#     '''Create new entry in the database from sign up form'''

#     conn = init_connection()

#     try:
#         cursor = conn.cursor()

#         cursor.execute(
#             """
#             INSERT INTO dbo.users (username, passkey, role_id)
#             VALUES (?, ?, ?)
#             """,
#             (username, password, 2)
#         )

#         conn.commit()

#     except Exception:
#         conn.rollback()
#         raise

#     finally:
#         cursor.close()


