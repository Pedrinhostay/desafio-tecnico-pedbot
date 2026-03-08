from flask import Flask, render_template_string, jsonify, request
import sqlite3
import subprocess
import sys
import os
import threading
import requests as req

app = Flask(__name__)

HTML = """
<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>Automação de Solicitações</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: 'Segoe UI', sans-serif; background: #f0f2f5; color: #333; }
  header { background: #1e3a5f; color: white; padding: 20px 40px; }
  header h1 { font-size: 1.5rem; }
  header p { font-size: 0.85rem; opacity: 0.7; margin-top: 4px; }
  .container { max-width: 1200px; margin: 30px auto; padding: 0 20px; }
  .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: 16px; margin-bottom: 30px; }
  .card { background: white; border-radius: 10px; padding: 20px; text-align: center; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
  .card .number { font-size: 2.5rem; font-weight: bold; }
  .card .label { font-size: 0.85rem; color: #777; margin-top: 4px; }
  .card.sucesso .number { color: #27ae60; }
  .card.erro .number { color: #e74c3c; }
  .card.total .number { color: #2980b9; }
  .card.pulou .number { color: #f39c12; }
  .actions { display: flex; gap: 12px; margin-bottom: 20px; flex-wrap: wrap; }
  button { padding: 10px 22px; border: none; border-radius: 8px; cursor: pointer; font-size: 0.95rem; font-weight: 600; transition: opacity 0.2s; }
  button:hover { opacity: 0.85; }
  .btn-run { background: #27ae60; color: white; }
  .btn-clear { background: #e74c3c; color: white; }
  .btn-reload { background: #2980b9; color: white; }
  .status-bar { padding: 10px 16px; border-radius: 8px; margin-bottom: 20px; font-size: 0.9rem; display: none; }
  .status-bar.info { background: #d6eaf8; color: #1a5276; display: block; }
  .status-bar.success { background: #d5f5e3; color: #1d6a3a; display: block; }
  .status-bar.error { background: #fadbd8; color: #922b21; display: block; }
  .section { background: white; border-radius: 10px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); margin-bottom: 24px; }
  .section-header { padding: 16px 20px; border-bottom: 1px solid #eee; font-weight: 700; font-size: 1rem; color: #1e3a5f; }
  table { width: 100%; border-collapse: collapse; font-size: 0.88rem; }
  th { background: #f8f9fa; padding: 10px 14px; text-align: left; font-weight: 600; color: #555; border-bottom: 2px solid #eee; }
  td { padding: 10px 14px; border-bottom: 1px solid #f0f0f0; }
  tr:hover td { background: #f9fbff; }
  .badge { padding: 3px 10px; border-radius: 20px; font-size: 0.78rem; font-weight: 600; }
  .badge.sucesso { background: #d5f5e3; color: #1d6a3a; }
  .badge.erro { background: #fadbd8; color: #922b21; }
  .badge.alto, .badge.alta { background: #fdedec; color: #c0392b; }
  .badge.medio, .badge.media { background: #fef9e7; color: #d4ac0d; }
  .badge.baixo, .badge.baixa { background: #eafaf1; color: #148f45; }
  .log-box { background: #1e1e1e; color: #d4d4d4; padding: 20px; border-radius: 0 0 10px 10px; font-family: 'Courier New', monospace; font-size: 0.82rem; max-height: 300px; overflow-y: auto; white-space: pre-wrap; }
  .log-box .log-info { color: #2ecc71; }
  .log-box .log-error { color: #e74c3c; }
  .log-box .log-warn { color: #f39c12; }
  #spinner { display: none; margin-left: 10px; font-size: 0.9rem; color: #555; }
</style>
</head>
<body>
<header>
  <h1>Painel de Automação — Solicitações Operacionais</h1>
  <p>Validação · Classificação · Envio para API · Controle de Duplicidade</p>
</header>

<div class="container">
  <div class="cards">
    <div class="card total"><div class="number" id="cnt-total">-</div><div class="label">Total no CSV</div></div>
    <div class="card sucesso"><div class="number" id="cnt-sucesso">-</div><div class="label">Enviados com Sucesso</div></div>
    <div class="card erro"><div class="number" id="cnt-erro">-</div><div class="label">Com Erro / Inválidos</div></div>
    <div class="card pulou"><div class="number" id="cnt-dup">-</div><div class="label">Duplicados (pulados)</div></div>
  </div>

  <div class="actions">
    <button class="btn-run" onclick="runAutomation()">▶ Executar Automação</button>
    <button class="btn-clear" onclick="clearDB()">🗑 Limpar Banco (resetar)</button>
    <button class="btn-reload" onclick="loadAll()">↻ Atualizar Dados</button>
    <span id="spinner">⏳ Processando...</span>
  </div>

  <div class="status-bar" id="status-bar"></div>

  <div class="section">
    <div class="section-header">📋 CSV — Solicitações de Entrada</div>
    <table id="csv-table"><thead><tr><th>ID</th><th>Cliente</th><th>Canal</th><th>Tipo</th><th>Prioridade</th><th>Email</th><th>Telefone</th><th>created_at</th></tr></thead><tbody></tbody></table>
  </div>

  <div class="section">
    <div class="section-header">🗄 Banco de Dados — Resultados do Processamento</div>
    <table id="db-table"><thead><tr><th>ID</th><th>Status</th><th>Tentativas</th><th>Último Erro</th><th>Processado Em</th></tr></thead><tbody></tbody></table>
  </div>

  <div class="section">
    <div class="section-header">📜 Log da Última Execução</div>
    <div class="log-box" id="log-box">Clique em "Executar Automação" para ver os logs aqui.</div>
  </div>
</div>

<script>
async function api(url, method='GET', body=null) {
  const opts = { method, headers: {'Content-Type':'application/json'} };
  if (body) opts.body = JSON.stringify(body);
  const r = await fetch(url, opts);
  return r.json();
}

function setStatus(msg, type='info') {
  const bar = document.getElementById('status-bar');
  bar.textContent = msg;
  bar.className = 'status-bar ' + type;
}

async function loadCSV() {
  const data = await api('/api/csv');
  const tbody = document.querySelector('#csv-table tbody');
  tbody.innerHTML = '';
  document.getElementById('cnt-total').textContent = data.length;
  data.forEach(r => {
    tbody.innerHTML += `<tr>
      <td>${r.id}</td><td>${r.cliente||''}</td><td>${r.canal||''}</td>
      <td>${r.tipo||''}</td><td>${r.prioridade||'—'}</td>
      <td>${r.email||'—'}</td><td>${r.telefone||'—'}</td><td>${r.created_at||''}</td>
    </tr>`;
  });
}

async function loadDB() {
  const data = await api('/api/db');
  const tbody = document.querySelector('#db-table tbody');
  tbody.innerHTML = '';
  let sucesso = 0, erro = 0;
  data.forEach(r => {
    const badge = `<span class="badge ${r.status}">${r.status}</span>`;
    tbody.innerHTML += `<tr>
      <td>${r.id}</td><td>${badge}</td><td>${r.tentativas}</td>
      <td>${r.ultimo_erro||'—'}</td><td>${r.timestamp_processamento||''}</td>
    </tr>`;
    if (r.status === 'sucesso') sucesso++; else erro++;
  });
  document.getElementById('cnt-sucesso').textContent = sucesso;
  document.getElementById('cnt-erro').textContent = erro;
}

async function loadDupCount() {
  const data = await api('/api/dup-count');
  document.getElementById('cnt-dup').textContent = data.count;
}

async function loadLog() {
  const data = await api('/api/log');
  const box = document.getElementById('log-box');
  if (!data.log) { box.textContent = 'Nenhum log encontrado.'; return; }
  box.innerHTML = data.log.split('\\n').map(line => {
    if (line.includes('- INFO -')) return `<span class="log-info">${line}</span>`;
    if (line.includes('- ERROR -')) return `<span class="log-error">${line}</span>`;
    if (line.includes('- WARNING -')) return `<span class="log-warn">${line}</span>`;
    return line;
  }).join('\\n');
  box.scrollTop = box.scrollHeight;
}

async function loadAll() {
  await Promise.all([loadCSV(), loadDB(), loadLog(), loadDupCount()]);
}

async function runAutomation() {
  document.getElementById('spinner').style.display = 'inline';
  setStatus('Executando automação...', 'info');
  const result = await api('/api/run', 'POST');
  document.getElementById('spinner').style.display = 'none';
  if (result.success) {
    setStatus('✅ Automação concluída! Dados atualizados abaixo.', 'success');
  } else {
    setStatus('❌ Erro ao executar: ' + result.error, 'error');
  }
  await loadAll();
}

async function clearDB() {
  if (!confirm('Tem certeza? Isso apagará o histórico de processamento, permitindo reprocessar todos os IDs.')) return;
  await api('/api/clear', 'POST');
  setStatus('Banco de dados limpo. Todos os IDs poderão ser reprocessados.', 'info');
  await loadAll();
}

loadAll();
</script>
</body>
</html>
"""

