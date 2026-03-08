def classify_request(row):
    tipo = str(row.get('tipo', '')).lower()
    prioridade = str(row.get('prioridade', '')).lower().strip()
    
    mapping_queue = {
        'incidente': 'N1-INCIDENTES',
        'suporte': 'N1-SUPORTE',
        'financeiro': 'BACKOFFICE-FIN',
        'melhoria': 'PRODUTO'
    }
    
    queue = mapping_queue.get(tipo, 'OUTROS')
    
    # Priority defaults
    priority_defaults = {
        'incidente': 'alta',
        'financeiro': 'media',
        'suporte': 'baixa',
        'melhoria': 'baixa'
    }
    
    if prioridade:
        priority_final = prioridade
    else:
        priority_final = priority_defaults.get(tipo, 'baixa')
        
    return queue, priority_final
