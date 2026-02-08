import requests
import sqlite3
import pandas as pd
from datetime import datetime
import os

DB_PATH = "cambio_dados.db"


class CambioPipeline:

    def __init__(self):
        self._criar_tabela()

    def _criar_tabela(self):
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cotacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    moeda TEXT,
                    valor REAL,
                    data_extracao TIMESTAMP
                )
            """)

    def extract(self):
        print("🔎 Buscando cotação do dólar...")
        url = "https://economia.awesomeapi.com.br/last/USD-BRL"
        response = requests.get(url, timeout=10)
        response.raise_for_status()
        dados = response.json()

        valor = float(dados["USDBRL"]["bid"])
        return {
            "moeda": "USD",
            "valor": valor,
            "data_extracao": datetime.now()
        }

    def load(self, registro):
        print("💾 Salvando no banco de dados...")
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO cotacoes (moeda, valor, data_extracao) VALUES (?, ?, ?)",
                (registro["moeda"], registro["valor"], registro["data_extracao"])
            )

    def gerar_relatorio(self):
        print("📊 Gerando relatório...")
        with sqlite3.connect(DB_PATH) as conn:
            df = pd.read_sql_query(
                "SELECT * FROM cotacoes ORDER BY data_extracao DESC LIMIT 7", conn
            )

        if len(df) > 1:
            variacao = ((df.iloc[0]["valor"] - df.iloc[-1]["valor"]) / df.iloc[-1]["valor"]) * 100
        else:
            variacao = 0

        df.to_csv("relatorio_cambio.csv", index=False)
        print("\n📄 Relatório salvo como relatorio_cambio.csv")
        print(df)
        print(f"\n📈 Variação percentual (últimos registros): {variacao:.2f}%")

    def run(self):
        try:
            dados = self.extract()
            print(f"💵 Cotação atual do dólar: R$ {dados['valor']}")
            self.load(dados)
            self.gerar_relatorio()
            print("\n✅ Pipeline executado com sucesso!")
        except Exception as e:
            print(f"❌ Erro no pipeline: {e}")


if __name__ == "__main__":
    pipeline = CambioPipeline()
    pipeline.run()
