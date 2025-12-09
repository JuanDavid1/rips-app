"""
Aplicación Flask para Reportes RIPS con IA
"""
from flask import Flask, render_template, request, jsonify, send_file
from ai_engine import ai_engine
from report_generator import report_generator
from datetime import datetime

app = Flask(__name__)


@app.route('/')
def index():
    """Página principal con interfaz de chat para prompts"""
    return render_template('ai_report.html')


@app.route('/fill-nota-tecnica')
def fill_nota_tecnica_page():
    """Página para subir y llenar archivo NOTA TECNICA"""
    return render_template('fill_nota_tecnica.html')


@app.route('/api/report', methods=['POST'])
def generate_ai_report():
    """
    Endpoint para generar reportes basados en prompts de IA
    
    Recibe: JSON con campo 'prompt'
    Retorna: JSON con resultado del análisis
    """
    try:
        data = request.get_json()
        user_prompt = data.get('prompt', '').lower()
        
        if not user_prompt:
            return jsonify({
                'success': False,
                'error': 'El prompt no puede estar vacío'
            }), 400
        
        import re
        numbers = re.findall(r'\b\d{6,12}\b', user_prompt)
        
        # Detectar si es una consulta de IPS asignada para un paciente específico
        is_patient_ips_query = any(word in user_prompt for word in [
            'ips asignada', 'ips primaria', 'cual es la ips', 'cuál es la ips',
            'que ips tiene', 'qué ips tiene', 'donde está asignado', 'dónde está asignado',
            'a que ips pertenece', 'a qué ips pertenece'
        ])
        
        # Si parece una consulta de IPS asignada con un número de documento
        if is_patient_ips_query and numbers:
            # El primer número largo (7-12 dígitos) es probablemente el documento
            patient_id = None
            for num in numbers:
                if 7 <= len(num) <= 12:
                    patient_id = num
                    break
            
            if patient_id:
                result = report_generator.get_patient_info(patient_id)
                
                if result['success']:
                    patient_data = result['data']
                    return jsonify({
                        'success': True,
                        'type': 'patient_info',
                        'data': {
                            'paciente': f"{patient_data.get('primer_nombre', '')} {patient_data.get('segundo_nombre', '')} {patient_data.get('primer_apellido', '')} {patient_data.get('segundo_apellido', '')}".strip(),
                            'identificacion': patient_data.get('numero_identificacion'),
                            'regimen': patient_data.get('regimen'),
                            'municipio': patient_data.get('municipio'),
                            'ips_codigo': patient_data.get('codigo_ips_asignada'),
                            'ips_nombre': patient_data.get('nombre_ips_asignada'),
                            'ips_direccion': patient_data.get('direccion_ips'),
                            'ips_telefono': patient_data.get('telefono_ips')
                        }
                    })
                else:
                    return jsonify({
                        'success': False,
                        'error': result.get('error', 'No se pudo consultar la información del paciente')
                    })
        
        # Detectar si es una consulta de información sobre un código CUPS (nombre, descripción)
        # Esto incluye frases explicitas Y consultas cortas que solo mencionan el código
        is_cups_info_query = any(word in user_prompt for word in [
            'cual es el nombre', 'cuál es el nombre', 'que significa', 'qué significa',
            'que es el cups', 'qué es el cups', 'que es el codigo', 'qué es el código',
            'nombre del cups', 'nombre del código', 'descripcion del cups', 'descripción del cups'
        ])
        
        # Si es una consulta corta con "codigo cups" pero SIN palabras de reporte, es una consulta de info
        if not is_cups_info_query:
            has_report_words = any(word in user_prompt for word in [
                'reporte', 'atenciones', 'consultas', 'cuantas', 'cuántas', 
                'total', 'todas', 'todos', 'subsidiado', 'contributivo', 
                'regimen', 'régimen', 'ips', 'prestador', 'enero', 'febrero',
                'marzo', 'abril', 'mayo', 'junio', 'julio', 'agosto', 
                'septiembre', 'octubre', 'noviembre', 'diciembre'
            ])
            # Si menciona "cups" o "codigo" pero no tiene palabras de reporte, es consulta de info
            if not has_report_words and ('cups' in user_prompt or 'codigo' in user_prompt or 'código' in user_prompt):
                is_cups_info_query = True
        
        # Diccionario de códigos CUPS comunes (consultas y procedimientos)
        cups_comunes = {
            # Consultas médicas
            '890101': 'CONSULTA DE PRIMERA VEZ POR MEDICINA GENERAL',
            '890102': 'CONSULTA DE CONTROL O SEGUIMIENTO POR MEDICINA GENERAL',
            '890103': 'CONSULTA DE URGENCIAS POR MEDICINA GENERAL',
            '890201': 'CONSULTA DE PRIMERA VEZ POR MEDICINA ESPECIALIZADA',
            '890202': 'CONSULTA DE CONTROL O SEGUIMIENTO POR MEDICINA ESPECIALIZADA',
            '890203': 'CONSULTA DE PRIMERA VEZ POR ODONTOLOGIA GENERAL',
            '890204': 'CONSULTA DE URGENCIAS POR MEDICINA ESPECIALIZADA',
            '890301': 'CONSULTA DE PRIMERA VEZ POR ODONTOLOGÍA GENERAL',
            '890302': 'CONSULTA DE CONTROL O SEGUIMIENTO POR ODONTOLOGÍA GENERAL',
            '890303': 'CONSULTA DE PRIMERA VEZ POR ODONTOLOGÍA ESPECIALIZADA',
            '890304': 'CONSULTA DE CONTROL O SEGUIMIENTO POR ODONTOLOGÍA ESPECIALIZADA',
            '890305': 'INTERCONSULTA POR ODONTOLOGÍA ESPECIALIZADA',
            '890401': 'CONSULTA DE PRIMERA VEZ POR ENFERMERÍA',
            '890402': 'CONSULTA DE CONTROL O SEGUIMIENTO POR ENFERMERÍA',
            '890501': 'CONSULTA DE PRIMERA VEZ POR NUTRICIÓN Y DIETÉTICA',
            '890502': 'CONSULTA DE CONTROL O SEGUIMIENTO POR NUTRICIÓN Y DIETÉTICA',
            '890503': 'INTERCONSULTA POR NUTRICIÓN Y DIETÉTICA',
            '890601': 'CONSULTA DE PRIMERA VEZ POR OPTOMETRÍA',
            '890602': 'CONSULTA DE CONTROL O SEGUIMIENTO POR OPTOMETRÍA',
            '890701': 'CONSULTA DE PRIMERA VEZ POR PSICOLOGÍA',
            '890702': 'CONSULTA DE CONTROL O SEGUIMIENTO POR PSICOLOGÍA',
            '890703': 'INTERCONSULTA POR PSICOLOGÍA',
            '890801': 'CONSULTA DE PRIMERA VEZ POR TRABAJO SOCIAL',
            '890802': 'CONSULTA DE CONTROL O SEGUIMIENTO POR TRABAJO SOCIAL',
            '890250': 'ATENCION (VISITA) DOMICILIARIA POR MEDICINA GENERAL',
            '890260': 'ATENCION (VISITA) DOMICILIARIA POR MEDICINA ESPECIALIZADA',
            # Laboratorio clínico
            '901003': 'HEMOGLOBINA GLICOSILADA O GLUCOSILADA',
            '901207': 'PERFIL LIPÍDICO (COLESTEROL TOTAL, HDL, LDL, TRIGLICÉRIDOS)',
            '901235': 'GLUCOSA EN SUERO U OTRO FLUIDO (GLICEMIA)',
            '903868': 'CREATININA EN SUERO, ORINA U OTROS',
            '903841': 'TSH (HORMONA ESTIMULANTE DE TIROIDES)',
            '903895': 'UROANÁLISIS CON SEDIMENTO Y DENSIDAD URINARIA',
            # Imágenes diagnósticas
            '871121': 'RADIOGRAFÍA DE TÓRAX',
            '879101': 'ECOGRAFÍA DE ABDOMEN TOTAL',
            '881333': 'ULTRASONOGRAFÍA DOPPLER DE VASOS ARTERIALES',
        }
        
        if is_cups_info_query and numbers:
            # Filtrar códigos de 6 dígitos (CUPS)
            cups_codes = [num for num in numbers if len(num) == 6]
            
            if len(cups_codes) > 1:
                # Múltiples códigos - devolver todos
                resultados = []
                for code in cups_codes:
                    result = report_generator.get_cups_description(code)
                    if result['success']:
                        resultados.append(result['data'])
                    else:
                        resultados.append({'codigo': code, 'descripcion': f'No encontrado'})
                
                return jsonify({
                    'success': True,
                    'type': 'cups_search',
                    'data': {
                        'busqueda': f'{len(cups_codes)} códigos CUPS',
                        'resultados': resultados
                    }
                })
            elif len(cups_codes) == 1:
                # Un solo código
                cups_code = cups_codes[0]
                result = report_generator.get_cups_description(cups_code)
                
                if result['success']:
                    return jsonify({
                        'success': True,
                        'type': 'cups_info',
                        'data': result['data']
                    })
                else:
                    return jsonify({
                        'success': True,
                        'type': 'cups_info',
                        'data': {
                            'codigo': cups_code,
                            'descripcion': f'Código CUPS {cups_code} - No encontrado en la base de datos'
                        }
                    })
        
        # Si es consulta CUPS pero por descripción (sin código numérico)
        elif is_cups_info_query and not numbers:
            # Extraer la descripción del procedimiento
            import re
            # Buscar texto después de palabras clave
            patterns = [
                r'codigo cups (?:de |del |para )?(.+?)(?:\?|$)',
                r'cups (?:de |del |para )?(.+?)(?:\?|$)',
                r'nombre (?:de |del )?(?:codigo |código )?cups (?:de |del )?(.+?)(?:\?|$)',
                r'cual es el cups (?:de |del |para )?(.+?)(?:\?|$)',
                r'cuál es el cups (?:de |del |para )?(.+?)(?:\?|$)',
            ]
            descripcion = None
            for pattern in patterns:
                match = re.search(pattern, user_prompt, re.IGNORECASE)
                if match:
                    descripcion = match.group(1).strip()
                    break
            
            if descripcion and len(descripcion) > 3:
                result = report_generator.search_cups_by_description(descripcion)
                if result['success']:
                    return jsonify({
                        'success': True,
                        'type': 'cups_search',
                        'data': result['data']
                    })
                else:
                    return jsonify({'success': False, 'error': result['error']})
        
        # Detectar consulta de ATENCIONES por prestador
        is_atenciones_query = any(word in user_prompt for word in [
            'atenciones', 'atencion', 'atención', 'consultas que hizo', 'procedimientos que hizo',
            'servicios que prestó', 'servicios prestados'
        ])
        
        if is_atenciones_query:
            import re
            # Extraer nombre del prestador
            prestador_patterns = [
                r'(?:que hizo|que prestó|de la?\s+)(.+?)(?:\s+a\s+los|a\s+pacientes|\s+nit|\s+-\s+nit|$)',
                r'(?:ese|ips|hospital|clinica|clínica)\s+(.+?)(?:\s+a\s+los|\s+nit|\s+-|\s+codigo|$)',
            ]
            prestador_nombre = None
            for pattern in prestador_patterns:
                match = re.search(pattern, user_prompt, re.IGNORECASE)
                if match:
                    prestador_nombre = match.group(1).strip()
                    # Limpiar
                    prestador_nombre = re.sub(r'\s+-\s+nit.*$', '', prestador_nombre, flags=re.IGNORECASE)
                    # Remover palabras de régimen
                    prestador_nombre = re.sub(r'\s+(subsidiado|contributivo|regimen|régimen).*$', '', prestador_nombre, flags=re.IGNORECASE)
                    break
            
            # Detectar régimen - mejorado para detectar comparación
            regimen = None
            compare_regimens = False
            
            # Detectar si pide ambos o comparación
            if ('subsidiado' in user_prompt and 'contributivo' in user_prompt) or \
               'ambos' in user_prompt or 'los dos' in user_prompt or \
               ('cuantos' in user_prompt and ('subsidiado' in user_prompt or 'contributivo' in user_prompt)):
                compare_regimens = True
            elif 'subsidiado' in user_prompt:
                regimen = 'subsidiado'
            elif 'contributivo' in user_prompt:
                regimen = 'contributivo'
            
            # Obtener códigos CUPS (6 dígitos)
            cups_codes = [num for num in numbers if len(num) == 6]
            
            if prestador_nombre:
                if compare_regimens:
                    # Comparación de ambos regímenes
                    result = report_generator.get_atenciones_by_prestador_compare(
                        prestador_nombre=prestador_nombre,
                        cups_codes=cups_codes if cups_codes else None
                    )
                    if result['success']:
                        return jsonify({
                            'success': True,
                            'type': 'atenciones_compare',
                            'data': result['data']
                        })
                    else:
                        return jsonify({'success': False, 'error': result['error']})
                else:
                    result = report_generator.get_atenciones_by_prestador(
                        prestador_nombre=prestador_nombre,
                        cups_codes=cups_codes if cups_codes else None,
                        regimen=regimen
                    )
                    if result['success']:
                        return jsonify({
                            'success': True,
                            'type': 'atenciones_stats',
                            'data': result['data']
                        })
                    else:
                        return jsonify({'success': False, 'error': result['error']})
        
        # Detectar si es una consulta de facturas/estadísticas
        is_invoice_query = any(word in user_prompt for word in [
            'factura', 'facturas', 'estadísticas de factura', 'estadisticas de factura',
            'glosa', 'glosas', 'facturación', 'facturacion', 'radicado', 'radicacion'
        ])
        
        if is_invoice_query:
            # Estadísticas generales de facturas
            if any(word in user_prompt for word in ['estadística', 'estadistica', 'resumen', 'total de factura', 'cuantas factura', 'cuántas factura']):
                result = report_generator.get_invoice_stats()
                if result['success']:
                    return jsonify({
                        'success': True,
                        'type': 'invoice_stats',
                        'data': result['data']
                    })
                else:
                    return jsonify({'success': False, 'error': result['error']})
            
            # Resumen de glosas (puede ser filtrado por prestador)
            elif any(word in user_prompt for word in ['glosa', 'glosas']):
                # Extraer nombre del prestador si se menciona
                prestador_nombre = None
                prestador_keywords = ['ips', 'hospital', 'clinica', 'clínica', 'prestador', 'ese', 'eps']
                for keyword in prestador_keywords:
                    if keyword in user_prompt:
                        # Buscar el nombre después del keyword
                        import re
                        # Patrones para extraer nombre de prestador
                        patterns = [
                            rf'{keyword}\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\?|$|de |del |por )',
                            rf'(?:del?|la)\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\?|$)',
                        ]
                        for pattern in patterns:
                            match = re.search(pattern, user_prompt, re.IGNORECASE)
                            if match:
                                prestador_nombre = match.group(1).strip()
                                break
                        if prestador_nombre:
                            break
                
                # Si no se encontró con patrones, buscar nombres comunes de hospitales
                if not prestador_nombre:
                    hospital_names = ['tauramena', 'yopal', 'aguazul', 'orinoquia', 'casanare', 'villanueva', 'paz de ariporo']
                    for name in hospital_names:
                        if name in user_prompt:
                            prestador_nombre = name
                            break
                
                result = report_generator.get_glosa_summary(prestador_nombre)
                
                # Si hay filtro de prestador y no hay resultados en facturas_radicadas, 
                # buscar también en rips_facturas
                if prestador_nombre:
                    rips_result = report_generator.get_rips_facturas_by_prestador(prestador_nombre)
                    if rips_result['success']:
                        # Si no hay glosas pero hay facturas RIPS, devolver eso
                        facturas_con_glosa = result['data']['resumen'].get('facturas_con_glosa') if result['success'] else 0
                        if result['success'] and (not facturas_con_glosa or facturas_con_glosa == 0):
                            return jsonify({
                                'success': True,
                                'type': 'rips_facturas_stats',
                                'data': rips_result['data']
                            })
                        # Si hay ambos, agregar info de RIPS al resultado de glosas
                        elif result['success']:
                            result['data']['rips_facturas'] = rips_result['data']
                
                if result['success']:
                    return jsonify({
                        'success': True,
                        'type': 'glosa_stats',
                        'data': result['data']
                    })
                else:
                    return jsonify({'success': False, 'error': result['error']})
            
            # Búsqueda de factura específica
            elif numbers:
                factura_num = numbers[0]
                result = report_generator.get_invoice_by_number(factura_num)
                if result['success']:
                    return jsonify({
                        'success': True,
                        'type': 'invoice_info',
                        'data': result['data'],
                        'record_count': result['record_count']
                    })
                else:
                    return jsonify({'success': False, 'error': result['error']})
            
            # Si solo dice "facturas" sin más contexto, mostrar estadísticas
            else:
                result = report_generator.get_invoice_stats()
                if result['success']:
                    return jsonify({
                        'success': True,
                        'type': 'invoice_stats',
                        'data': result['data']
                    })
                else:
                    return jsonify({'success': False, 'error': result['error']})
        
        # Detectar si es una consulta por código CUPS
        is_cups_query = any(word in user_prompt for word in [
            'cups', 'codigo cups', 'código cups', 'atenciones del cups', 
            'reporte del cups', 'consultas del cups', 'procedimiento cups'
        ])
        
        # Si no detecta la palabra CUPS pero parece ser un código de 6 dígitos con filtros de régimen o IPS
        if not is_cups_query and numbers:
            # Verificar si es un código más corto (típico de CUPS) con contexto de atenciones/consultas
            first_number = numbers[0]
            if len(first_number) == 6 and any(word in user_prompt for word in [
                'atenciones', 'reporte', 'consultas', 'regimen', 'régimen', 
                'subsidiado', 'contributivo', 'ips primaria'
            ]):
                is_cups_query = True
        
        if is_cups_query and numbers:
            cups_code = numbers[0]
            
            # Detectar régimen
            regimen = None
            if 'subsidiado' in user_prompt:
                regimen = 'SUBSIDIADO'
            elif 'contributivo' in user_prompt:
                regimen = 'CONTRIBUTIVO'
            
            # Detectar IPS asignada por nombre
            ips_nombre = None
            
            # Primero verificar nombres de IPS conocidos (más confiable)
            if 'salud yopal' in user_prompt:
                ips_nombre = 'SALUD YOPAL'
            elif 'ese hospital' in user_prompt:
                ese_match = re.search(r'ese\s+hospital\s+([\w\s]+?)(?:de|del|\d|todo|$)', user_prompt, re.IGNORECASE)
                if ese_match:
                    ips_nombre = f"ESE HOSPITAL {ese_match.group(1).strip()}"
            elif 'empresa social del estado' in user_prompt:
                # Capturar el nombre de la ESE después de "empresa social del estado"
                ese_match = re.search(r'empresa\s+social\s+del\s+estado\s+([\w\s]+?)(?:\s+todo|\s+de\s+enero|\s+desde|$)', user_prompt, re.IGNORECASE)
                if ese_match:
                    ips_nombre = ese_match.group(1).strip().upper()
            
            # Si no se encontró por nombre conocido, intentar con patrones de "ips primaria/asignada"
            if not ips_nombre:
                ips_patterns = [
                    r'ips\s+primaria\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\s+todo|\s+de\s+enero|\s+desde|$)',
                    r'ips\s+asignada\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\s+todo|\s+de\s+enero|\s+desde|$)',
                ]
                for pattern in ips_patterns:
                    match = re.search(pattern, user_prompt, re.IGNORECASE)
                    if match:
                        ips_nombre = match.group(1).strip()
                        break
            
            # Detectar fechas
            fecha_inicio = None
            fecha_fin = None
            
            year_match = re.search(r'20\d{2}', user_prompt)
            year = year_match.group() if year_match else '2025'
            
            meses = {'enero': '01', 'febrero': '02', 'marzo': '03', 'abril': '04',
                     'mayo': '05', 'junio': '06', 'julio': '07', 'agosto': '08',
                     'septiembre': '09', 'octubre': '10', 'noviembre': '11', 'diciembre': '12'}
            
            # Buscar rango "de X a Y" o "enero 01 a octubre 31"
            for mes, num in meses.items():
                if mes in user_prompt:
                    if fecha_inicio is None:
                        fecha_inicio = f'{year}-{num}-01'
                    fecha_fin = f'{year}-{num}-31'
            
            # Si menciona "01" o el día específico
            if '01' in user_prompt and 'enero' in user_prompt:
                fecha_inicio = f'{year}-01-01'
            if '31' in user_prompt and 'octubre' in user_prompt:
                fecha_fin = f'{year}-10-31'
            
            # Generar el reporte CUPS
            cups_result = report_generator.generate_cups_report(
                cups_code=cups_code,
                regimen=regimen,
                ips_asignada_nombre=ips_nombre,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin
            )
            
            if cups_result['success']:
                app.config['LAST_REPORT'] = cups_result
                app.config['LAST_REPORT_PARAMS'] = {
                    'service_type': f'CUPS_{cups_code}',
                    'cups_code': cups_code,
                    'regimen': regimen,
                    'ips_nombre': ips_nombre
                }
                
                return jsonify({
                    'success': True,
                    'type': 'report',
                    'interpreted_as': {
                        'service_type': f'CUPS_{cups_code}',
                        'cups_code': cups_code,
                        'regimen': regimen,
                        'ips_asignada': ips_nombre,
                        'fecha_inicio': fecha_inicio,
                        'fecha_fin': fecha_fin
                    },
                    'stats': cups_result['stats'],
                    'record_count': cups_result['record_count'],
                    'preview': cups_result['data'].head(10).to_dict(orient='records'),
                    'columns': list(cups_result['data'].columns),
                    'can_download': True
                })
            else:
                return jsonify({
                    'success': False,
                    'error': cups_result.get('error')
                }), 400
        
        # Detectar si es una consulta por tipo de contrato (modalidad)
        is_contract_query = any(word in user_prompt for word in [
            'tipo de contrato', 'contrato capita', 'modalidad capita',
            'contrato evento', 'modalidad evento', 'contrato pgp',
            'servicios capita', 'servicios del contrato'
        ])
        
        # Detectar modalidad específica
        modalidad_detectada = None
        if 'capita' in user_prompt:
            modalidad_detectada = 'CAPITA'
        elif 'evento' in user_prompt:
            modalidad_detectada = 'EVENTO'
        elif 'paquete integral' in user_prompt:
            modalidad_detectada = 'PAQUETE INTEGRAL'
        elif 'pgp' in user_prompt:
            modalidad_detectada = 'PGP'
        
        if is_contract_query and modalidad_detectada:
            # Detectar nombre de prestador - múltiples patrones
            prestador_nombre = None
            
            # Patrón 1: "HOSPITAL ..." hasta encontrar "del", "de enero", "todo", "desde"
            hospital_match = re.search(r'hospital\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\s+del\s+enero|\s+de\s+enero|\s+todo|\s+desde|$)', user_prompt, re.IGNORECASE)
            if hospital_match:
                prestador_nombre = 'HOSPITAL ' + hospital_match.group(1).strip().upper()
            
            # Patrón 2: "CLINICA ..." o "CLÍNICA ..."
            if not prestador_nombre:
                clinica_match = re.search(r'cl[ií]nica\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\s+del\s+enero|\s+de\s+enero|\s+todo|\s+desde|$)', user_prompt, re.IGNORECASE)
                if clinica_match:
                    prestador_nombre = 'CLINICA ' + clinica_match.group(1).strip().upper()
            
            # Patrón 3: "EMPRESA SOCIAL DEL ESTADO ..."
            if not prestador_nombre:
                ese_match = re.search(r'empresa\s+social\s+del\s+estado\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\s+del\s+enero|\s+de\s+enero|\s+todo|\s+desde|$)', user_prompt, re.IGNORECASE)
                if ese_match:
                    prestador_nombre = ese_match.group(1).strip().upper()
            
            # Patrón 4: Nombres específicos conocidos
            if not prestador_nombre:
                if 'salud yopal' in user_prompt:
                    prestador_nombre = 'SALUD YOPAL'
            
            # Patrón 5: Después de "prestador" o "ips"
            if not prestador_nombre:
                match = re.search(r'(?:prestador|ips)\s+([A-Za-zÁÉÍÓÚáéíóúñÑ\s]+?)(?:\s+del\s+enero|\s+de\s+enero|\s+todo|\s+desde|$)', user_prompt, re.IGNORECASE)
                if match:
                    prestador_nombre = match.group(1).strip().upper()
            
            # Detectar fechas
            fecha_inicio = None
            fecha_fin = None
            
            year_match = re.search(r'20\d{2}', user_prompt)
            year = year_match.group() if year_match else None
            
            if year:
                meses = {'enero': '01', 'febrero': '02', 'marzo': '03', 'abril': '04',
                         'mayo': '05', 'junio': '06', 'julio': '07', 'agosto': '08',
                         'septiembre': '09', 'octubre': '10', 'noviembre': '11', 'diciembre': '12'}
                
                for mes, num in meses.items():
                    if mes in user_prompt:
                        if fecha_inicio is None:
                            fecha_inicio = f'{year}-{num}-01'
                        fecha_fin = f'{year}-{num}-31'
            
            # Detectar código de habilitación (10-12 dígitos numéricos)
            prestador_codigo = None
            codigo_match = re.search(r'\b(\d{10,12})\b', user_prompt)
            if codigo_match:
                prestador_codigo = codigo_match.group(1)
            
            # Generar el reporte de contratos
            contract_result = report_generator.generate_contract_report(
                modalidad=modalidad_detectada,
                prestador_nombre=prestador_nombre,
                prestador_codigo=prestador_codigo,
                fecha_inicio=fecha_inicio,
                fecha_fin=fecha_fin
            )
            
            if contract_result['success']:
                app.config['LAST_REPORT'] = contract_result
                app.config['LAST_REPORT_PARAMS'] = {
                    'service_type': f'CONTRATO_{modalidad_detectada}',
                    'modalidad': modalidad_detectada,
                    'prestador': prestador_nombre
                }
                
                return jsonify({
                    'success': True,
                    'type': 'report',
                    'interpreted_as': {
                        'service_type': f'CONTRATO_{modalidad_detectada}',
                        'modalidad': modalidad_detectada,
                        'prestador': prestador_nombre,
                        'fecha_inicio': fecha_inicio,
                        'fecha_fin': fecha_fin
                    },
                    'stats': contract_result['stats'],
                    'record_count': contract_result['record_count'],
                    'preview': contract_result['data'].head(10).to_dict(orient='records'),
                    'columns': list(contract_result['data'].columns),
                    'can_download': True
                })
            else:
                return jsonify({
                    'success': False,
                    'error': contract_result.get('error')
                }), 400
        
        # Detectar si es un reporte de fuga/atenciones fuera de IPS asignada
        is_leakage_query = any(word in user_prompt for word in [
            'atenciones fuera', 'servicio se presto en otra', 'atendidos en otra',
            'fuga', 'codigo de habilitacion', 'código de habilitación',
            'pero el servicio', 'pero atendido', 'pero atendieron'
        ])
        
        if is_leakage_query and numbers:
            # Reporte de fuga: pacientes de una IPS atendidos en otra
            ips_code = numbers[0]
            
            # Extraer fechas del prompt (formato común: enero, febrero, etc.)
            fecha_inicio = None
            fecha_fin = None
            
            # Detectar año
            year_match = re.search(r'20\d{2}', user_prompt)
            year = year_match.group() if year_match else '2025'
            
            # Mapeo de meses
            meses = {'enero': '01', 'febrero': '02', 'marzo': '03', 'abril': '04',
                     'mayo': '05', 'junio': '06', 'julio': '07', 'agosto': '08',
                     'septiembre': '09', 'octubre': '10', 'noviembre': '11', 'diciembre': '12'}
            
            for mes, num in meses.items():
                if mes in user_prompt:
                    if fecha_inicio is None:
                        fecha_inicio = f'{year}-{num}-01'
                    fecha_fin = f'{year}-{num}-31'
            
            leakage_result = report_generator.generate_leakage_report(ips_code, fecha_inicio, fecha_fin)
            
            if leakage_result['success']:
                app.config['LAST_REPORT'] = leakage_result
                app.config['LAST_REPORT_PARAMS'] = {'service_type': 'FUGA_IPS', 'ips_code': ips_code}
                
                return jsonify({
                    'success': True,
                    'type': 'report',
                    'interpreted_as': {'service_type': 'FUGA_IPS', 'ips_code': ips_code, 'fecha_inicio': fecha_inicio, 'fecha_fin': fecha_fin},
                    'stats': leakage_result['stats'],
                    'record_count': leakage_result['record_count'],
                    'preview': leakage_result['data'].head(10).to_dict(orient='records'),
                    'columns': list(leakage_result['data'].columns),
                    'can_download': True
                })
            else:
                return jsonify({
                    'success': False,
                    'error': leakage_result.get('error')
                }), 400
        
        # Detectar si es una consulta de información del paciente (IPS asignada)
        is_info_query = any(word in user_prompt for word in ['cual es la ips', 'a que ips', 'qué ips', 'asignado a'])
        # Excluir si parece un reporte de fuga
        is_info_query = is_info_query and not is_leakage_query
        
        if is_info_query and numbers:
            # Es una consulta de información del paciente
            patient_info = report_generator.get_patient_info(numbers[0])
            
            if patient_info['success']:
                info = patient_info['data']
                ips = info['ips_asignada']
                
                return jsonify({
                    'success': True,
                    'type': 'patient_info',
                    'message': patient_info['message'],
                    'data': {
                        'paciente': info['nombre_completo'],
                        'identificacion': info['numero_identificacion'],
                        'regimen': info['regimen'],
                        'municipio': info['municipio'],
                        'ips_codigo': ips['codigo'],
                        'ips_nombre': ips['nombre'],
                        'ips_direccion': ips['direccion'],
                        'ips_telefono': ips['telefono']
                    }
                })
            else:
                return jsonify({
                    'success': False,
                    'error': patient_info.get('error')
                }), 404
        
        # Paso 1: Interpretar el prompt con Gemini
        ai_result = ai_engine.interpret_prompt(data.get('prompt', ''))
        
        if not ai_result['success']:
            return jsonify({
                'success': False,
                'error': ai_result.get('error', 'Error al interpretar el prompt'),
                'raw_response': ai_result.get('raw_response')
            }), 400
        
        report_params = ai_result['data']
        
        # Paso 2: Generar el reporte
        report_result = report_generator.generate_report(report_params)
        
        if not report_result['success']:
            return jsonify({
                'success': False,
                'error': report_result.get('error', 'Error al generar el reporte')
            }), 400
        
        # Guardar resultado en sesión para descarga posterior
        # (En producción usar Redis o similar)
        app.config['LAST_REPORT'] = report_result
        app.config['LAST_REPORT_PARAMS'] = report_params
        
        return jsonify({
            'success': True,
            'type': 'report',
            'interpreted_as': report_params,
            'stats': report_result['stats'],
            'record_count': report_result['record_count'],
            'preview': report_result['data'].head(10).to_dict(orient='records'),
            'columns': list(report_result['data'].columns),
            'can_download': True
        })
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error del servidor: {str(e)}'
        }), 500


