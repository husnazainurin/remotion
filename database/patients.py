from database.connection import init_connection

def get_patient_info(user_id):
    """Get the assigned physiotherapist for current patient."""

    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT t.therapist_id, t.full_name, t.referral_code, p.full_name, p.rom
            FROM patients AS p
            LEFT JOIN therapists AS t
                ON p.referral_code = t.referral_code
            WHERE p.user_id = ?
            """,
            (user_id,)
        )

        patient = cursor.fetchone()

        if patient:
            return {
                "therapist_id": patient[0],
                "therapist_name": patient[1],
                "referral_code": patient[2],
                "patient_name": patient[3],
                "rom" : patient[4] if not None else 0.0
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



