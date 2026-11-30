from database.connection import init_connection

def get_therapist_id(user_id):
    '''Fetch the therapist id based on user_id'''

    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT therapist_id
            FROM therapists
            WHERE user_id = ?;
            """, (user_id,)
        )

        id = cursor.fetchone()

        return id

    finally:
        cursor.close()
        conn.close()

def get_referral_list():
    '''Return a list of all existing referral codes.'''

    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT referral_code FROM dbo.therapists
            """
        )

        referral_list = cursor.fetchall()

        return [therapist[0] for therapist in referral_list]

    finally:
        cursor.close()
        conn.close()

def get_list_of_patients(therapist_id):
    '''Fetch the list of patients assigned to a specific therapist.'''

    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT 
                p.patient_id,
                p.full_name,
                u.username
            FROM patients p
            JOIN therapists t ON p.referral_code = t.referral_code
            JOIN users u ON p.user_id = u.user_id
            WHERE t.therapist_id = ?;
            """, (therapist_id)
        )

        patients_list = cursor.fetchall()

        return [patient for patient in patients_list]

    finally:
        cursor.close()
        conn.close()