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
        return rom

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


