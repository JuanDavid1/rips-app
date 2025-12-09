"""
Motor de IA para interpretación de prompts usando Google Gemini
"""
import json
import google.generativeai as genai
from config import GEMINI_API_KEY, GEMINI_MODEL, SYSTEM_PROMPT, SERVICE_TYPES

# Configurar Gemini
genai.configure(api_key=GEMINI_API_KEY)

class AIEngine:
    def __init__(self):
        self.model = genai.GenerativeModel(
            model_name=GEMINI_MODEL,
            system_instruction=SYSTEM_PROMPT
        )
        self.chat = None
    
    def start_chat(self):
        """Iniciar una nueva sesión de chat"""
        self.chat = self.model.start_chat(history=[])
    
    def interpret_prompt(self, user_prompt: str) -> dict:
        """
        Interpretar el prompt del usuario y extraer parámetros del reporte
        
        Args:
            user_prompt: Solicitud del usuario en lenguaje natural
            
        Returns:
            dict con los parámetros del reporte
        """
        if self.chat is None:
            self.start_chat()
        
        try:
            response = self.chat.send_message(user_prompt)
            response_text = response.text.strip()
            
            # Si la respuesta está vacía, crear un resultado por defecto
            if not response_text:
                # Intentar detectar números de identificación en el prompt
                import re
                numbers = re.findall(r'\b\d{6,12}\b', user_prompt)
                patient_id = numbers[0] if numbers else None
                
                result = {
                    'service_type': 'TODAS' if patient_id else 'CONSULTA_EXTERNA',
                    'filters': {'numero_identificacion': patient_id} if patient_id else {},
                    'include_ips_comparison': True,
                    'description': user_prompt
                }
            else:
                # Limpiar respuesta si viene con markdown
                if response_text.startswith("```json"):
                    response_text = response_text[7:]
                if response_text.startswith("```"):
                    response_text = response_text[3:]
                if response_text.endswith("```"):
                    response_text = response_text[:-3]
                
                try:
                    result = json.loads(response_text.strip())
                except json.JSONDecodeError:
                    # Si falla el parseo, intentar detectar parámetros manualmente
                    import re
                    numbers = re.findall(r'\b\d{6,12}\b', user_prompt)
                    patient_id = numbers[0] if numbers else None
                    
                    result = {
                        'service_type': 'TODAS' if patient_id else 'CONSULTA_EXTERNA',
                        'filters': {'numero_identificacion': patient_id} if patient_id else {},
                        'include_ips_comparison': True,
                        'description': user_prompt
                    }
            
            # Siempre activar comparación de IPS cuando hay un paciente específico
            filters = result.get('filters', {})
            has_patient_id = filters.get('numero_identificacion') is not None and str(filters.get('numero_identificacion', '')).strip() != ''
            
            if has_patient_id:
                result['include_ips_comparison'] = True
            
            # Validar que el tipo de servicio sea válido
            service_type = result.get('service_type')
            filters = result.get('filters', {})
            has_patient_id = filters.get('numero_identificacion') is not None and filters.get('numero_identificacion') != ''
            
            # Si service_type es None o vacío
            if not service_type:
                # Si hay número de identificación, usar TODAS (reporte consolidado del paciente)
                # Si no hay número, usar CONSULTA_EXTERNA como default para reportes generales
                if has_patient_id:
                    service_type = 'TODAS'
                else:
                    service_type = 'CONSULTA_EXTERNA'
                result['service_type'] = service_type
            
            # Si el tipo es TODAS pero NO hay número de identificación, cambiar a CONSULTA_EXTERNA
            if service_type == 'TODAS' and not has_patient_id:
                result['service_type'] = 'CONSULTA_EXTERNA'
                service_type = 'CONSULTA_EXTERNA'
            
            if service_type not in SERVICE_TYPES and service_type != 'TODAS':
                # Intentar mapear servicios similares
                service_mapping = {
                    'CONSULTA': 'CONSULTA_EXTERNA',
                    'CONSULTAS': 'CONSULTA_EXTERNA',
                    'CONSULTA EXTERNA': 'CONSULTA_EXTERNA',
                    'URGENCIA': 'URGENCIAS',
                    'HOSPITAL': 'HOSPITALIZACION',
                    'LAB': 'LABORATORIOS',
                    'LABORATORIO': 'LABORATORIOS',
                    'IMAGEN': 'IMAGENOLOGIA',
                    'RADIOLOGIA': 'IMAGENOLOGIA',
                    'TRASLADO': 'TRASLADOS',
                    'DENTAL': 'ODONTOLOGIA',
                    'ODONTOLOGO': 'ODONTOLOGIA',
                    'GENERAL': 'CONSULTA_EXTERNA',
                    'TODOS': 'CONSULTA_EXTERNA',  # Sin paciente específico, usa consultas
                    'TODO': 'CONSULTA_EXTERNA',
                    'ALL': 'CONSULTA_EXTERNA'
                }
                service_upper = str(service_type).upper()
                for key, value in service_mapping.items():
                    if key in service_upper:
                        # Para TODOS/TODO/ALL, verificar si hay paciente para decidir
                        if key in ['TODOS', 'TODO', 'ALL'] and has_patient_id:
                            result['service_type'] = 'TODAS'
                        else:
                            result['service_type'] = value
                        break
            
            return {
                'success': True,
                'data': result
            }
            
        except json.JSONDecodeError as e:
            return {
                'success': False,
                'error': f'Error al parsear respuesta de IA: {str(e)}',
                'raw_response': response_text if 'response_text' in locals() else None
            }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error de IA: {str(e)}'
            }
    
    def get_service_info(self, service_type: str) -> dict:
        """Obtener información del tipo de servicio"""
        return SERVICE_TYPES.get(service_type, {})
    
    def generate_summary(self, data_summary: dict) -> str:
        """
        Generar un resumen en lenguaje natural de los datos del reporte
        
        Args:
            data_summary: Diccionario con estadísticas del reporte
            
        Returns:
            Texto con el resumen
        """
        if self.chat is None:
            self.start_chat()
        
        prompt = f"""
        Genera un resumen ejecutivo breve (máximo 3 oraciones) de estos datos de RIPS:
        {json.dumps(data_summary, ensure_ascii=False, indent=2)}
        
        Responde solo con el texto del resumen, sin formato JSON.
        """
        
        try:
            response = self.chat.send_message(prompt)
            return response.text.strip()
        except Exception as e:
            return f"No se pudo generar resumen: {str(e)}"


# Instancia global del motor de IA
ai_engine = AIEngine()


def test_ai_engine():
    """Función de prueba del motor de IA"""
    engine = AIEngine()
    
    test_prompts = [
        "Dame un reporte de urgencias del mes de noviembre 2024",
        "Necesito ver las consultas odontológicas por IPS",
        "Reporte de pacientes atendidos fuera de su IPS asignada en laboratorios",
        "Cuántas hospitalizaciones hubo en octubre agrupadas por municipio"
    ]
    
    print("=" * 60)
    print("PRUEBA DEL MOTOR DE IA")
    print("=" * 60)
    
    for prompt in test_prompts:
        print(f"\n📝 Prompt: {prompt}")
        result = engine.interpret_prompt(prompt)
        if result['success']:
            print(f"✅ Resultado: {json.dumps(result['data'], ensure_ascii=False, indent=2)}")
        else:
            print(f"❌ Error: {result['error']}")
        print("-" * 40)


if __name__ == "__main__":
    test_ai_engine()
