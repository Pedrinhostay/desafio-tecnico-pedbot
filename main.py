import pandas as pd
import requests
import logging
import os
from database import Database
from validator import validate_row
from classifier import classify_request
from datetime import datetime

# URL da API: usa variável de ambiente N8N_WEBHOOK_URL se definida,
# Caso contrário usa o endpoint do mock local (porta 8080).
API_URL = os.getenv("N8N_WEBHOOK_URL", "http://localhost:8080/solicitacao")

# Configuração de Logs
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("automacao.log", encoding='utf-8'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

def clean_value(val):
    if pd.isna(val):
        return None
    return val

class Automation:
    def __init__(self, csv_path="solicitacoes.csv", api_url=None):
        self.csv_path = csv_path
        self.api_url = api_url or API_URL
        self.db = Database()

    def run(self):
        logger.info(f"Iniciando automação de solicitações... [API: {self.api_url}]")
        
        if not os.path.exists(self.csv_path):
            logger.error(f"Arquivo {self.csv_path} não encontrado.")
            return

        df = pd.read_csv(self.csv_path)
        
        for index, row in df.iterrows():
            request_id = row.get('id')
            logger.info(f"--- Processando ID {request_id} (Linha {index + 1}) ---")
            
            # Verificação de duplicidade (mesmo ID já processado com sucesso)
            if self.db.is_processed(request_id):
                logger.info(f"ID {request_id} já processado com sucesso anteriormente. Pulando...")
                continue

            # Validação
            errors = validate_row(row)
            if errors:
                reason = "; ".join(errors)
                logger.error(f"ID {request_id} inválido. Motivos: {reason}")
                
                prev_attempts = self.db.get_attempts(request_id)
                self.db.save_result(request_id, "erro", reason, tentativas=prev_attempts + 1)
                continue

            # Classificação
            queue, priority_final = classify_request(row)
            logger.info(f"Classificado: Fila={queue}, Prioridade={priority_final}")
            
            # Preparação do payload JSON
            payload = {
                "id": str(request_id),
                "cliente": clean_value(row.get('cliente')),
                "tipo": clean_value(row.get('tipo')),
                "queue": queue,
                "priority_final": priority_final,
                "descricao": clean_value(row.get('descricao')),
                "contato": {
                    "email": clean_value(row.get('email')),
                    "telefone": clean_value(row.get('telefone'))
                },
                "created_at": str(row.get('created_at'))
            }

            # Envio para API
            prev_attempts = self.db.get_attempts(request_id)
            current_attempts = prev_attempts + 1

            try:
                response = requests.post(self.api_url, json=payload, timeout=5)
                if response.status_code == 200 or response.status_code == 201:
                    logger.info(f"ID {request_id} submetido com sucesso! Fila: {queue}, Prioridade: {priority_final}")
                    self.db.save_result(request_id, "sucesso", tentativas=current_attempts)
                else:
                    logger.error(f"Falha ao enviar ID {request_id}: {response.text}")
                    self.db.save_result(request_id, "erro", f"API HTTP {response.status_code}", tentativas=current_attempts)
            except Exception as e:
                logger.error(f"Erro de conexão ao processar ID {request_id}: {str(e)}")
                self.db.save_result(request_id, "erro", f"Timeout/Conexão: {str(e)}", tentativas=current_attempts)

        logger.info("Processamento concluído.")

if __name__ == "__main__":
    app = Automation()
    app.run()
