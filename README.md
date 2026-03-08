# Automação de Solicitações Operacionais

Solução completa em Python para processar solicitações operacionais a partir de um arquivo CSV: validação, classificação, envio para API, controle de duplicidade, logs e painel web interativo.

---

## Estrutura do Projeto

```
VAGA ANALISTA/
├── main.py            # Orquestrador principal do processamento
├── validator.py       # Regras de validação de dados
├── classifier.py      # Regras de classificação de fila e prioridade
├── database.py        # Persistência com SQLite
├── dashboard.py       # Painel web + Mock API embutida (Flask)
├── solicitacoes.csv   # Arquivo de entrada
├── n8n_workflow.json  # Workflow n8n importável
├── requirements.txt   # Dependências do projeto
├── processamento.db   # Banco de dados gerado automaticamente
└── automacao.log      # Log gerado automaticamente na execução
```

---

## Pré-requisitos

- Python 3.8+
- Pip

---

## Como voce pode instalar

```bash
pip install -r requirements.txt
```

---

## Como Rodar o projeto

### Opção A — Modo Visual

Execute apenas um comando:

```bash
python dashboard.py
```

Acesse no navegador: **http://localhost:8080**

O painel permite:
- Visualizar todas as linhas do CSV
- Executar a automação com um clique
- Ver o resultado de cada solicitação (sucesso/erro) em tempo real
- Ler os logs coloridos da última execução
- Limpar o banco para reprocessar tudo do zero

> O endpoint de API Mock (`/solicitacao`) já está embutido no `dashboard.py`, não é necessário rodar nenhum servidor separado.

### Opção B — Modo Terminal (headless)

```bash

python dashboard.py

python main.py
```

---

## Regras de Negócio Implementadas

### Validação

| Regra | Descrição |
| Campos obrigatórios | `id`, `cliente`, `tipo`, `descrição`, `created_at` |
| Formato de e-mail | Validado com regex (`usuario@dominio.ext`) |
| Telefone | Mínimo 10 dígitos numéricos |
| Incidente sem contato | `tipo = incidente` exige `email` ou `telefone` preenchido |
| Data inválida | `created_at` deve ser interpretável como data/hora |

### Classificação

| tipo | queue | prioridade padrão (se vazia) |
|---|---|---|
| incidente | N1-INCIDENTES | alta |
| suporte | N1-SUPORTE | baixa |
| financeiro | BACKOFFICE-FIN | media |
| melhoria | PRODUTO | baixa |

Se `prioridade` vier preenchida no CSV, ela é usada diretamente normalizada para minúsculas.

---

## Payload Enviado à API

```json
{
  "id": "1",
  "cliente": "João Silva",
  "tipo": "incidente",
  "queue": "N1-INCIDENTES",
  "priority_final": "alta",
  "descricao": "Erro ao acessar o sistema",
  "contato": {
    "email": "joao@email.com",
    "telefone": "11999999999"
  },
  "created_at": "2023-10-27 10:00:00"
}
```

---

## Controle de Duplicidade

Cada solicitação processada é registrada no SQLite (`processamento.db`). Se o mesmo `id` já tiver sido processado com `status = sucesso`, ele é automaticamente ignorado em execuções subsequentes. O registro contém:

| Campo | Descrição |
|---|---|
| `id` | Identificador da solicitação |
| `status` | `sucesso` ou `erro` |
| `tentativas` | Número de vezes que foi processado |
| `ultimo_erro` | Motivo da falha (quando houver) |
| `timestamp_processamento` | Data/hora do último processamento |

---

## Evidência de Execução

Saída no console ao executar `main.py` com o arquivo `solicitacoes.csv` de exemplo:

