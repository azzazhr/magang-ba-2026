import pandas as pd
import json
import zipfile
import datetime
from src.queries import filter_comments

# Kontrak daftar kolom ekspor yang wajib dipatuhi (21 kolom)
EXPORT_COLUMNS = [
    "comment_id", "post_id", "platform", "source_account", "post_url", "published_at",
    "context_text", "content_format", "content_category", "commented_at", "text_original",
    "split", "data_version", "pred_label", "pred_score", "score_type", "model_version",
    "verified_label", "verify_reason", "reviewer_id", "verified_at"
]


def _latest_prediction_and_verification_data(conn):
    """Ambil satu prediksi dan satu verifikasi terbaru untuk setiap komentar."""
    tables = {
        row[0]
        for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    prediction_columns = (
        {
            row[1]
            for row in conn.execute("PRAGMA table_info(predictions)")
        }
        if "predictions" in tables
        else set()
    )
    verification_columns = (
        {
            row[1]
            for row in conn.execute("PRAGMA table_info(verification_history)")
        }
        if "verification_history" in tables
        else set()
    )

    ctes = []
    joins = []
    selected_columns = ["c.comment_id"]

    if prediction_columns:
        ctes.append("""
            ranked_predictions AS (
                SELECT comment_id, predicted_label, score, score_type, model_version,
                       ROW_NUMBER() OVER (
                           PARTITION BY comment_id
                           ORDER BY predicted_at DESC, prediction_id DESC
                       ) AS rn
                FROM predictions
            )
        """)
        joins.append("""
            LEFT JOIN ranked_predictions p
                ON p.comment_id = c.comment_id AND p.rn = 1
        """)
        selected_columns.extend((
            "p.predicted_label AS pred_label",
            "p.score AS pred_score",
            "p.score_type",
            "p.model_version",
        ))
    else:
        selected_columns.extend(
            "NULL AS " + column
            for column in ("pred_label", "pred_score", "score_type", "model_version")
        )

    if verification_columns:
        label_column = next(
            (column for column in ("new_label", "label") if column in verification_columns),
            None,
        )
        reason_column = next(
            (column for column in ("reason", "verify_reason") if column in verification_columns),
            None,
        )
        verified_label = (
            f"{label_column} AS verified_label" if label_column else "NULL AS verified_label"
        )
        verify_reason = (
            f"{reason_column} AS verify_reason" if reason_column else "NULL AS verify_reason"
        )
        reviewer_id = (
            "reviewer_id" if "reviewer_id" in verification_columns else "NULL AS reviewer_id"
        )
        verified_at = (
            "verified_at" if "verified_at" in verification_columns else "NULL AS verified_at"
        )
        verification_order = [
            f"{column} DESC"
            for column in ("verified_at", "history_id")
            if column in verification_columns
        ] or ["rowid DESC"]
        ctes.append(f"""
            ranked_verifications AS (
                SELECT comment_id, {verified_label}, {verify_reason},
                       {reviewer_id}, {verified_at},
                       ROW_NUMBER() OVER (
                           PARTITION BY comment_id
                           ORDER BY {", ".join(verification_order)}
                       ) AS rn
                FROM verification_history
            )
        """)
        joins.append("""
            LEFT JOIN ranked_verifications v
                ON v.comment_id = c.comment_id AND v.rn = 1
        """)
        selected_columns.extend((
            "v.verified_label",
            "v.verify_reason",
            "v.reviewer_id",
            "v.verified_at",
        ))
    else:
        selected_columns.extend(
            "NULL AS " + column
            for column in (
                "verified_label", "verify_reason", "reviewer_id", "verified_at"
            )
        )

    with_clause = "WITH " + ", ".join(ctes) if ctes else ""
    query = f"""
        {with_clause}
        SELECT {", ".join(selected_columns)}
        FROM comments c
        {" ".join(joins)}
    """
    return pd.read_sql(query, conn)


def export_filtered(conn, filters=None):
    # Mengambil data yang telah difilter dan merapikan kolom sesuai kontrak EXPORT_COLUMNS tanpa PII.
    """Mengekspor hasil penyaringan data ke berkas CSV beserta metadata manifest JSON."""
    df_filtered = filter_comments(conn)

    if df_filtered.empty:
        return pd.DataFrame(columns=EXPORT_COLUMNS)
        
    latest_data = _latest_prediction_and_verification_data(conn)
    df_filtered = df_filtered.drop(
        columns=["model_label", "verified_label"], errors="ignore"
    )
    df_filtered = df_filtered.merge(
        latest_data, on="comment_id", how="left", validate="one_to_one"
    )

    # Terapkan filter tambahan secara aman menggunakan Pandas jika parameter filters tersedia.
    if filters:
        if filters.get("platform") and filters["platform"] != "Semua":
            if "platform" in df_filtered.columns:
                df_filtered = df_filtered[
                    df_filtered["platform"] == filters["platform"]
                ]
        if filters.get("content_category") and filters["content_category"] != "Semua":
            if "content_category" in df_filtered.columns:
                df_filtered = df_filtered[
                    df_filtered["content_category"] == filters["content_category"]
                ]

    # Pastikan tidak ada kolom identitas pengguna (PII) yang ikut terekspor
    pii_cols = ["username", "user_name", "author", "user_id"]
    df_filtered = df_filtered.drop(columns=[c for c in pii_cols if c in df_filtered.columns])
    
    # Reindex kolom agar urutan dan nama selalu konsisten
    out = df_filtered.reindex(columns=EXPORT_COLUMNS)
    
    # Validasi pengaman (Assertion) untuk memastikan keamanan privasi
    assert not any(c in out.columns for c in ["username", "user_name", "author"]), "Pelanggaran privasi: Kolom PII terdeteksi!"
    
    return out

def export_manifest(filters=None, n_rows=0, columns=None):
    """
    Menghasilkan metadata manifest ekspor dalam format JSON.
    """
    if columns is None:
        columns = EXPORT_COLUMNS
        
    manifest = {
        "exported_at": datetime.datetime.now().isoformat(),
        "filters": filters if filters else {},
        "n_rows": n_rows,
        "data_version": "v1",
        "split_manifest": "manifest_v1.csv",
        "model_name": "Random Forest Sentiment Classifier",
        "model_version": "v1.0",
        "score_type": "probability",
        "app_version": "2026-11-12",
        "columns": columns
    }
    return manifest

def create_export_zip(df, manifest, zip_filepath):
    """
    Membungkus DataFrame (sebagai data.csv) dan dictionary manifest (sebagai export_manifest.json) ke dalam arsip ZIP.
    """
    # Buat file CSV string di dalam memory
    csv_data = df.to_csv(index=False)
    manifest_data = json.dumps(manifest, indent=4)
    
    with zipfile.ZipFile(zip_filepath, 'w', zipfile.ZIP_DEFLATED) as zipf:
        zipf.writestr("data.csv", csv_data)
        zipf.writestr("export_manifest.json", manifest_data)
    
    print(f"Arsip ZIP berhasil dibuat di: {zip_filepath}")
