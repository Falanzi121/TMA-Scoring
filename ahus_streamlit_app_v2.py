
import streamlit as st
import pandas as pd
from datetime import datetime

st.set_page_config(page_title="aHUS / TTP Scoring (v2)", page_icon="🧪", layout="centered")

st.title("🧪 aHUS vs TTP — Scoring Helper (v2)")
st.caption("Separate goals: PLASMIC/French → iTTP likelihood; Wada → aHUS likelihood")

# ------------------ Inputs ------------------
st.header("Patient identifiers (optional)")
colpid1, colpid2 = st.columns(2)
with colpid1:
    patient_name = st.text_input("Patient name / initials", value="")
with colpid2:
    mrn = st.text_input("MRN / study ID", value="")

st.header("Key lab/exclusion results (use 'Unknown' if not available)")
cola, colb = st.columns(2)
with cola:
    adamts13_known = st.selectbox("ADAMTS13 result available?", ["Unknown/Not done", "Available"], index=0)
    adamts13_pct = st.number_input("ADAMTS13 activity (%)", min_value=0.0, max_value=200.0, value=0.0, step=0.5, disabled=(adamts13_known=="Unknown/Not done"))
with colb:
    stec = st.selectbox("STEC result", ["Unknown/Not done","Negative","Positive","Pending"], index=0)

st.divider()

# ------------------ PLASMIC (iTTP risk) ------------------
st.subheader("PLASMIC score — goal: predict severe ADAMTS13 deficiency (iTTP)")
col1, col2 = st.columns(2)
with col1:
    plt_lt_30 = st.checkbox("Platelets < 30 ×10⁹/L", value=False)
    hemolysis = st.checkbox("Hemolysis present (retics↑ OR haptoglobin undetectable OR indirect bili >2 OR schistocytes)", value=False)
    no_cancer = st.checkbox("No active cancer", value=True)
    no_tx = st.checkbox("No solid-organ/stem-cell transplant", value=True)
with col2:
    mcv = st.number_input("MCV (fL)", min_value=0.0, value=88.0, step=0.1)
    inr = st.number_input("INR", min_value=0.0, value=1.1, step=0.1)
    creat = st.number_input("Creatinine (mg/dL)", min_value=0.0, value=1.2, step=0.1)

def compute_plasmic(plt_lt_30, hemolysis, no_cancer, no_tx, mcv, inr, creat):
    s = 0
    s += 1 if plt_lt_30 else 0
    s += 1 if hemolysis else 0
    s += 1 if no_cancer else 0
    s += 1 if no_tx else 0
    s += 1 if mcv < 90 else 0
    s += 1 if inr < 1.5 else 0
    s += 1 if creat < 2.0 else 0
    return s

def plasmic_label(score:int)->str:
    if score >= 6: return "High iTTP risk"
    if score == 5: return "Intermediate iTTP risk"
    return "Low iTTP risk"

# ------------------ French (iTTP risk) ------------------
st.subheader("French iTTP score — goal: additional iTTP prediction")
fr_platelets = st.checkbox("Platelets < 30 ×10⁹/L (1 point)", value=False, key="fr_plt")
fr_creat = st.checkbox("Creatinine < 2.26 mg/dL (1 point)", value=True, key="fr_cr")
fr_neuro = st.checkbox("Neurologic involvement (1 point)", value=False, key="fr_neuro")

def compute_french(fr_platelets, fr_creat, fr_neuro):
    return (1 if fr_platelets else 0) + (1 if fr_creat else 0) + (1 if fr_neuro else 0)

def french_label(score:int)->str:
    return "High iTTP risk" if score >= 2 else "Low/Intermediate iTTP risk"

st.divider()

# ------------------ Wada (aHUS likelihood) ------------------
st.subheader("Wada TMA/aHUS score — goal: aHUS likelihood (independent of ADAMTS13/STEC)")
st.caption("Fill what you have; if ADAMTS13/STEC available, they contribute negative points per original schema.")
st.markdown("**TMA score (a)**")
tma_hb = st.checkbox("Hb < 10 g/dL (+3)", value=False)
tma_plt = st.checkbox("Platelets < 150 ×10⁹/L (+3)", value=True)
tma_renal = st.checkbox("Renal failure (+2)", value=False)
tma_extrarenal = st.checkbox("Extrarenal organ failure(s) (+2)", value=False)

st.markdown("**Positive aHUS score (b)**")
past1 = st.checkbox("Past TMA 1 time (+1)", value=False)
past2 = st.checkbox("Past TMA ≥2 times (+3)", value=False)
fam1 = st.checkbox("Family history: 1 member (+1)", value=False)
fam2 = st.checkbox("Family history: ≥2 members (+3)", value=False)
age63 = st.checkbox("Age at onset <63y (+1)", value=True)
age10 = st.checkbox("Age at onset <10y (+3)", value=False)
trigger = st.checkbox("Trigger present (+1)", value=False)

