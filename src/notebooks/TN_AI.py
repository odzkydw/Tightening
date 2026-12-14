# Databricks notebook source
# MAGIC %md
# MAGIC # Tightening (ZG) Curve Anomaly Detection
# MAGIC 
# MAGIC Anomaly search over the tightening (ZG) curve data:
# MAGIC - **ENT_TIGHTENING_ZG_VIEW**: Base data, every measurement (angle/torque curves as hex floats)
# MAGIC - **ENT_TIGHTENING_ZG_CLAIMS**: Bad measurements found only later, via field claims
# MAGIC - **ENT_TIGHTENING_ZG_NOK**: Bad measurements already caught by the first-pass filtering
# MAGIC 
# MAGIC NOK and CLAIMS are both genuinely bad measurements, just caught at different times. This notebook
# MAGIC uses cosine-similarity scoring against known CLAIMS curves to detect anomalies in unreviewed data.

# COMMAND ----------

import numpy as np
import pandas as pd
import torch
from datetime import datetime

# COMMAND ----------

# Configuration
VIEW_TABLE = "snowflake_DB_TL_MFG_S.TL_MFG.ENT_TIGHTENING_ZG_VIEW"
NOK_TABLE = "snowflake_DB_TL_MFG_S.TL_MFG.ENT_TIGHTENING_ZG_NOK"
CLAIMS_TABLE = "snowflake_DB_TL_MFG_S.TL_MFG.ENT_TIGHTENING_ZG_CLAIMS"

CURVE_LEN = 128
SIMILARITY_THRESHOLD = 0.9  # cosine similarity to the nearest CLAIMS curve

CURVE_COLUMNS = """
    UNITID, PROGRAMID, UNITPROGRAMORIGINALPLANTID, RESULTID, RESULTDATETIME, UNITNAME, PROGRAMNAME,
    CAST(FINALANGLE AS DOUBLE) AS FINALANGLE, CAST(FINALTORQUE AS DOUBLE) AS FINALTORQUE,
    GRAPHANGLEHEX, GRAPHTORQUEHEX
"""
CURVE_COLUMNS_QUALIFIED = """
    v.UNITID, v.PROGRAMID, v.UNITPROGRAMORIGINALPLANTID, v.RESULTID, v.RESULTDATETIME, v.UNITNAME, v.PROGRAMNAME,
    CAST(v.FINALANGLE AS DOUBLE) AS FINALANGLE, CAST(v.FINALTORQUE AS DOUBLE) AS FINALTORQUE,
    v.GRAPHANGLEHEX, v.GRAPHTORQUEHEX
"""

# COMMAND ----------

def decode_curve(hex_str):
    """
    Hex string of concatenated 8-char groups -> little-endian float32 samples.
    
    Some sensor records carry NaN/Inf bit patterns (error codes); left as-is they poison the
    dataset-wide mean/std used for normalization and the whole model trains to NaN.
    """
    if not hex_str or len(hex_str) < 8:
        return np.zeros(1, dtype=np.float32)
    n = len(hex_str) // 8
    arr = np.frombuffer(bytes.fromhex(hex_str[: n * 8]), dtype="<f4")
    return np.nan_to_num(arr, nan=0.0, posinf=0.0, neginf=0.0)


def resample(curve, length=CURVE_LEN):
    """Linearly resample a 1D curve to a fixed length so curves of different durations compare."""
    if len(curve) < 2:
        return np.zeros(length, dtype=np.float32)
    x_old = np.linspace(0.0, 1.0, num=len(curve))
    x_new = np.linspace(0.0, 1.0, num=length)
    return np.interp(x_new, x_old, curve).astype(np.float32)


def build_features(angle_hex, torque_hex):
    """Pair of hex curves -> (2, CURVE_LEN) array: resampled angle + torque channels."""
    return np.stack([resample(decode_curve(angle_hex)), resample(decode_curve(torque_hex))])


def load_table(table):
    return spark.sql(f"SELECT {CURVE_COLUMNS} FROM {table}").toPandas()


def curves_to_tensor(df):
    return np.stack(
        [build_features(r.GRAPHANGLEHEX, r.GRAPHTORQUEHEX) for r in df.itertuples()]
    )