@app.route('/api/download')
def download_report():
    """Descargar el último reporte generado como Excel"""
    try:
        report_result = app.config.get('LAST_REPORT')
        
        if not report_result:
            return jsonify({
                'success': False,
                'error': 'No hay reporte disponible. Genera uno primero.'
            }), 404
        
        # Generar archivo Excel
        excel_file = report_generator.export_to_excel(report_result)
        
        # Nombre del archivo - obtener de params o del reporte
        report_params = app.config.get('LAST_REPORT_PARAMS', {})
        service_type = report_params.get('service_type', 'reporte')
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'reporte_{service_type.lower()}_{timestamp}.xlsx'
        
        response = send_file(
            excel_file,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
        # Agregar headers explícitos para asegurar el nombre del archivo
        response.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        response.headers['X-Filename'] = filename
        
        return response
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Error al descargar: {str(e)}'
        }), 500


@app.route('/api/service-types')
def get_service_types():
    """Obtener lista de tipos de servicio disponibles"""
    from config import SERVICE_TYPES
    
    types = []
    for key, value in SERVICE_TYPES.items():
        types.append({
            'code': key,
            'name': key.replace('_', ' ').title(),
            'description': value.get('description', '')
        })
    
    return jsonify({
        'success': True,
        'service_types': types
    })


