import streamlit as st
import pandas as pd
import numpy as np

from database.therapists import get_list_of_patients, get_therapist_id
from auth.permissions import THERAPIST, require_role

# Role authorization
user = require_role([THERAPIST])

if user:

    user = st.session_state["user"]

    # Fetch therapist id
    therapist_id = get_therapist_id(user['user_id'])

    patients = get_list_of_patients(therapist_id)

    st.dataframe(patients)

else:
    st.write('Access denied.')

