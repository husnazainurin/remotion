from database.connection import init_connection
import pandas as pd

def get_therapist_account(user_id):
    '''Fetch the therapist id based on user_id'''

    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            """
            SELECT *
            FROM therapists
            WHERE user_id = ?;
            """, (user_id,)
        )

        id = cursor.fetchone()

        if id:
            return {
                'therapist_id' : id[0],
                'user_id' : id[1],
                'referral_code': id[2],
                'full_name': id[3]
            }
        return None

    finally:
        cursor.close()
        conn.close()

def get_therapist(referral_code):
    conn = init_connection()
    
    try:
        cursor = conn.cursor()
    
        cursor.execute(
            """
            SELECT *
            FROM therapists
            WHERE referral_code = ? ;
            """, (referral_code,)
        )
    
        id = cursor.fetchall()
    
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


def get_patients_data(referral_code):
    conn = init_connection()

    try:
        cursor = conn.cursor()

        cursor.execute(
            '''
            SELECT 
                p.patient_id,
                p.full_name AS name,
                FORMAT(s.date, 'yyyy-MM-dd HH:mm:ss') AS session_datetime,
                s.hand_side,
                s.duration_seconds,
                e.exercise_name,
                hgr.grip_count,
                fgr.index_count,
                fgr.middle_count,
                fgr.ring_count,
                fgr.pinky_count
            FROM patients p
            -- Link patient to user account for their name
            JOIN users u 
                ON p.user_id = u.user_id
            -- Link patient to sessions (LEFT JOIN ensures patients with 0 sessions still appear)
            LEFT JOIN sessions s 
                ON p.patient_id = s.patient_id
            LEFT JOIN exercises e 
                ON s.exercise_id = e.exercise_id
            -- Link to the first results table (Hand Grip)
            LEFT JOIN hand_grip_results hgr 
                ON s.session_id = hgr.session_id
            -- Link to the second results table (Finger Grip - see note below)
            LEFT JOIN hand_opposition_results fgr 
                ON s.session_id = fgr.session_id
            WHERE p.referral_code = ?
            ORDER BY u.username, s.date DESC;
            ''', (referral_code, )
        )

        pt_list = cursor.fetchall()

        col_name = [column[0] for column in cursor.description]

        df = pd.DataFrame([tuple(row) for row in pt_list], columns=col_name)

        return df


    finally:
        cursor.close()
        conn.close()