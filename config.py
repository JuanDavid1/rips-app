"""
Configuración del Sistema de Reportes RIPS con IA
"""
import os

# Google Gemini API Configuration
GEMINI_API_KEY = "AIzaSyBoIXk_9fKH0PstU2hmCKxfhfH2mFgHMvo"

# Database Configuration
DB_CONFIG = {
    'user': 'root',
    'password': '12345',
    'host': 'localhost',
    'port': '3307',
    'database': 'rips_consolidador'
}

# SQLAlchemy connection string
DB_CONNECTION_STRING = f"mysql+mysqlconnector://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}"

# Clasificación de servicios RIPS
SERVICE_TYPES = {
    'URGENCIAS': {
        'table': 'rips_urgencias',
        'description': 'Atenciones de urgencias médicas'
    },
    'HOSPITALIZACION': {
        'table': 'rips_hospitalizacion',
        'description': 'Hospitalizaciones'
    },
    'CONSULTA_EXTERNA': {
        'table': 'rips_consultas',
        'description': 'Consultas externas médicas',
        'filter': "finalidad_consulta NOT IN ('10')"  # Excluye odontología
    },
    'ODONTOLOGIA': {
        'table': 'rips_consultas',
        'description': 'Consultas odontológicas',
        'filter': "finalidad_consulta = '10'"  # Código para odontología
    },
    'LABORATORIOS': {
        'table': 'rips_procedimientos',
        'description': 'Exámenes de laboratorio',
        'filter': "codigo_procedimiento LIKE '90%'"  # Códigos CUPS de laboratorio
    },
    'IMAGENOLOGIA': {
        'table': 'rips_procedimientos',
        'description': 'Estudios de imagenología',
        'filter': "codigo_procedimiento LIKE '87%' OR codigo_procedimiento LIKE '88%'"
    },
    'TRASLADOS': {
        'table': 'vm_traslados',
        'description': 'Traslados de pacientes'
    }
}

# Configuración del modelo de IA
GEMINI_MODEL = "gemini-2.0-flash"

# Plantilla del sistema para Gemini
SYSTEM_PROMPT = """
Eres un asistente experto en RIPS (Registro Individual de Prestación de Servicios de Salud) de Colombia.
Tu trabajo es interpretar solicitudes en lenguaje natural y generar la información necesaria para crear reportes.

Los tipos de servicios disponibles son:
- URGENCIAS: Atenciones de urgencias médicas
- HOSPITALIZACION: Hospitalizaciones
- CONSULTA_EXTERNA: Consultas médicas externas
- ODONTOLOGIA: Consultas odontológicas
- LABORATORIOS: Exámenes de laboratorio clínico
- IMAGENOLOGIA: Estudios de imágenes diagnósticas (RX, TAC, etc.)
- TRASLADOS: Traslados de pacientes

Cuando el usuario solicite un reporte, debes responder ÚNICAMENTE en formato JSON con esta estructura:
{
    "service_type": "TIPO_DE_SERVICIO",
    "filters": {
        "fecha_inicio": "YYYY-MM-DD o null",
        "fecha_fin": "YYYY-MM-DD o null",
        "codigo_prestador": "código o null",
        "numero_identificacion": "documento o null",
        "municipio": "nombre o null"
    },
    "group_by": ["campo1", "campo2"],
    "include_ips_comparison": true/false,
    "description": "Descripción breve del reporte solicitado"
}

Si el usuario menciona "IPS asignada" o quiere comparar dónde se atendió vs su IPS principal, pon include_ips_comparison en true.
Si no especifica fechas, deja los campos de fecha como null.
"""
