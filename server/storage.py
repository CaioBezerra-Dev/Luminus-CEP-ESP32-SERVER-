import sqlite3
import os
import pandas as pd
from datetime import datetime

DB_FILE = "data/leituras.db"

os.makedirs("data", exist_ok=True)

def _get_connection():
    """Cria conexão com o banco de dados SQLite"""
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS leituras (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            valor REAL NOT NULL,
            timestamp INTEGER NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    return conn

def salvar_leitura(valor, timestamp):
    """Salva uma leitura no banco de dados SQLite"""
    conn = _get_connection()
    try:
        conn.execute(
            "INSERT INTO leituras (valor, timestamp) VALUES (?, ?)",
            (float(valor), int(timestamp))
        )
        conn.commit()
    finally:
        conn.close()

def ler_todas_leituras():
    """Retorna todas as leituras como lista de dicionários"""
    conn = _get_connection()
    try:
        cursor = conn.execute("SELECT valor, timestamp FROM leituras ORDER BY timestamp")
        rows = cursor.fetchall()
        return [{"valor": row[0], "timestamp": row[1]} for row in rows]
    finally:
        conn.close()

def ler_todas_leituras_df():
    """Retorna todas as leituras como DataFrame pandas"""
    conn = _get_connection()
    try:
        df = pd.read_sql_query(
            "SELECT valor, timestamp FROM leituras ORDER BY timestamp",
            conn
        )
        return df if not df.empty else pd.DataFrame(columns=["valor", "timestamp"])
    finally:
        conn.close()

def filtrar_por_periodo(df, start, end):
    """Filtra DataFrame por período de timestamp"""
    if start is not None:
        df = df[df["timestamp"] >= start]
    if end is not None:
        df = df[df["timestamp"] <= end]
    return df


def resetar_leituras():
    """Remove todas as leituras, reiniciando a base de dados."""
    conn = _get_connection()
    try:
        conn.execute("DELETE FROM leituras")
        conn.commit()
    finally:
        conn.close()