def to_unit_vectors(curves, mean, std):
    """Decoded curves -> flattened, standardized, L2-normalized vectors (rows = unit cosine vectors)."""
    X = (curves - mean) / std
    X = X.reshape(len(X), -1)
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return X / norms

# COMMAND ----------

print("=" * 80)
print(f"Betoltes: CLAIMS referenciatabla (ismert, csak utolag azonositott hibas meresek)...")
print(f"Started: {datetime.now().isoformat()}")
print("=" * 80)

claims_df = load_table(CLAIMS_TABLE)
print(f"✓ CLAIMS: {len(claims_df)} sor")

# COMMAND ----------

print("Referenciagorbek dekodolasa es normalizalasa...")
claims_curves = curves_to_tensor(claims_df).astype(np.float32)
mean = claims_curves.mean(axis=(0, 2), keepdims=True)
std = claims_curves.std(axis=(0, 2), keepdims=True) + 1e-6
claims_vectors = to_unit_vectors(claims_curves, mean, std)

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"✓ Hasonlosag-szamitas eszkoze: {device}")
claims_t = torch.tensor(claims_vectors, device=device)

# COMMAND ----------

print("\nJeloltek keresese a VIEW tablaban (unitid+programid nem szerepel NOK-ban/CLAIMS-ban)...")
candidates = spark.sql(
    f"""
    SELECT {CURVE_COLUMNS_QUALIFIED}
    FROM {VIEW_TABLE} v
    LEFT ANTI JOIN (
        SELECT DISTINCT UNITPROGRAMORIGINALPLANTID FROM {NOK_TABLE}
        UNION
        SELECT DISTINCT UNITPROGRAMORIGINALPLANTID FROM {CLAIMS_TABLE}
    ) known
    ON v.UNITPROGRAMORIGINALPLANTID = known.UNITPROGRAMORIGINALPLANTID
    """
).toPandas()

print(f"✓ {len(candidates)} jelolt sor (olyan unit+program+uzem csoportbol, amit a referenciak nem ismernek)")

# COMMAND ----------

if candidates.empty:
    print("⚠ Nincs olyan VIEW-rekord, amelynek UNITPROGRAMORIGINALPLANTID csoportja ne szerepelne a NOK/CLAIMS tablakban.")
    dbutils.notebook.exit("No candidates found")

# COMMAND ----------

print("Jeloltek gorbeinek osszehasonlitasa a CLAIMS referenciakkal (legkozelebbi szomszed, koszinusz-hasonlosag)...")
candidate_curves = curves_to_tensor(candidates).astype(np.float32)
candidate_vectors = to_unit_vectors(candidate_curves, mean, std)
candidate_t = torch.tensor(candidate_vectors, device=device)
similarity = candidate_t @ claims_t.T
max_similarity, nearest_idx = similarity.max(dim=1)

candidates["claims_similarity"] = max_similarity.cpu().numpy()
candidates["nearest_claims_resultid"] = claims_df["RESULTID"].to_numpy()[nearest_idx.cpu().numpy()]
anomalies = candidates[candidates["claims_similarity"] > SIMILARITY_THRESHOLD].sort_values(
    "claims_similarity", ascending=False
)

# COMMAND ----------

print(f"\n{'=' * 80}")
print(f"=== TALALT ANOMALIAK: {len(anomalies)} / {len(candidates)} jelolt ===")
print(f"{'=' * 80}")

cols = [
    "UNITID", "PROGRAMID", "UNITPROGRAMORIGINALPLANTID", "RESULTID", "RESULTDATETIME",
    "UNITNAME", "PROGRAMNAME", "FINALANGLE", "FINALTORQUE",
    "claims_similarity", "nearest_claims_resultid",
]

if len(anomalies) > 0:
    display(anomalies[cols])
    # Save results to Databricks delta table
    anomalies_df = spark.createDataFrame(anomalies[cols])
    anomalies_df.write.format("delta").mode("overwrite").saveAsTable("tightening_anomalies", external=False)
    print(f"\n✓ Anomalies saved to table: tightening_anomalies")
else:
    print("⚠ A jelolt rekordok kozul egyik gorbeje sem eleg hasonlo egyetlen ismert CLAIMS mintazathoz sem.")

print(f"\nCompleted: {datetime.now().isoformat()}")
print("=" * 80)