```
2026-03-05 14:55:28 - INFO  - Iniciando automação de solicitações...
2026-03-05 14:55:30 - INFO  - ID 1 submetido com sucesso! Fila: N1-INCIDENTES, Prioridade: alta
2026-03-05 14:55:30 - ERROR - ID 2 inválido. Motivos: Telefone deve ter pelo menos 10 dígitos
2026-03-05 14:55:32 - INFO  - ID 3 submetido com sucesso! Fila: BACKOFFICE-FIN, Prioridade: media
2026-03-05 14:55:32 - ERROR - ID 4 inválido. Motivos: Telefone deve ter pelo menos 10 dígitos
### Dashboard Visual
![Dashboard de Automação](evidencia_dashboard.png)

### Execução via Terminal
![Terminal de Automação](evidencia_terminal.png)

Os logs detalhados também são salvos no arquivo `automacao.log`.

---

## Decisões Técnicas

### Por que modularizar em arquivos separados?
Cada arquivo tem uma responsabilidade única (`validator.py`, `classifier.py`, `database.py`). Isso facilita testes isolados, manutenção e extensão sem risco de quebrar outras partes.

### Por que SQLite?
Não exige servidor externo. É leve, confiável e suficiente para o volume de dados deste desafio. A tabela `processamento` garante idempotência: o mesmo ID nunca é enviado duas vezes com sucesso.

### Por que Flask para o dashboard e a Mock API?
Permite unificar em um único processo o painel de visualização e o simulador de API, eliminando a necessidade de gerenciar dois servidores. Qualquer endpoint `/solicitacao` real pode substituir o embutido alterando apenas a variável `api_url` em `main.py`.

### Tratamento de erros de rede
O bloco `try-except` em torno do `requests.post` garante que uma falha de conexão com a API não interrompa o processamento das demais linhas. O registro é salvo como `erro` no banco para controle.

---

## Integração com n8n (Opcional)

O `n8n_workflow.json` é um workflow pronto para importar no n8n. Ele substitui o endpoint embutido do `dashboard.py` por um fluxo visual que **roteia cada solicitação para a equipe responsável** com base no campo `queue`.

### Arquitetura com n8n

```
CSV → main.py → (valida + classifica) → POST → n8n Webhook
                                                     │
                              ┌──────────────────────┤
                              │                      │
                         Switch (queue)              │
                         /    |    \    \             │
                   N1-INC  N1-SUP  FIN  PRODUTO       │
                              │                      │
                     Set (enriquece dados)            │
                              │                      │
                     Respond to Webhook ─────────────┘
                     (pode adicionar: Slack, Email, Jira...)
```

### Como usar

**1. Instalar o n8n localmente:**
```bash
npx n8n

docker run -it --rm -p 5678:5678 n8nio/n8n
```

**2. Importar o workflow:**
- Acesse `http://localhost:5678`
- Menu → `Workflows` → `Import from file`
- Selecione `n8n_workflow.json`
- Ative o workflow (botão toggle no topo)

**3. Apontar a automação para o n8n:**
```bash
$env:N8N_WEBHOOK_URL="http://localhost:5678/webhook/solicitacao"
//?/C:/Users/Usuario/AppData/Local/Python/bin/python.exe main.py

N8N_WEBHOOK_URL=http://localhost:5678/webhook/solicitacao python main.py
```

Se a variável não for definida, a automação usa automaticamente o endpoint embutido no `dashboard.py` (`http://localhost:8080/solicitacao`).

### O que o workflow n8n faz

| Nó | Função |
|---|---|
| **Receber Solicitação** (Webhook) | Escuta POST em `/webhook/solicitacao` |
| **Roteador por Fila** (Switch) | Lê o campo `queue` e distribui para 4 branches |
| **Preparar \*** (Set) | Enriquece o payload com equipe responsável e ação esperada |
| **Responder \*** (Respond to Webhook) | Retorna HTTP 201 com fila, equipe e ação |

### Extensões possíveis no n8n
Após o nó **Preparar**, você pode encadear qualquer integração:
- **Slack** → notificar canal `#incidentes` quando `priority_final = alta`
- **Gmail** → enviar e-mail ao cliente confirmando recebimento
- **Jira / Linear** → criar ticket automaticamente
- **Google Sheets** → registrar log em planilha compartilhada

---

## Melhorias Futuras

- **Retry com backoff exponencial**: retentar o envio automaticamente em caso de falha temporária da API.
- **Testes unitários**: cobrir `validator.py` e `classifier.py` com `pytest` para cada cenário de regra de negócio.
- **Variáveis de ambiente**: usar `.env` para configurar a URL da API e o caminho do banco sem alterar o código.
- **Processamento paralelo**: usar `concurrent.futures` para enviar múltiplas solicitações simultaneamente.
- **Notificação de erros**: alertar por e-mail ou webhook quando o número de falhas ultrapassar um limite.
