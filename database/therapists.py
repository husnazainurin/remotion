# from database.connection import init_connection



# def get_therapist_by_referral_code(referral_code):
#     """Verify if a referral code exists in the Therapist table."""
#     if not referral_code:
#         return None

#     with get_session() as session:
#         result = session.execute(
#             text("""
#                 SELECT referral_code, username AS therapist_name
#                 FROM Therapist
#                 WHERE TRIM(referral_code) = :referral_code
#             """),
#             {"referral_code": referral_code.strip()},
#         )
#         row = result.mappings().first()
#         return dict(row) if row else None