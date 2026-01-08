# streamlit_app.py
# Toitumisplaani generaator – EST
# Autor: õppe-eesmärgil (mitte meditsiiniline nõuanne)

import io
from dataclasses import dataclass
import math
import pandas as pd
import streamlit as st

# --- Konfiguratsioon ---
st.set_page_config(page_title="Toitumisplaani generaator", page_icon="🥗", layout="wide")

ACTIVITY_FACTORS = {
    "Istuv (vähe liikumist)": 1.2,
    "Kerge (1–3 trenni/nädal)": 1.375,
    "Mõõdukas (3–5 trenni/nädal)": 1.55,
    "Kõrge (6–7 trenni/nädal)": 1.725,
    "Väga kõrge (füüsiline töö / 2x päevas)": 1.9,
}

GOALS = {
    "Kaalulangus": "kaalulangus",
    "Lihaskasv": "lihaskasv",
    "Säilitamine": "säilitamine",
}

@dataclass
class UserData:
    mass_kg: float
    height_cm: float
    age: int
    sex: str  # "M" või "N"
    activity_factor: float
    goal: str
    workouts_per_week: int

# --- Arvutusfunktsioonid ---

def bmr_mifflin(user: UserData) -> float:
    s = 5 if user.sex == "M" else -161
    return 10 * user.mass_kg + 6.25 * user.height_cm - 5 * user.age + s


def tdee(user: UserData) -> float:
    return bmr_mifflin(user) * user.activity_factor


def target_calories(user: UserData, tdee_val: float) -> float:
    if user.goal == "kaalulangus":
        return tdee_val * 0.85  # ~15% defitsiit
    elif user.goal == "lihaskasv":
        return tdee_val * 1.10  # ~10% ülejääk
    else:
        return tdee_val


def macros(user: UserData, calories: float):
    # Valk: 1.8–2.0 g/kg
    if user.goal == "lihaskasv":
        protein_g = 2.0 * user.mass_kg
        fat_frac = 0.30
    elif user.goal == "kaalulangus":
        protein_g = 2.0 * user.mass_kg
        fat_frac = 0.25
    else:
        protein_g = 1.8 * user.mass_kg
        fat_frac = 0.30

    protein_kcal = protein_g * 4
    fat_kcal = calories * fat_frac
    fat_g = fat_kcal / 9
    carbs_kcal = max(calories - protein_kcal - fat_kcal, 0)
    carbs_g = carbs_kcal / 4

    return round(protein_g), round(fat_g), round(carbs_g)


def water_recommendation(user: UserData) -> str:
    base = 30 * user.mass_kg  # ml/päev ligikaudne
    extra = 350 * max(user.workouts_per_week, 0) / 7
    low = int((base + extra) / 1000)
    high = low + 1
    return f"{low}–{high} L päevas"


def plan_dataframe(user: UserData) -> pd.DataFrame:
    bmr = bmr_mifflin(user)
    tdee_val = tdee(user)
    target = target_calories(user, tdee_val)
    p, f, c = macros(user, target)
    w = water_recommendation(user)

    df = pd.DataFrame({
        "Mõõdik": [
            "BMR (puhkeenergiakulu)",
            "TDEE (päevane kulu)",
            "Sihtkaloraaž",
            "Valk (g)",
            "Rasv (g)",
            "Süsivesikud (g)",
            "Veejoomine",
        ],
        "Väärtus": [
            f"{bmr:.0f} kcal",
            f"{tdee_val:.0f} kcal",
            f"{target:.0f} kcal",
            p,
            f,
            c,
            w,
        ],
    })
    return df


def sample_menu(p:int, f:int, c:int) -> pd.DataFrame:
    """Lihtne päevamenüü näidis makrode tabamiseks (õppeotstarbel)."""
    meals = [
        ("Hommik", "Kaerahelbepuder + kreeka jogurt + marjad", 35, 15, 60),
        ("Lõuna", "Riis + kanafilee + köögiviljad + oliiviõli", 45, 20, 80),
        ("Vahepala", "Kohupiim + banaan / täisteraleib juustuga", 25, 10, 40),
        ("Õhtu", "Kartul või tatar + lõhe/tofu + salat", 40, 25, 50),
    ]
    df = pd.DataFrame(meals, columns=["Toidukord", "Näide", "Valk (g)", "Rasv (g)", "Süsivesikud (g)"])
    # Skaalame ligikaudu, kui makrodest ollakse kaugel
    total_p, total_f, total_c = df[["Valk (g)", "Rasv (g)", "Süsivesikud (g)"]].sum()
    scale = 1.0
    try:
        scale = min(p/total_p if total_p else 1, f/total_f if total_f else 1, c/total_c if total_c else 1)
        scale = max(0.7, min(scale, 1.3))
    except Exception:
        scale = 1.0
    for col in ["Valk (g)", "Rasv (g)", "Süsivesikud (g)"]:
        df[col] = (df[col] * scale).round().astype(int)
    return df