def run_automation():
    python = sys.executable
    result = subprocess.run(
        [python, os.path.join(os.path.dirname(__file__), 'main.py')],
        capture_output=True, text=True, cwd=os.path.dirname(__file__)
    )
    return result.returncode == 0, result.stderr or result.stdout

@app.route('/')
def index():
    return render_template_string(HTML)

@app.route('/api/csv')
def get_csv():
    import pandas as pd
    try:
        df = pd.read_csv('solicitacoes.csv')
        df = df.where(pd.notnull(df), None)
        return jsonify(df.to_dict(orient='records'))
    except Exception as e:
        return jsonify([])

@app.route('/api/db')
def get_db():
    try:
        with sqlite3.connect('processamento.db') as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute("SELECT * FROM processamento ORDER BY timestamp_processamento DESC").fetchall()
            return jsonify([dict(r) for r in rows])
    except Exception:
        return jsonify([])

@app.route('/api/dup-count')
def dup_count():
    try:
        import pandas as pd
        df = pd.read_csv('solicitacoes.csv')
        dup = df[df.duplicated(subset=['id'], keep='first')]
        return jsonify({"count": len(dup)})
    except:
        return jsonify({"count": 0})

@app.route('/api/log')
def get_log():
    try:
        # Tenta ler como utf-8, se falhar tenta latin-1 (comum em Windows)
        try:
            with open('automacao.log', 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open('automacao.log', 'r', encoding='latin-1') as f:
                content = f.read()
        return jsonify({"log": content})
    except FileNotFoundError:
        return jsonify({"log": None})

@app.route('/api/run', methods=['POST'])
def api_run():
    success, output = run_automation()
    return jsonify({"success": success, "output": output})

@app.route('/api/clear', methods=['POST'])
def api_clear():
    try:
        with sqlite3.connect('processamento.db') as conn:
            conn.execute("DELETE FROM processamento")
            conn.commit()
        if os.path.exists('automacao.log'):
            os.remove('automacao.log')
        return jsonify({"success": True})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})

# Solicitacao endpoint (mock API embutida)
@app.route('/solicitacao', methods=['POST'])
def receive_solicitation():
    data = request.json
    if not data:
        return jsonify({"error": "No data received"}), 400
    request_id = data.get('id')
    app.logger.info(f"API recebeu solicitação: ID {request_id}")
    if str(request_id) == '999':
        return jsonify({"error": "Simulated error"}), 500
    return jsonify({"status": "received", "id": request_id}), 201

if __name__ == '__main__':
    print("\n======================================================")
    print("  Painel de Automação disponível em:")
    print("  http://localhost:8080")
    print("======================================================\n")
    app.run(port=8080, debug=False)
