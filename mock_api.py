from flask import Flask, request, jsonify
import logging

app = Flask(__name__)

# Configuração simples de log para a API mock
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mock_api")

@app.route('/solicitacao', methods=['POST'])
def receive_solicitation():
    data = request.json
    if not data:
        return jsonify({"error": "No data received"}), 400
    
    request_id = data.get('id')
    logger.info(f"API recebeu solicitação: ID {request_id}")
    
    # Simula uma falha ocasional para teste de erro (opcional)
    if str(request_id) == '999':
        return jsonify({"error": "Simulated error"}), 500
        
    return jsonify({"status": "received", "id": request_id}), 201

if __name__ == '__main__':
    logger.info("Iniciando Mock API na porta 5000...")
    app.run(port=5000)