# --- UI ---
with st.sidebar:
    st.header("⚙️ Sinu andmed")
    mass = st.number_input("Kehakaal (kg)", min_value=30.0, max_value=300.0, value=75.0, step=0.5)
    height = st.number_input("Pikkus (cm)", min_value=120.0, max_value=230.0, value=175.0, step=0.5)
    age = st.number_input("Vanus (a)", min_value=10, max_value=100, value=20, step=1)
    sex = st.selectbox("Sugu", ["M", "N"], index=0, help="M = mees, N = naine")
    activity_label = st.selectbox("Aktiivsus / eluviis", list(ACTIVITY_FACTORS.keys()), index=2)
    workouts = st.number_input("Treeninguid nädalas", min_value=0, max_value=14, value=3)
    goal_label = st.selectbox("Eesmärk", list(GOALS.keys()), index=0)
    st.caption("NB! Õppeotstarbeline tööriist – individuaalsed vajadused võivad erineda.")

user = UserData(
    mass_kg=float(mass),
    height_cm=float(height),
    age=int(age),
    sex=str(sex),
    activity_factor=ACTIVITY_FACTORS[activity_label],
    goal=GOALS[goal_label],
    workouts_per_week=int(workouts),
)

st.title("🥗 Toitumisplaani generaator")

col1, col2, col3, col4 = st.columns(4)

bmr_val = bmr_mifflin(user)
tdee_val = tdee(user)
cal_target = target_calories(user, tdee_val)
p_g, f_g, c_g = macros(user, cal_target)

col1.metric("BMR", f"{bmr_val:.0f} kcal")
col2.metric("TDEE", f"{tdee_val:.0f} kcal")
col3.metric("Sihtkaloraaž", f"{cal_target:.0f} kcal")
col4.metric("Vesi", water_recommendation(user))

st.subheader("Makrod päevas")
mac_df = pd.DataFrame({
    "Makro": ["Valk", "Rasv", "Süsivesikud"],
    "Kogus (g)": [p_g, f_g, c_g],
})
st.dataframe(mac_df, use_container_width=True)

st.subheader("Näidismenüü (ligikaudne)")
menu_df = sample_menu(p_g, f_g, c_g)
st.dataframe(menu_df, use_container_width=True)

st.divider()

st.subheader("Eksport")
plan_df = plan_dataframe(user)

# CSV eksport
csv_bytes = plan_df.to_csv(index=False).encode("utf-8")
st.download_button(
    "Laadi alla plaan CSV-na",
    data=csv_bytes,
    file_name="toitumisplaan.csv",
    mime="text/csv",
)

# Tekstiraport
report = io.StringIO()
report.write("— Sinu toitumisplaan —\n")
report.write(f"BMR: {bmr_val:.0f} kcal\n")
report.write(f"TDEE: {tdee_val:.0f} kcal\n")
report.write(f"Sihtkaloraaž: {cal_target:.0f} kcal ({goal_label})\n")
report.write(f"Makrod: valk {p_g} g, rasv {f_g} g, süsivesikud {c_g} g\n")
report.write(f"Veejoomine: {water_recommendation(user)}\n\n")
report.write("Nipid:\n")
report.write("- 3–5 toidukorda, 20–40 g valku korra kohta.\n")
report.write("- Kaalu toitu enne küpsetamist; eelista lihtsaid põhitoite.\n")
report.write("- Jälgi kaalu kord nädalas; kohanda kaloraaži ±100–150 kcal, kui 2 nädala jooksul muutust pole.\n")
report.write("- Lihaskasvul tee progressiivset jõutreeningut 2–4x nädalas.\n")

st.download_button(
    "Laadi alla tekstiraport",
    data=report.getvalue().encode("utf-8"),
    file_name="toitumisplaan.txt",
    mime="text/plain",
)

st.divider()

with st.expander("Kuidas seda appi kasutada / arendada?"):
    st.markdown(
        """
        **Kohalik käivitamine**  
        1. Paigalda paketid: `pip install streamlit pandas`  
        2. Salvesta see fail `streamlit_app.py` nimega.  
        3. Käivita: `streamlit run streamlit_app.py`  

        **Ideed täiendamiseks**  
        - Lisa toidupäeviku sisestus ning võrdle päeva makrosid sihtväärtustega.  
        - Salvesta profiilid `st.session_state` või `st.experimental_connection` abil (nt SQLite).  
        - Lisa üksuste vahetus (g ↔️ portsjonid) ja toiduandmebaasi otsing (nt CSV, mitte API).  
        - Lisa treeningkoormuse kalender ning automaatne veesoovituse muutus.  
        - Loo eraldi "Algaja/Edasijõudnu" vaated.  
        """
    )

st.caption("© Õppe-eesmärgil. Ei asenda professionaalset nõu.")
