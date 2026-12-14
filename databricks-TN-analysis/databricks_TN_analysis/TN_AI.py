# Runs on the gpu_cluster job cluster (15.4.x-gpu-ml-scala2.12, Standard_NC4as_T4_v3) — PyTorch
# ships preinstalled. spark is pre-configured when this runs on a Databricks cluster.
#
# Anomaly search over the tightening (ZG) curve data:
#   - ENT_TIGHTENING_ZG_VIEW   base data, every measurement (angle/torque curves as hex floats)
#   - ENT_TIGHTENING_ZG_CLAIMS bad measurements found only later, via field claims
#   - ENT_TIGHTENING_ZG_NOK    bad measurements already caught by the first-pass filtering
#
# NOK and CLAIMS are both genuinely bad measurements, just caught at different times — there is
# no "confirmed good" counter-example set, so this isn't a binary classifier. Instead, each VIEW
# row whose UNITPROGRAMORIGINALPLANTID (unit + original program + plant, one column) never
# appears in NOK or CLAIMS — i.e. a unit/program/plant group nobody has reviewed yet — gets a
# nearest-neighbor cosine-similarity score against the known CLAIMS curves. A high score means
# the candidate's torque/angle curve closely resembles a measurement that was only caught later
# through a claim: the anomaly this script surfaces.
 
import numpy as np
import pandas as pd
import torch
 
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
 
 
def decode_curve(hex_str):
    """Hex string of concatenated 8-char groups -> little-endian float32 samples.
 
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
 
 
def main():
    global spark
    from pyspark.sql import SparkSession

    spark = SparkSession.builder.getOrCreate()

    print("Betoltes: CLAIMS referenciatabla (ismert, csak utolag azonositott hibas meresek)...")
    claims_df = load_table(CLAIMS_TABLE)
    print(f"  CLAIMS: {len(claims_df)} sor")
 
    print("Referenciagorbek dekodolasa es normalizalasa...")
    claims_curves = curves_to_tensor(claims_df).astype(np.float32)
    mean = claims_curves.mean(axis=(0, 2), keepdims=True)
    std = claims_curves.std(axis=(0, 2), keepdims=True) + 1e-6
    claims_vectors = to_unit_vectors(claims_curves, mean, std)
 
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"Hasonlosag-szamitas eszkoze: {device}")
    claims_t = torch.tensor(claims_vectors, device=device)
 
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
 
    print(f"  {len(candidates)} jelolt sor (olyan unit+program+uzem csoportbol, amit a referenciak nem ismernek)")
 
    if candidates.empty:
        print("Nincs olyan VIEW-rekord, amelynek UNITPROGRAMORIGINALPLANTID csoportja ne szerepelne a NOK/CLAIMS tablakban.")
        return
 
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
 
    print(f"\n=== Talalt anomaliak: {len(anomalies)} / {len(candidates)} jelolt ===")
    cols = [
        "UNITID", "PROGRAMID", "UNITPROGRAMORIGINALPLANTID", "RESULTID", "RESULTDATETIME",
        "UNITNAME", "PROGRAMNAME", "FINALANGLE", "FINALTORQUE",
        "claims_similarity", "nearest_claims_resultid",
    ]
    if len(anomalies):
        print(anomalies[cols].to_string(index=False))
    else:
        print("A jelolt rekordok kozul egyik gorbeje sem eleg hasonlo egyetlen ismert CLAIMS mintazathoz sem.")
 
 
if __name__ == "__main__":
    main()
