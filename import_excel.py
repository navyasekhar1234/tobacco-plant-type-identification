import pandas as pd
import mysql.connector
import math

print("✅ import_excel.py NEW VERSION RUNNING")

# ---------- READ EXCEL ----------
df = pd.read_excel("germplasm.xlsx", usecols=[0, 1])

# Rename columns
df.columns = ["accession_code", "accession_name"]

# ---------- CLEAN FUNCTION ----------
def clean_value(val):
    if val is None:
        return None
    if pd.isna(val):
        return None

    val = str(val).strip()

    if val == "" or val.lower() == "nan":
        return None

    return val

# ---------- CLEAN DATA ----------
df = df.dropna(how="all")

df["accession_code"] = df["accession_code"].apply(clean_value)
df["accession_name"] = df["accession_name"].apply(clean_value)

# Remove rows with no accession_code
df = df[df["accession_code"].notna()]

print("✅ Preview after cleaning:")
print(df.head(10))
print("✅ Total rows to insert:", len(df))

# ---------- MYSQL CONNECTION ----------
conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="9959017685",
    database="tobacco_db"
)
cursor = conn.cursor()

# ---------- CREATE TABLE ----------
cursor.execute("""
CREATE TABLE IF NOT EXISTS germplasm (
    id INT AUTO_INCREMENT PRIMARY KEY,
    accession_code VARCHAR(100) UNIQUE,
    accession_name VARCHAR(150)
)
""")

# ---------- INSERT DATA ----------
for i, row in df.iterrows():
    accession_code = clean_value(row["accession_code"])
    accession_name = clean_value(row["accession_name"])

    print(f"ROW {i} => code={repr(accession_code)} ({type(accession_code)}), "
          f"name={repr(accession_name)} ({type(accession_name)})")

    if accession_code is None:
        print(f"SKIPPED ROW {i}")
        continue

    try:
        cursor.execute(
            """
            INSERT IGNORE INTO germplasm (accession_code, accession_name)
            VALUES (%s, %s)
            """,
            (accession_code, accession_name)
        )
    except Exception as e:
        print(f"❌ ERROR AT ROW {i}")
        print("code =", repr(accession_code), type(accession_code))
        print("name =", repr(accession_name), type(accession_name))
        raise

# ---------- COMMIT ----------
conn.commit()
cursor.close()
conn.close()

print("✅ Excel data imported successfully")