import re
from datetime import datetime
import math

def is_empty(val):
    if val is None:
        return True
    if isinstance(val, float) and math.isnan(val):
        return True
    return str(val).strip().lower() in ('', 'nan', 'none')

def validate_email(email):
    if is_empty(email):
        return True
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, str(email).strip()) is not None

def validate_phone(phone):
    if is_empty(phone):
        return True
    digits = re.sub(r'\D', '', str(phone))
    return len(digits) >= 10

def parse_date(date_str):
    if is_empty(date_str):
        return None
    
    # Se já for um objeto datetime ou similar (pandas Timestamp)
    if hasattr(date_str, 'strftime'):
        return date_str

    date_str = str(date_str).strip()
    
    # Tenta fromisoformat (Python 3.7+)
    try:
        # Lida com o sufixo Z se presente
        return datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    except (ValueError, TypeError):
        pass

    # Fallback para outros formatos comuns
    for fmt in ('%Y-%m-%d %H:%M:%S', '%d/%m/%Y %H:%M', '%Y-%m-%dT%H:%M:%S', '%Y-%m-%d'):
        try:
            return datetime.strptime(date_str, fmt)
        except (ValueError, TypeError):
            continue
            
    return None

def validate_row(row):
    errors = []
    
    # Campos obrigatórios
    required = ['id', 'cliente', 'tipo', 'descricao', 'created_at']
    for field in required:
        if is_empty(row.get(field)):
            errors.append(f"Campo obrigatório ausente: {field}")

    # Email
    if not validate_email(row.get('email')):
        errors.append("Formato de email inválido")
    
    # Telefone
    if not validate_phone(row.get('telefone')):
        errors.append("Telefone deve ter pelo menos 10 dígitos")
        
    # Regra Incidente
    if str(row.get('tipo', '')).lower() == 'incidente':
        if is_empty(row.get('email')) and is_empty(row.get('telefone')):
            errors.append("Incidente exige email ou telefone")

    # Data
    if not parse_date(row.get('created_at')):
        errors.append("Formato de data inválido")

    return errors
