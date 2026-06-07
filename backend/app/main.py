from datetime import date
from typing import Optional
import os
import psycopg2
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://bcrg:bcrg123@localhost:5436/bcrg_reporting")

app = FastAPI(title="BCRG Regulatory Reporting API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def get_conn():
    return psycopg2.connect(DATABASE_URL)

@app.get("/health")
def health():
    return {"status": "ok", "service": "bcrg-regulatory-reporting-api"}

@app.get("/api/dashboard")
def dashboard():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM submissions")
    total_submissions = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM submissions WHERE status='VALIDE'")
    validated = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM submissions WHERE status='REJETE'")
    rejected = cur.fetchone()[0]
    cur.execute("SELECT COUNT(*) FROM validation_results WHERE is_valid = false")
    errors = cur.fetchone()[0]
    cur.execute("SELECT COALESCE(ROUND(AVG(score_quality), 2), 0) FROM submissions")
    avg_score = cur.fetchone()[0]
    cur.close()
    conn.close()
    return {
        "total_submissions": total_submissions,
        "validated": validated,
        "rejected": rejected,
        "errors": errors,
        "avg_quality_score": float(avg_score),
    }

@app.get("/api/banks")
def list_banks():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, code, name, status, created_at FROM banks ORDER BY name")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "code": r[1], "name": r[2], "status": r[3], "created_at": r[4]} for r in rows]

@app.get("/api/reporting-types")
def list_reporting_types():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT id, code, label, frequency FROM reporting_types ORDER BY label")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"id": r[0], "code": r[1], "label": r[2], "frequency": r[3]} for r in rows]

@app.get("/api/submissions")
def list_submissions(status: Optional[str] = None):
    conn = get_conn()
    cur = conn.cursor()
    query = """
        SELECT s.id, b.code, b.name, rt.label, s.period, s.file_name,
               s.status, s.score_quality, s.submitted_at
        FROM submissions s
        JOIN banks b ON b.id = s.bank_id
        JOIN reporting_types rt ON rt.id = s.reporting_type_id
    """
    params = ()
    if status:
        query += " WHERE s.status = %s"
        params = (status,)
    query += " ORDER BY s.submitted_at DESC"
    cur.execute(query, params)
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "id": r[0],
            "bank_code": r[1],
            "bank_name": r[2],
            "reporting_type": r[3],
            "period": r[4],
            "file_name": r[5],
            "status": r[6],
            "score_quality": float(r[7]),
            "submitted_at": r[8],
        }
        for r in rows
    ]

@app.post("/api/submissions/upload")
async def upload_submission(
    bank_id: int = Form(...),
    reporting_type_id: int = Form(...),
    period: date = Form(...),
    file: UploadFile = File(...),
):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO submissions (bank_id, reporting_type_id, period, file_name, status, score_quality)
        VALUES (%s, %s, %s, %s, 'EN_CONTROLE', 0)
        RETURNING id
    """, (bank_id, reporting_type_id, period, file.filename))
    submission_id = cur.fetchone()[0]
    validation_results = run_fake_validation(file.filename)
    valid_count = sum(1 for r in validation_results if r["is_valid"])
    score = round((valid_count / len(validation_results)) * 100, 2)
    for result in validation_results:
        cur.execute("""
            INSERT INTO validation_results (submission_id, rule_code, severity, message, is_valid)
            VALUES (%s, %s, %s, %s, %s)
        """, (submission_id, result["rule_code"], result["severity"], result["message"], result["is_valid"]))
    final_status = "SOUMIS" if score >= 80 else "ERREUR"
    cur.execute("UPDATE submissions SET score_quality = %s, status = %s WHERE id = %s", (score, final_status, submission_id))
    conn.commit()
    cur.close()
    conn.close()
    return {"submission_id": submission_id, "file_name": file.filename, "score_quality": score, "status": final_status, "validation_results": validation_results}

@app.get("/api/submissions/{submission_id}/validation-results")
def get_validation_results(submission_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        SELECT rule_code, severity, message, is_valid, created_at
        FROM validation_results
        WHERE submission_id = %s
        ORDER BY created_at
    """, (submission_id,))
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [{"rule_code": r[0], "severity": r[1], "message": r[2], "is_valid": r[3], "created_at": r[4]} for r in rows]

@app.post("/api/submissions/{submission_id}/validate")
def validate_submission(submission_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE submissions SET status='VALIDE', validated_at=NOW() WHERE id=%s", (submission_id,))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "Déclaration validée", "submission_id": submission_id}

@app.post("/api/submissions/{submission_id}/reject")
def reject_submission(submission_id: int):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("UPDATE submissions SET status='REJETE' WHERE id=%s", (submission_id,))
    conn.commit()
    cur.close()
    conn.close()
    return {"message": "Déclaration rejetée", "submission_id": submission_id}

def run_fake_validation(file_name: str):
    return [
        {"rule_code": "R001", "severity": "CRITICAL", "message": "Le total actif est égal au total passif.", "is_valid": True},
        {"rule_code": "R002", "severity": "CRITICAL", "message": "Le ratio de liquidité est supérieur au seuil réglementaire.", "is_valid": True},
        {"rule_code": "R003", "severity": "WARNING", "message": "Le ratio de solvabilité est proche du seuil minimal.", "is_valid": False if "risk" in file_name.lower() else True},
        {"rule_code": "R004", "severity": "ERROR", "message": "Tous les champs obligatoires sont renseignés.", "is_valid": True},
        {"rule_code": "R005", "severity": "ERROR", "message": "La période déclarée correspond au mois attendu.", "is_valid": True},
        {"rule_code": "R006", "severity": "CRITICAL", "message": "Aucun montant négatif détecté.", "is_valid": False if "erreur" in file_name.lower() else True},
    ]