st.markdown("**Exclusion aHUS score (c) — subtract**")
bloody = st.checkbox("Bloody stool (−3)", value=False)
adam_neg = st.checkbox("ADAMTS13 <10% (−3)", value=False, disabled=(adamts13_known!="Available"))
underlying = st.checkbox("Underlying secondary TMA (−3)", value=False)
ddimer = st.checkbox("D-dimer >20 µg/mL (−3)", value=False)
wbc = st.checkbox("WBC >16,000/mL (−3)", value=False)
st.caption("Note: Leave ADAMTS13/STEC boxes unchecked if not available; score still works.")

def compute_wada(tma_hb, tma_plt, tma_renal, tma_extrarenal,
                 past1,past2,fam1,fam2,age63,age10,trigger,
                 bloody, adam_neg, underlying, ddimer, wbc,
                 stec_state:str):
    a = (3 if tma_hb else 0) + (3 if tma_plt else 0) + (2 if tma_renal else 0) + (2 if tma_extrarenal else 0)
    b = (3 if past2 else (1 if past1 else 0)) + (3 if fam2 else (1 if fam1 else 0)) + (3 if age10 else (1 if age63 else 0)) + (1 if trigger else 0)
    c = 0
    c -= 3 if bloody else 0
    c -= 3 if adam_neg else 0
    c -= 3 if underlying else 0
    c -= 3 if ddimer else 0
    c -= 3 if wbc else 0
    if stec_state == "Positive":
        c -= 2
    total = a + b + c
    return a,b,c,total

def wada_label(total:int)->str:
    if total >= 5: return "Likely aHUS"
    if 3 <= total <= 4: return "Possible aHUS"
    return "Unlikely aHUS"

# ------------------ Compute ------------------
if st.button("Compute all"):
    plasmic = compute_plasmic(plt_lt_30, hemolysis, no_cancer, no_tx, mcv, inr, creat)
    plasmic_r = plasmic_label(plasmic)
    french = compute_french(fr_platelets, fr_creat, fr_neuro)
    french_r = french_label(french)
    a,b,c,total = compute_wada(tma_hb, tma_plt, tma_renal, tma_extrarenal,
                               past1,past2,fam1,fam2,age63,age10,trigger,
                               bloody, adam_neg, underlying, ddimer, wbc, stec)
    wada_r = wada_label(total)

    st.markdown("### Results")
    st.success(f"PLASMIC = {plasmic} → {plasmic_r}")
    st.info(f"French = {french} → {french_r}")
    st.warning(f"Wada: a={a}, b={b}, c={c} → Total = {total} → {wada_r}")

    # ------------------ Final summary (stepwise) ------------------
    st.markdown("### Final summary")
    note_lines = []

    # Overrides only when definitively available
    if adamts13_known == "Available" and adamts13_pct < 10:
        final = "Unlikely aHUS — consistent with iTTP (ADAMTS13 <10%)"
    elif stec == "Positive":
        final = "Unlikely aHUS — consistent with STEC-HUS"
    else:
        # If ADAMTS13 unknown, use PLASMIC/French to warn about possible iTTP
        if adamts13_known == "Unknown/Not done" and (plasmic >= 6 or french >= 2):
            final = "TTP possible — obtain ADAMTS13 urgently. Defer aHUS classification."
            note_lines.append("High iTTP risk by PLASMIC/French while ADAMTS13 is unknown.")
        else:
            # Use Wada to classify aHUS likelihood
            if total >= 5:
                final = "Likely aHUS (by Wada)"
            elif 3 <= total <= 4:
                final = "Less likely / Possible aHUS (by Wada)"
            else:
                final = "Unlikely aHUS (by Wada)"

    st.markdown(f"**{final}**")
    if note_lines:
        for n in note_lines:
            st.caption("• " + n)

    # Export single row CSV
    row = {
        "Timestamp": datetime.now().isoformat(timespec="seconds"),
        "PatientName": patient_name,
        "MRN_or_StudyID": mrn,
        "ADAMTS13_available": adamts13_known,
        "ADAMTS13_percent": adamts13_pct if adamts13_known=="Available" else "",
        "STEC": stec,
        "PLASMIC": plasmic, "PLASMIC_Risk": plasmic_r,
        "French": french, "French_Risk": french_r,
        "Wada_a": a, "Wada_b": b, "Wada_c": c, "Wada_Total": total, "Wada_Label": wada_r,
        "Final_Summary": final
    }
    df = pd.DataFrame([row])
    st.download_button("⬇️ Download this result as CSV", data=df.to_csv(index=False).encode("utf-8"),
                       file_name=f"ahus_scoring_v2_{mrn or 'patient'}.csv", mime="text/csv")

st.divider()
st.caption("PLASMIC/French are for iTTP risk; Wada is for aHUS likelihood. ADAMTS13/STEC override only if available.")
