from database.connection import init_connection

def get_patient_info(user_id):
    """Get patient information"""

    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT t.therapist_id, t.full_name, t.referral_code, p.full_name, p.patient_id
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
                'patient_id' : patient[4]
            }
        
        return None


    finally:
        cursor.close()
        conn.close()

def get_patient_id(user_id):
    """Get patient ID"""

    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT patient_id
            FROM patients
            WHERE user_id = ?
            """,
            (user_id,)
        )

        patient_id = cursor.fetchone()

        if patient_id:
            return patient_id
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

def get_rom(patient_id):
    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            SELECT * FROM rom
            WHERE patient_id = ?
            """,
            (patient_id,)
        )

        rom = cursor.fetchone()

        return {
            "patient_id": rom[0],

            "thumb_mcp": rom[1],
            "thumb_ip": rom[2],

            "index_mcp": rom[3],
            'index_pip' : rom[4],
            'index_dip' : rom[5],

            "middle_mcp": rom[6],
            'middle_pip' : rom[7],
            'middle_dip' : rom[8],  

            "ring_mcp": rom[9],
            'ring_pip' : rom[10],
            'ring_dip' : rom[11],    

            "pinky_mcp": rom[12],
            'pinky_pip' : rom[13],
            'pinky_dip' : rom[14],   
        }

    finally:
        cursor.close()
        conn.close() 

def update_rom(patient_id, rom_result):
    conn = init_connection()
    cursor = conn.cursor()

    try:
        cursor.execute(
            """
            UPDATE rom
            SET
                thumb_mcp = ?,
                thumb_ip = ?,

                index_mcp = ?,
                index_pip = ?,
                index_dip = ?,

                middle_mcp = ?,
                middle_pip = ?,
                middle_dip = ?,

                ring_mcp = ?,
                ring_pip = ?,
                ring_dip = ?,

                pinky_mcp = ?,
                pinky_pip = ?,
                pinky_dip = ?
            WHERE patient_id = ?
            """,
            (
                rom_result["thumb"]["MCP"], rom_result["thumb"]["IP"],
                rom_result["index"]["MCP"], rom_result["index"]["PIP"], rom_result["index"]["DIP"],
                rom_result["middle"]["MCP"], rom_result["middle"]["PIP"], rom_result["middle"]["DIP"],
                rom_result["ring"]["MCP"], rom_result["ring"]["PIP"], rom_result["ring"]["DIP"],
                rom_result["pinky"]["MCP"], rom_result["pinky"]["PIP"], rom_result["pinky"]["DIP"],
                patient_id,
            )
        )

        conn.commit()
        return cursor.rowcount > 0

    finally:
        cursor.close()
        conn.close()


def add_feedback(patient_id, date, feedback):
    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            UPDATE sessions
            SET feedback = ?
            WHERE patient_id = ? AND date = ?
            """,
            (feedback, patient_id, date),
        )
        conn.commit()
        return cursor.rowcount > 0
    finally:
        cursor.close()
        conn.close()

def get_patient_feedback(patient_id):
    """Fetch all non-empty therapist feedback entries with session date for a patient."""
    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            SELECT date, feedback
            FROM sessions
            WHERE patient_id = ?
              AND feedback IS NOT NULL
              AND LTRIM(RTRIM(feedback)) <> ''
            ORDER BY date DESC
            """,
            (patient_id,),
        )
        rows = cursor.fetchall()
        return [
            {"date": row[0], "feedback": row[1]}
            for row in rows
            if row[1]
        ]
    finally:
        cursor.close()
        conn.close()

        
def save_session(patient_id, exercise_id, hand_side, duration_seconds, date):
    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO sessions (
                patient_id, exercise_id, hand_side,
                duration_seconds, date
            )
            OUTPUT INSERTED.session_id
            VALUES (?, ?, ?, ?, ?)
            """,
            (patient_id, exercise_id, hand_side, duration_seconds, date),
        )

        session_id = cursor.fetchone()[0]
        conn.commit()

        return session_id

    except Exception:
        conn.rollback()
        raise

    finally:
        cursor.close()
        conn.close()

    

def save_opposition(session_id, index_count, middle_count, ring_count, pinky_count, avg_score):

    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO hand_opposition_results (session_id, index_count, middle_count, ring_count, pinky_count, avg_score)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (session_id, index_count, middle_count, ring_count, pinky_count, avg_score),
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def save_flexion(session_id, grip_count):

    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO hand_grip_results (session_id, grip_count)
            VALUES (?, ?)
            """,
            (session_id, grip_count),
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()

def save_balloon_score(username, score):

    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO balloon_score (username, score)
            VALUES (?, ?)
            """,
            (username, score),
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()


def save_bubble_score(username, score):

    conn = init_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO bubble_results (username, score)
            VALUES (?, ?)
            """,
            (username, score),
        )
        conn.commit()
    finally:
        cursor.close()
        conn.close()



