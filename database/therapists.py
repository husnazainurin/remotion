from database.connection import init_connection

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