@app.route('/api/examples')
def get_examples():
    """Obtener ejemplos de prompts"""
    examples = [
        {
            'prompt': 'Dame un reporte de urgencias del último mes',
            'description': 'Atenciones de urgencias'
        },
        {
            'prompt': 'Necesito las consultas odontológicas con información de IPS asignada',
            'description': 'Odontología con comparación de IPS'
        },
        {
            'prompt': 'Reporte de hospitalizaciones de noviembre 2024 agrupadas por municipio',
            'description': 'Hospitalizaciones con filtro de fecha'
        },
        {
            'prompt': 'Pacientes atendidos en laboratorios fuera de su IPS asignada',
            'description': 'Laboratorios con análisis de IPS'
        },
        {
            'prompt': 'Consultas externas médicas del prestador 850010014401',
            'description': 'Filtro por código de prestador'
        },
        {
            'prompt': 'Traslados realizados este año por tipo',
            'description': 'Traslados agrupados'
        }
    ]
    
    return jsonify({
        'success': True,
        'examples': examples
    })


@app.route('/api/prestadores', methods=['GET'])
def get_prestadores():
    """
    Obtener lista de prestadores disponibles
    """
    try:
        from sqlalchemy import create_engine
        from config import DB_CONNECTION_STRING
        import pandas as pd
        
        engine = create_engine(DB_CONNECTION_STRING)
        query = """
            SELECT DISTINCT codigo_habilitacion as codigo, razon_social as nombre
            FROM contratos
            WHERE razon_social IS NOT NULL AND razon_social != ''
            ORDER BY razon_social
        """
        df = pd.read_sql(query, engine)
        
        prestadores = []
        for _, row in df.iterrows():
            prestadores.append({
                'codigo': row['codigo'],
                'nombre': row['nombre']
            })
        
        return jsonify({
            'success': True,
            'prestadores': prestadores
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/fill-nota-tecnica', methods=['POST'])
def fill_nota_tecnica():
    """
    Endpoint para subir archivo NOTA TECNICA Excel y llenarlo con conteos de atenciones
    
    Recibe: Archivo Excel con códigos CUPS en columna B (filas 15-283)
    Retorna: Archivo Excel con columna E llenada con conteos por régimen
    SOLO modifica las celdas E15:E283, preserva toda la estructura original
    """
    from openpyxl import load_workbook
    from io import BytesIO
    import pandas as pd
    
    try:
        if 'file' not in request.files:
            return jsonify({'success': False, 'error': 'No se envió archivo'}), 400
        
        file = request.files['file']
        if file.filename == '':
            return jsonify({'success': False, 'error': 'Archivo vacío'}), 400
        
        # Obtener parámetros
        prestador_codigo = request.form.get('prestador_codigo', '850010014401')
        prestador_nombre = request.form.get('prestador_nombre', '')
        cod_10 = prestador_codigo[:10] if len(prestador_codigo) >= 10 else prestador_codigo
        
        # Cargar el workbook con openpyxl (preserva todo el formato)
        excel_data = BytesIO(file.read())
        wb = load_workbook(excel_data)
        
        # Escribir el nombre del prestador y código en la celda B6 de cada hoja
        prestador_info = f"{prestador_nombre} - NIT {prestador_codigo}"
        for sheet_name in wb.sheetnames:
            ws = wb[sheet_name]
            ws.cell(row=6, column=2).value = prestador_info
        
        # Preparar consulta SQL para obtener conteos de CUPS por régimen
        # Busca en CONSULTAS y PROCEDIMIENTOS
        from sqlalchemy import create_engine
        from config import DB_CONNECTION_STRING
        engine = create_engine(DB_CONNECTION_STRING)
        
        # Query UNION para obtener conteos de todos los CUPS por régimen
        query = f"""
            SELECT cups, regimen, SUM(conteo) as conteo FROM (
                SELECT 
                    c.codigo_consulta as cups,
                    a.regimen,
                    COUNT(*) as conteo
                FROM rips_consultas c
                INNER JOIN afiliados_completa a ON c.numero_identificacion = a.numero_identificacion
                WHERE c.codigo_prestador LIKE '{cod_10}%'
                GROUP BY c.codigo_consulta, a.regimen
                
                UNION ALL
                
                SELECT 
                    p.codigo_procedimiento as cups,
                    a.regimen,
                    COUNT(*) as conteo
                FROM rips_procedimientos p
                INNER JOIN afiliados_completa a ON p.numero_identificacion = a.numero_identificacion
                WHERE p.codigo_prestador LIKE '{cod_10}%'
                GROUP BY p.codigo_procedimiento, a.regimen
            ) combined
            GROUP BY cups, regimen
        """
        df_conteos = pd.read_sql(query, engine)
        
        # Crear diccionarios de conteos por régimen
        conteos_subsidiado = {}
        conteos_contributivo = {}
        
        for _, row in df_conteos.iterrows():
            cups = str(row['cups']).strip()
            regimen = str(row['regimen']).upper()
            conteo = int(row['conteo'])
            
            if 'SUBSIDIADO' in regimen:
                conteos_subsidiado[cups] = conteos_subsidiado.get(cups, 0) + conteo
            elif 'CONTRIBUTIVO' in regimen:
                conteos_contributivo[cups] = conteos_contributivo.get(cups, 0) + conteo
        
        # Procesar cada hoja - SOLO modificar celdas E15:E283
        sheet_names = wb.sheetnames
        
        for idx, sheet_name in enumerate(sheet_names):
            ws = wb[sheet_name]
            
            # Determinar qué conteos usar basado en el nombre de la hoja o el índice
            if 'SUBSIDIADO' in sheet_name.upper() or idx == 0:
                conteos = conteos_subsidiado
            else:
                conteos = conteos_contributivo
            
            # Llenar SOLO columna E (filas 15-283) basado en columna B
            for row_num in range(15, 284):  # 15 a 283 inclusive
                cups_cell = ws.cell(row=row_num, column=2)  # Columna B
                cups_code = cups_cell.value
                
                if cups_code:
                    cups_code = str(cups_code).strip()
                    conteo = conteos.get(cups_code, 0)
                    # Solo escribir el valor en columna E, sin tocar nada más
                    ws.cell(row=row_num, column=5).value = conteo
        
        # Guardar el archivo modificado
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        
        # Generar nombre del archivo
        filename = f"NOTA_TECNICA_LLENADA_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        return jsonify({'success': False, 'error': f'Error procesando archivo: {str(e)}'}), 500


if __name__ == '__main__':
    print("=" * 60)
    print("🏥 SISTEMA DE REPORTES RIPS CON IA")
    print("=" * 60)
    print("Iniciando servidor en http://localhost:5003")
    print("Usa prompts en español para generar reportes")
    print("=" * 60)
    app.run(debug=True, port=5003)
