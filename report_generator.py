"""
Generador de Reportes RIPS
Ejecuta consultas SQL y genera archivos Excel con los reportes
"""
import pandas as pd
from sqlalchemy import create_engine, text
from datetime import datetime
import io
from config import DB_CONNECTION_STRING, SERVICE_TYPES

# Crear conexión a la base de datos
engine = create_engine(DB_CONNECTION_STRING)


class ReportGenerator:
    def __init__(self):
        self.engine = engine
    
    def generate_report(self, report_params: dict) -> dict:
        """
        Generar un reporte basado en los parámetros interpretados por la IA
        """
        service_type = report_params.get('service_type')
        filters = report_params.get('filters', {})
        include_ips_comparison = report_params.get('include_ips_comparison', False)
        
        # Caso especial: Reporte consolidado de TODAS las atenciones
        if service_type == 'TODAS':
            return self._generate_consolidated_report(filters, include_ips_comparison, report_params)
        
        if service_type not in SERVICE_TYPES:
            return {
                'success': False,
                'error': f'Tipo de servicio no válido: {service_type}'
            }
        
        service_info = SERVICE_TYPES[service_type]
        table_name = service_info['table']
        
        try:
            # Construir la consulta SQL simplificada
            query = self._build_simple_query(
                table_name=table_name,
                service_info=service_info,
                filters=filters,
                include_ips_comparison=include_ips_comparison
            )
            
            # Ejecutar consulta
            df = pd.read_sql(query, self.engine)
            
            # Agregar columna de comparación IPS si se solicita
            if include_ips_comparison and 'ips_asignada' in df.columns and 'codigo_prestador' in df.columns:
                df['atendido_en_ips_asignada'] = df['ips_asignada'] == df['codigo_prestador']
                df['atendido_en_ips_asignada'] = df['atendido_en_ips_asignada'].map({True: 'SÍ', False: 'NO'})
            
            # Generar estadísticas
            stats = self._generate_stats(df, service_type)
            
            return {
                'success': True,
                'data': df,
                'stats': stats,
                'service_type': service_type,
                'description': report_params.get('description', ''),
                'record_count': len(df)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al generar reporte: {str(e)}'
            }
    
    def _generate_consolidated_report(self, filters: dict, include_ips_comparison: bool, report_params: dict) -> dict:
        """
        Generar un reporte consolidado de TODAS las atenciones de un paciente
        """
        numero_id = filters.get('numero_identificacion')
        
        if not numero_id:
            return {
                'success': False,
                'error': 'Para un reporte consolidado de todas las atenciones, se requiere el número de identificación del paciente'
            }
        
        all_data = []
        
        # Consultar cada tabla RIPS
        tables_config = [
            ('rips_consultas', 'CONSULTA', 'fecha_consulta', 'valor_neto_pagar'),
            ('rips_urgencias', 'URGENCIA', 'fecha_ingreso', 'valor_total_urgencia'),
            ('rips_hospitalizacion', 'HOSPITALIZACION', 'fecha_ingreso', 'valor_total_hospitalizacion'),
            ('rips_procedimientos', 'PROCEDIMIENTO', 'fecha_procedimiento', 'valor_procedimiento'),
        ]
        
        try:
            for table_name, tipo_servicio, fecha_campo, valor_campo in tables_config:
                query = f"""
                    SELECT 
                        r.numero_identificacion,
                        '{tipo_servicio}' as tipo_servicio,
                        r.codigo_prestador as ips_donde_atendieron,
                        r.{fecha_campo} as fecha_atencion,
                        COALESCE(r.{valor_campo}, 0) as costo,
                        a.primer_nombre,
                        a.primer_apellido,
                        a.codigo_prestador as ips_asignada,
                        a.regimen,
                        p1.razon_social as nombre_ips_atencion,
                        p2.razon_social as nombre_ips_asignada
                    FROM {table_name} r
                    LEFT JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
                    LEFT JOIN prestadores p1 ON SUBSTRING(r.codigo_prestador, 1, 10) = p1.codigo_habilitacion
                    LEFT JOIN prestadores p2 ON SUBSTRING(a.codigo_prestador, 1, 10) = p2.codigo_habilitacion
                    WHERE r.numero_identificacion = '{numero_id}'
                    ORDER BY r.{fecha_campo} DESC
                """
                
                try:
                    df_temp = pd.read_sql(query, self.engine)
                    if len(df_temp) > 0:
                        all_data.append(df_temp)
                except Exception as e:
                    continue
            
            if not all_data:
                return {
                    'success': False,
                    'error': f'No se encontraron atenciones para el paciente {numero_id}'
                }
            
            # Combinar todos los datos
            df = pd.concat(all_data, ignore_index=True)
            
            # Agregar comparación de IPS
            if 'ips_asignada' in df.columns and 'ips_donde_atendieron' in df.columns:
                df['atendido_en_ips_asignada'] = df['ips_asignada'] == df['ips_donde_atendieron']
                df['atendido_en_ips_asignada'] = df['atendido_en_ips_asignada'].map({True: 'SÍ', False: 'NO'})
            
            # Estadísticas
            stats = {
                'total_registros': len(df),
                'fecha_generacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'tipos_servicio': df['tipo_servicio'].value_counts().to_dict() if 'tipo_servicio' in df.columns else {},
                'prestadores_unicos': df['ips_donde_atendieron'].nunique() if 'ips_donde_atendieron' in df.columns else 0
            }
            
            if 'costo' in df.columns:
                stats['costo_total'] = float(df['costo'].sum())
            
            if 'atendido_en_ips_asignada' in df.columns:
                stats['atendidos_ips_asignada'] = len(df[df['atendido_en_ips_asignada'] == 'SÍ'])
                stats['atendidos_fuera_ips'] = len(df[df['atendido_en_ips_asignada'] == 'NO'])
            
            return {
                'success': True,
                'data': df,
                'stats': stats,
                'service_type': 'TODAS',
                'description': report_params.get('description', f'Reporte consolidado del paciente {numero_id}'),
                'record_count': len(df)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al generar reporte consolidado: {str(e)}'
            }
    
    def _build_simple_query(self, table_name: str, service_info: dict, filters: dict, include_ips_comparison: bool) -> str:
        """Construir consulta SQL dinámica basada en columnas reales"""
        
        base_select = "r.*"
        
        afiliado_fields = ""
        join_clause = ""
        if include_ips_comparison:
            afiliado_fields = """,
                a.primer_nombre as nombre_afiliado,
                a.primer_apellido as apellido_afiliado,
                a.codigo_prestador as ips_asignada,
                a.regimen,
                a.municipio as municipio_afiliado
            """
            join_clause = """
                LEFT JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
            """
        
        where_conditions = []
        
        if 'filter' in service_info:
            where_conditions.append(service_info['filter'])
        
        fecha_campo = self._get_date_field(table_name)
        
        if filters.get('fecha_inicio'):
            where_conditions.append(f"{fecha_campo} >= '{filters['fecha_inicio']}'")
        if filters.get('fecha_fin'):
            where_conditions.append(f"{fecha_campo} <= '{filters['fecha_fin']}'")
        
        if filters.get('codigo_prestador'):
            where_conditions.append(f"r.codigo_prestador = '{filters['codigo_prestador']}'")
        
        if filters.get('numero_identificacion'):
            where_conditions.append(f"r.numero_identificacion = '{filters['numero_identificacion']}'")
        
        where_clause = ""
        if where_conditions:
            where_clause = "WHERE " + " AND ".join(where_conditions)
        
        query = f"""
            SELECT {base_select} {afiliado_fields}
            FROM {table_name} r
            {join_clause}
            {where_clause}
            ORDER BY {fecha_campo} DESC
        """
        
        return query
    
    def _get_date_field(self, table_name: str) -> str:
        """Obtener el campo de fecha según la tabla"""
        date_fields = {
            'rips_urgencias': 'r.fecha_ingreso',
            'rips_hospitalizacion': 'r.fecha_ingreso',
            'rips_consultas': 'r.fecha_consulta',
            'rips_procedimientos': 'r.fecha_procedimiento',
            'vm_traslados': 'r.fecha_traslado'
        }
        return date_fields.get(table_name, 'r.fecha_consulta')
    
    def _generate_stats(self, df: pd.DataFrame, service_type: str) -> dict:
        """Generar estadísticas del reporte"""
        stats = {
            'total_registros': len(df),
            'fecha_generacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        if 'atendido_en_ips_asignada' in df.columns:
            stats['atendidos_ips_asignada'] = len(df[df['atendido_en_ips_asignada'] == 'SÍ'])
            stats['atendidos_fuera_ips'] = len(df[df['atendido_en_ips_asignada'] == 'NO'])
        
        if 'codigo_prestador' in df.columns:
            stats['prestadores_unicos'] = df['codigo_prestador'].nunique()
        
        return stats
    
    def export_to_excel(self, report_result: dict) -> io.BytesIO:
        """Exportar el reporte a un archivo Excel en memoria"""
        if not report_result.get('success'):
            raise ValueError(report_result.get('error', 'Error desconocido'))
        
        df = report_result['data']
        stats = report_result['stats']
        service_type = report_result.get('service_type', 'REPORTE')
        
        output = io.BytesIO()
        
        stats_clean = {}
        for key, value in stats.items():
            if isinstance(value, dict):
                stats_clean[key] = str(value)
            else:
                stats_clean[key] = value
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Detectar si es un reporte de contratos con múltiples contratos
            is_contract_report = 'numero_contrato' in df.columns and service_type.startswith('CONTRATO_')
            
            if is_contract_report:
                # Manejar valores NULL en numero_contrato (servicios de sedes sin contrato directo)
                df['numero_contrato'] = df['numero_contrato'].fillna('SIN_CONTRATO_DIRECTO')
                contratos_unicos = df['numero_contrato'].unique()
                # Filtrar None/NaN si aún existen
                contratos_unicos = [c for c in contratos_unicos if c is not None and pd.notna(c)]
                
                if len(contratos_unicos) > 1:
                    # Una hoja para cada contrato
                    for contrato in sorted(contratos_unicos, key=str):
                        df_contrato = df[df['numero_contrato'] == contrato].copy()
                        if len(df_contrato) > 0:
                            sheet_name = f"Contrato_{str(contrato)[:25]}"
                            # Limpiar nombre de hoja para Excel
                            sheet_name = sheet_name.replace('/', '_').replace('\\', '_').replace('*', '_')
                            df_contrato.to_excel(writer, sheet_name=sheet_name, index=False)
                    
                    # Hoja consolidada
                    df.to_excel(writer, sheet_name='Consolidado', index=False)
                    
                    # Resumen por contrato
                    resumen_contratos = []
                    for contrato in sorted(contratos_unicos, key=str):
                        df_c = df[df['numero_contrato'] == contrato]
                        resumen_contratos.append({
                            'Contrato': contrato,
                            'Total Registros': len(df_c),
                            'Pacientes Únicos': df_c['numero_identificacion'].nunique() if 'numero_identificacion' in df_c.columns else 0,
                            'Valor Total': df_c['valor_neto_pagar'].fillna(0).sum() if 'valor_neto_pagar' in df_c.columns else 0
                        })
                    resumen_df = pd.DataFrame(resumen_contratos)
                    resumen_df.to_excel(writer, sheet_name='Resumen_Contratos', index=False)
                elif len(contratos_unicos) == 1:
                    df.to_excel(writer, sheet_name='Datos', index=False)
                else:
                    # No hay contratos, crear hoja por defecto
                    df.to_excel(writer, sheet_name='Datos', index=False)
            else:
                df.to_excel(writer, sheet_name='Datos', index=False)
            
            # Hoja de estadísticas
            stats_df = pd.DataFrame([stats_clean]).T
            stats_df.columns = ['Valor']
            stats_df.index.name = 'Estadística'
            stats_df.to_excel(writer, sheet_name='Resumen')
            
            # Hoja de metadatos
            metadata = {
                'Tipo de Servicio': service_type,
                'Descripción': report_result.get('description', ''),
                'Total Registros': report_result.get('record_count', 0),
                'Fecha Generación': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            metadata_df = pd.DataFrame([metadata]).T
            metadata_df.columns = ['Valor']
            metadata_df.index.name = 'Campo'
            metadata_df.to_excel(writer, sheet_name='Información')
        
        output.seek(0)
        return output
    
    def generate_leakage_report(self, ips_code: str, fecha_inicio: str = None, fecha_fin: str = None) -> dict:
        """
        Generar reporte de fuga: pacientes asignados a una IPS pero atendidos en otra
        """
        try:
            ips_code_base = ips_code[:10] if len(ips_code) >= 10 else ips_code
            
            all_data = []
            
            date_filter = ""
            if fecha_inicio and fecha_fin:
                date_filter = f"AND r.{{fecha_campo}} BETWEEN '{fecha_inicio}' AND '{fecha_fin}'"
            elif fecha_inicio:
                date_filter = f"AND r.{{fecha_campo}} >= '{fecha_inicio}'"
            elif fecha_fin:
                date_filter = f"AND r.{{fecha_campo}} <= '{fecha_fin}'"
            
            tables_config = [
                ('rips_consultas', 'CONSULTA', 'fecha_consulta'),
                ('rips_urgencias', 'URGENCIA', 'fecha_ingreso'),
                ('rips_hospitalizacion', 'HOSPITALIZACION', 'fecha_ingreso'),
                ('rips_procedimientos', 'PROCEDIMIENTO', 'fecha_procedimiento'),
            ]
            
            for table_name, tipo_servicio, fecha_campo in tables_config:
                current_date_filter = date_filter.replace('{fecha_campo}', fecha_campo)
                
                query = f"""
                    SELECT 
                        r.numero_identificacion,
                        CONCAT(a.primer_nombre, ' ', a.primer_apellido) as nombre_paciente,
                        '{tipo_servicio}' as tipo_servicio,
                        r.{fecha_campo} as fecha_atencion,
                        a.codigo_prestador as ips_asignada_codigo,
                        p_asig.razon_social as ips_asignada_nombre,
                        r.codigo_prestador as ips_atencion_codigo,
                        p_aten.razon_social as ips_atencion_nombre,
                        a.regimen,
                        a.municipio
                    FROM {table_name} r
                    INNER JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
                    LEFT JOIN prestadores p_asig ON SUBSTRING(a.codigo_prestador, 1, 10) = p_asig.codigo_habilitacion
                    LEFT JOIN prestadores p_aten ON SUBSTRING(r.codigo_prestador, 1, 10) = p_aten.codigo_habilitacion
                    WHERE SUBSTRING(a.codigo_prestador, 1, 10) = '{ips_code_base}'
                    AND SUBSTRING(r.codigo_prestador, 1, 10) != '{ips_code_base}'
                    {current_date_filter}
                    ORDER BY r.{fecha_campo} DESC
                """
                
                try:
                    df_temp = pd.read_sql(query, self.engine)
                    if len(df_temp) > 0:
                        all_data.append(df_temp)
                except Exception as e:
                    continue
            
            if not all_data:
                return {
                    'success': False,
                    'error': f'No se encontraron atenciones fuera de la IPS {ips_code} o no existe esa IPS'
                }
            
            df = pd.concat(all_data, ignore_index=True)
            
            if 'fecha_atencion' in df.columns:
                df['fecha_atencion'] = df['fecha_atencion'].astype(str)
                df = df.sort_values('fecha_atencion', ascending=False)
            
            stats = {
                'total_fuga': len(df),
                'pacientes_unicos': df['numero_identificacion'].nunique(),
                'ips_destino_unicos': df['ips_atencion_codigo'].nunique(),
                'por_tipo_servicio': df['tipo_servicio'].value_counts().to_dict(),
                'fecha_generacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return {
                'success': True,
                'data': df,
                'record_count': len(df),
                'stats': stats,
                'service_type': 'FUGA_IPS'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al generar reporte de fuga: {str(e)}'
            }
    
    def generate_cups_report(self, cups_code: str, regimen: str = None, ips_asignada_nombre: str = None, 
                              fecha_inicio: str = None, fecha_fin: str = None) -> dict:
        """
        Generar reporte de atenciones por código CUPS
        """
        try:
            ips_codigo = None
            ips_nombre_encontrado = None
            
            if ips_asignada_nombre:
                ips_query = f"""
                    SELECT codigo_habilitacion, razon_social 
                    FROM prestadores 
                    WHERE UPPER(razon_social) LIKE '%{ips_asignada_nombre.upper()}%'
                    LIMIT 1
                """
                df_ips = pd.read_sql(ips_query, self.engine)
                if len(df_ips) > 0:
                    ips_codigo = df_ips.iloc[0]['codigo_habilitacion']
                    ips_nombre_encontrado = df_ips.iloc[0]['razon_social']
            
            where_conditions = [f"r.codigo_consulta = '{cups_code}'"]
            
            if fecha_inicio:
                where_conditions.append(f"r.fecha_consulta >= '{fecha_inicio}'")
            if fecha_fin:
                where_conditions.append(f"r.fecha_consulta <= '{fecha_fin}'")
            if regimen:
                where_conditions.append(f"UPPER(a.regimen) = '{regimen.upper()}'")
            if ips_codigo:
                where_conditions.append(f"SUBSTRING(r.codigo_prestador, 1, 10) = '{ips_codigo}'")
            
            where_clause = " AND ".join(where_conditions)
            
            query = f"""
                SELECT 
                    r.numero_identificacion,
                    CONCAT(a.primer_nombre, ' ', COALESCE(a.segundo_nombre, ''), ' ', a.primer_apellido, ' ', COALESCE(a.segundo_apellido, '')) as nombre_paciente,
                    r.codigo_consulta as cups,
                    r.fecha_consulta,
                    r.diagnostico_principal,
                    r.diagnostico_relacionado1,
                    r.finalidad_consulta,
                    r.codigo_prestador as ips_atencion,
                    p_aten.razon_social as nombre_ips_atencion,
                    a.codigo_prestador as ips_asignada,
                    p_asig.razon_social as nombre_ips_asignada,
                    a.regimen,
                    a.municipio,
                    r.valor_consulta,
                    r.valor_cuota_moderadora,
                    r.valor_neto_pagar
                FROM rips_consultas r
                INNER JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
                LEFT JOIN prestadores p_aten ON SUBSTRING(r.codigo_prestador, 1, 10) = p_aten.codigo_habilitacion
                LEFT JOIN prestadores p_asig ON SUBSTRING(a.codigo_prestador, 1, 10) = p_asig.codigo_habilitacion
                WHERE {where_clause}
                ORDER BY r.fecha_consulta DESC
            """
            
            df = pd.read_sql(query, self.engine)
            
            if len(df) == 0:
                filtros_aplicados = []
                if regimen:
                    filtros_aplicados.append(f"régimen {regimen}")
                if ips_asignada_nombre:
                    if ips_nombre_encontrado:
                        filtros_aplicados.append(f"IPS '{ips_nombre_encontrado}'")
                    else:
                        filtros_aplicados.append(f"IPS '{ips_asignada_nombre}' (no encontrada)")
                if fecha_inicio or fecha_fin:
                    filtros_aplicados.append(f"período {fecha_inicio or 'inicio'} a {fecha_fin or 'fin'}")
                
                return {
                    'success': False,
                    'error': f'No se encontraron atenciones con CUPS {cups_code}' + 
                             (f' con filtros: {", ".join(filtros_aplicados)}' if filtros_aplicados else '')
                }
            
            if 'ips_asignada' in df.columns and 'ips_atencion' in df.columns:
                df['atendido_en_ips_asignada'] = df.apply(
                    lambda row: 'SÍ' if str(row['ips_asignada'])[:10] == str(row['ips_atencion'])[:10] else 'NO', 
                    axis=1
                )
            
            stats = {
                'total_registros': len(df),
                'cups_code': cups_code,
                'regimen_filtrado': regimen or 'TODOS',
                'ips_asignada_filtrada': ips_nombre_encontrado or 'TODAS',
                'periodo': f'{fecha_inicio} a {fecha_fin}' if fecha_inicio and fecha_fin else 'Sin restricción',
                'pacientes_unicos': df['numero_identificacion'].nunique() if 'numero_identificacion' in df.columns else 0,
                'municipios': df['municipio'].value_counts().to_dict() if 'municipio' in df.columns else {},
                'fecha_generacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            if 'atendido_en_ips_asignada' in df.columns:
                stats['atendidos_en_ips_asignada'] = len(df[df['atendido_en_ips_asignada'] == 'SÍ'])
                stats['atendidos_fuera_ips'] = len(df[df['atendido_en_ips_asignada'] == 'NO'])
            
            if 'valor_neto_pagar' in df.columns:
                stats['valor_total'] = float(df['valor_neto_pagar'].fillna(0).sum())
            
            return {
                'success': True,
                'data': df,
                'stats': stats,
                'record_count': len(df),
                'service_type': f'CUPS_{cups_code}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al generar reporte CUPS: {str(e)}'
            }
    
    def generate_contract_report(self, modalidad: str, prestador_nombre: str = None, 
                                  prestador_codigo: str = None,
                                  fecha_inicio: str = None, fecha_fin: str = None) -> dict:
        """
        Generar reporte de servicios por tipo de contrato (modalidad)
        Sin límite de registros - trae todos los datos
        
        Args:
            modalidad: Tipo de contrato (CAPITA, EVENTO, PAQUETE INTEGRAL, PGP)
            prestador_nombre: Nombre parcial del prestador (opcional)
            prestador_codigo: Código de habilitación del prestador (opcional, preferido)
            fecha_inicio: Fecha inicio en formato YYYY-MM-DD
            fecha_fin: Fecha fin en formato YYYY-MM-DD
        """
        try:
            prestador_codigos = None
            prestador_encontrado = None
            
            # Priorizar búsqueda por código si se proporciona
            if prestador_codigo:
                codigo_base = prestador_codigo[:10] if len(prestador_codigo) >= 10 else prestador_codigo
                prestador_codigos = [codigo_base]
                query = f"SELECT razon_social FROM prestadores WHERE codigo_habilitacion = '{codigo_base}'"
                df_pres = pd.read_sql(query, self.engine)
                prestador_encontrado = df_pres.iloc[0]['razon_social'] if len(df_pres) > 0 else f"Código {codigo_base}"
            
            elif prestador_nombre:
                # Buscar prestador por palabras clave
                palabras = prestador_nombre.upper().split()
                palabras_significativas = [p for p in palabras if len(p) > 2 and p not in ['DEL', 'DE', 'LA', 'EL', 'LOS', 'LAS', 'SOCIAL', 'ESTADO', 'ESE', 'E.S.E.']]
                
                # Construir query que busque en nombre_prestador O razon_social
                where_parts = " AND ".join([f"(UPPER(razon_social) LIKE '%{p}%' OR UPPER(COALESCE(nombre_prestador,'')) LIKE '%{p}%')" for p in palabras_significativas])
                
                # Primero buscar un prestador que coincida
                query = f"""
                    SELECT codigo_habilitacion, razon_social, nombre_prestador, nit 
                    FROM prestadores 
                    WHERE {where_parts}
                    LIMIT 1
                """
                df_pres = pd.read_sql(query, self.engine)
                
                if len(df_pres) > 0:
                    nit = df_pres.iloc[0].get('nit')
                    nombre_grupo = df_pres.iloc[0].get('nombre_prestador') or df_pres.iloc[0]['razon_social']
                    
                    # Si tiene NIT, buscar TODAS las sedes con el mismo NIT
                    if nit:
                        query_sedes = f"SELECT codigo_habilitacion FROM prestadores WHERE nit = '{nit}'"
                        df_sedes = pd.read_sql(query_sedes, self.engine)
                        prestador_codigos = df_sedes['codigo_habilitacion'].tolist()
                        num_sedes = len(prestador_codigos)
                        prestador_encontrado = f"{nombre_grupo} ({num_sedes} sedes)" if num_sedes > 1 else nombre_grupo
                    else:
                        prestador_codigos = [df_pres.iloc[0]['codigo_habilitacion']]
                        prestador_encontrado = df_pres.iloc[0]['razon_social']
                else:
                    return {
                        'success': False,
                        'error': f"No se encontró el prestador '{prestador_nombre}' en la base de datos. Verifique el nombre."
                    }
            else:
                prestador_codigos = None
            
            # Validar que el grupo de sedes tenga el contrato requerido
            if prestador_codigos and len(prestador_codigos) > 0:
                codigos_validacion = "', '".join([c[:10] for c in prestador_codigos])
                validate_query = f"""
                    SELECT COUNT(*) as cnt 
                    FROM contratos 
                    WHERE modalidad = '{modalidad.upper()}'
                    AND SUBSTRING(codigo_habilitacion, 1, 10) IN ('{codigos_validacion}')
                """
                df_validate = pd.read_sql(validate_query, self.engine)
                if df_validate.iloc[0]['cnt'] == 0:
                    return {
                        'success': False,
                        'error': f"El prestador '{prestador_encontrado or prestador_nombre}' no tiene contratos de tipo {modalidad.upper()}."
                    }
            
            # Construir filtro de prestador (uno o múltiples)
            prestador_filter = ""
            if prestador_codigos:
                # Solo incluir códigos de 10 dígitos válidos
                codigos_validos = [c for c in prestador_codigos if len(c) == 10]
                if len(codigos_validos) == 1:
                    prestador_filter = f"AND SUBSTRING(r.codigo_prestador, 1, 10) = '{codigos_validos[0]}'"
                elif len(codigos_validos) > 1:
                    codigos_str = "', '".join(codigos_validos)
                    prestador_filter = f"AND SUBSTRING(r.codigo_prestador, 1, 10) IN ('{codigos_str}')"
            
            # Construir query sin LIMIT
            # NOTA: Para grupos de sedes (mismo NIT), el contrato está en una sede pero los servicios
            # pueden estar en cualquier sede del grupo. Usamos LEFT JOIN con contratos para obtener
            # el número de contrato sin filtrar servicios de otras sedes.
            query = f"""
                SELECT DISTINCT
                    r.id as rips_id,
                    r.numero_identificacion,
                    CONCAT(a.primer_nombre, ' ', COALESCE(a.segundo_nombre, ''), ' ', a.primer_apellido, ' ', COALESCE(a.segundo_apellido, '')) as nombre_paciente,
                    r.codigo_consulta as cups,
                    r.fecha_consulta,
                    r.diagnostico_principal,
                    r.codigo_prestador as ips_atencion_codigo,
                    p.razon_social as ips_atencion,
                    a.codigo_prestador as ips_asignada_codigo,
                    pa.razon_social as ips_asignada,
                    r.numero_factura,
                    r.numero_autorizacion,
                    c.numero_contrato,
                    '{modalidad.upper()}' as modalidad,
                    a.regimen,
                    a.municipio,
                    r.valor_consulta,
                    r.valor_cuota_moderadora,
                    r.valor_neto_pagar
                FROM rips_consultas r
                INNER JOIN afiliados_completa a ON r.numero_identificacion = a.numero_identificacion
                LEFT JOIN prestadores p ON SUBSTRING(r.codigo_prestador, 1, 10) = p.codigo_habilitacion
                LEFT JOIN prestadores pa ON SUBSTRING(a.codigo_prestador, 1, 10) = pa.codigo_habilitacion
                LEFT JOIN contratos c ON SUBSTRING(r.codigo_prestador, 1, 10) = SUBSTRING(c.codigo_habilitacion, 1, 10)
                    AND c.modalidad = '{modalidad.upper()}'
                WHERE 1=1
                {prestador_filter}
                {"AND r.fecha_consulta >= '" + fecha_inicio + "'" if fecha_inicio else ""}
                {"AND r.fecha_consulta <= '" + fecha_fin + "'" if fecha_fin else ""}
                ORDER BY r.fecha_consulta ASC
            """
            
            df = pd.read_sql(query, self.engine)
            
            if len(df) == 0:
                filtros = [f"modalidad {modalidad}"]
                if prestador_nombre:
                    filtros.append(f"prestador '{prestador_encontrado or prestador_nombre}'")
                if fecha_inicio or fecha_fin:
                    filtros.append(f"período {fecha_inicio or 'inicio'} a {fecha_fin or 'fin'}")
                
                return {
                    'success': False,
                    'error': f'No se encontraron servicios con: {", ".join(filtros)}'
                }
            
            stats = {
                'total_registros': len(df),
                'modalidad': modalidad,
                'prestador': prestador_encontrado or 'TODOS',
                'periodo': f'{fecha_inicio} a {fecha_fin}' if fecha_inicio and fecha_fin else 'Sin restricción',
                'pacientes_unicos': df['numero_identificacion'].nunique(),
                'contratos_unicos': df['numero_contrato'].nunique() if 'numero_contrato' in df.columns else 0,
                'cups_unicos': df['cups'].nunique() if 'cups' in df.columns else 0,
                'fecha_generacion': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            if 'valor_neto_pagar' in df.columns:
                stats['valor_total'] = float(df['valor_neto_pagar'].fillna(0).sum())
            
            if 'regimen' in df.columns:
                stats['por_regimen'] = df['regimen'].value_counts().to_dict()
            
            return {
                'success': True,
                'data': df,
                'stats': stats,
                'record_count': len(df),
                'service_type': f'CONTRATO_{modalidad}'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al generar reporte de contratos: {str(e)}'
            }
    
    def get_patient_info(self, numero_identificacion: str) -> dict:
        """
        Obtener información del afiliado incluyendo su IPS asignada
        """
        try:
            query = f"""
                SELECT 
                    a.numero_identificacion,
                    a.tipo_identificacion,
                    a.primer_nombre,
                    a.segundo_nombre,
                    a.primer_apellido,
                    a.segundo_apellido,
                    a.codigo_prestador as codigo_ips_asignada,
                    p.razon_social as nombre_ips_asignada,
                    p.direccion as direccion_ips,
                    p.telefono as telefono_ips,
                    a.regimen,
                    a.municipio
                FROM afiliados_completa a
                LEFT JOIN prestadores p ON SUBSTRING(a.codigo_prestador, 1, 10) = p.codigo_habilitacion
                WHERE a.numero_identificacion = '{numero_identificacion}'
                LIMIT 1
            """
            
            df = pd.read_sql(query, self.engine)
            
            if len(df) == 0:
                return {
                    'success': False,
                    'error': f'No se encontró el afiliado con identificación {numero_identificacion}'
                }
            
            patient_info = df.iloc[0].to_dict()
            
            return {
                'success': True,
                'data': patient_info
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al buscar paciente: {str(e)}'
            }

    def get_cups_description(self, cups_code: str) -> dict:
        """
        Obtener la descripción de un código CUPS desde la base de datos
        """
        try:
            # Buscar en cups_codigos (tabla principal)
            query = f"""
                SELECT codigo_interno as codigo, descripcion
                FROM cups_codigos 
                WHERE codigo_interno = '{cups_code}'
                LIMIT 1
            """
            df = pd.read_sql(query, self.engine)
            
            if len(df) > 0:
                return {
                    'success': True,
                    'data': {
                        'codigo': df.iloc[0]['codigo'],
                        'descripcion': df.iloc[0]['descripcion']
                    }
                }
            
            # Si no está en cups_codigos, buscar en cups_odontologia
            query2 = f"""
                SELECT codigo_cups as codigo, servicio as descripcion
                FROM cups_odontologia 
                WHERE codigo_cups = '{cups_code}'
                LIMIT 1
            """
            df2 = pd.read_sql(query2, self.engine)
            
            if len(df2) > 0:
                return {
                    'success': True,
                    'data': {
                        'codigo': df2.iloc[0]['codigo'],
                        'descripcion': df2.iloc[0]['descripcion']
                    }
                }
            
            # Si no está en cups_descuentos
            query3 = f"""
                SELECT codigo, descripcion
                FROM cups_descuentos 
                WHERE codigo = '{cups_code}'
                LIMIT 1
            """
            df3 = pd.read_sql(query3, self.engine)
            
            if len(df3) > 0:
                return {
                    'success': True,
                    'data': {
                        'codigo': df3.iloc[0]['codigo'],
                        'descripcion': df3.iloc[0]['descripcion']
                    }
                }
            
            return {
                'success': False,
                'error': f'No se encontró el código CUPS {cups_code} en la base de datos'
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al buscar código CUPS: {str(e)}'
            }

    def search_cups_by_description(self, descripcion: str) -> dict:
        """
        Buscar códigos CUPS por descripción del procedimiento
        """
        try:
            # Limpiar y preparar términos de búsqueda
            terminos = descripcion.upper().split()
            
            # Construir condición LIKE para cada término
            likes = " AND ".join([f"UPPER(descripcion) LIKE '%{t}%'" for t in terminos])
            
            # Buscar en cups_codigos
            query1 = f"""
                SELECT codigo_interno as codigo, descripcion
                FROM cups_codigos 
                WHERE {likes}
                LIMIT 10
            """
            df1 = pd.read_sql(query1, self.engine)
            
            # Buscar en cups_odontologia
            likes_odon = " AND ".join([f"UPPER(servicio) LIKE '%{t}%'" for t in terminos])
            query2 = f"""
                SELECT codigo_cups as codigo, servicio as descripcion
                FROM cups_odontologia 
                WHERE {likes_odon}
                LIMIT 10
            """
            df2 = pd.read_sql(query2, self.engine)
            
            # Combinar resultados
            resultados = pd.concat([df1, df2]).drop_duplicates(subset=['codigo'])
            
            if len(resultados) > 0:
                return {
                    'success': True,
                    'data': {
                        'busqueda': descripcion,
                        'resultados': resultados.to_dict('records')
                    }
                }
            else:
                return {
                    'success': False,
                    'error': f'No se encontraron códigos CUPS para: {descripcion}'
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al buscar CUPS: {str(e)}'
            }

    def _find_prestador_codigo(self, prestador_nombre: str) -> dict:
        """
        Helper para buscar código de prestador por nombre
        """
        try:
            q_cod = f"""
                SELECT DISTINCT codigo_habilitacion, razon_social 
                FROM contratos 
                WHERE UPPER(razon_social) LIKE '%{prestador_nombre.upper()}%'
                LIMIT 1
            """
            df_cod = pd.read_sql(q_cod, self.engine)
            if len(df_cod) > 0:
                return {
                    'success': True,
                    'codigo': df_cod.iloc[0]['codigo_habilitacion'],
                    'nombre': df_cod.iloc[0]['razon_social']
                }
            else:
                return {
                    'success': False,
                    'error': f'No se encontró el prestador: {prestador_nombre}'
                }
        except Exception as e:
            return {
                'success': False,
                'error': f'Error buscando prestador: {str(e)}'
            }

    def get_atenciones_by_prestador(self, prestador_nombre: str = None, cups_codes: list = None, regimen: str = None) -> dict:
        """
        Obtener atenciones de rips_consultas filtradas por prestador, CUPS y régimen
        """
        try:
            # Buscar codigo del prestador
            codigo_prestador = None
            nombre_prestador = prestador_nombre
            
            if prestador_nombre:
                q_cod = f"""
                    SELECT DISTINCT codigo_habilitacion, razon_social 
                    FROM contratos 
                    WHERE UPPER(razon_social) LIKE '%{prestador_nombre.upper()}%'
                    LIMIT 1
                """
                df_cod = pd.read_sql(q_cod, self.engine)
                if len(df_cod) > 0:
                    codigo_prestador = df_cod.iloc[0]['codigo_habilitacion']
                    nombre_prestador = df_cod.iloc[0]['razon_social']
            
            if not codigo_prestador:
                return {
                    'success': False,
                    'error': f'No se encontró el prestador: {prestador_nombre}'
                }
            
            # Construir query base
            cod_10 = codigo_prestador[:10] if len(codigo_prestador) >= 10 else codigo_prestador
            
            # Si hay regimen, hacer join con afiliados_completa
            if regimen:
                where_regimen = f"AND UPPER(a.regimen) LIKE '%{regimen.upper()}%'"
                query = f"""
                    SELECT 
                        c.codigo_consulta,
                        COUNT(*) as total_atenciones,
                        COUNT(DISTINCT c.numero_identificacion) as pacientes_unicos,
                        SUM(c.valor_consulta) as valor_total
                    FROM rips_consultas c
                    INNER JOIN afiliados_completa a ON c.numero_identificacion = a.numero_identificacion
                    WHERE c.codigo_prestador LIKE '{cod_10}%'
                    {where_regimen}
                    {'AND c.codigo_consulta IN (' + ','.join([f"'{c}'" for c in cups_codes]) + ')' if cups_codes else ''}
                    GROUP BY c.codigo_consulta
                    ORDER BY total_atenciones DESC
                """
            else:
                query = f"""
                    SELECT 
                        c.codigo_consulta,
                        COUNT(*) as total_atenciones,
                        COUNT(DISTINCT c.numero_identificacion) as pacientes_unicos,
                        SUM(c.valor_consulta) as valor_total
                    FROM rips_consultas c
                    WHERE c.codigo_prestador LIKE '{cod_10}%'
                    {'AND c.codigo_consulta IN (' + ','.join([f"'{c}'" for c in cups_codes]) + ')' if cups_codes else ''}
                    GROUP BY c.codigo_consulta
                    ORDER BY total_atenciones DESC
                    LIMIT 20
                """
            
            df = pd.read_sql(query, self.engine)
            
            # Obtener descripciones de CUPS
            resultados = []
            for _, row in df.iterrows():
                cups_desc = self.get_cups_description(row['codigo_consulta'])
                desc = cups_desc['data']['descripcion'] if cups_desc['success'] else 'Sin descripción'
                resultados.append({
                    'codigo': row['codigo_consulta'],
                    'descripcion': desc[:60] + '...' if len(desc) > 60 else desc,
                    'atenciones': int(row['total_atenciones']),
                    'pacientes': int(row['pacientes_unicos']),
                    'valor': float(row['valor_total'] or 0)
                })
            
            return {
                'success': True,
                'data': {
                    'prestador': nombre_prestador,
                    'codigo_prestador': codigo_prestador,
                    'regimen_filtro': regimen,
                    'cups_filtro': cups_codes,
                    'total_atenciones': sum(r['atenciones'] for r in resultados),
                    'resultados': resultados
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al buscar atenciones: {str(e)}'
            }
    
    def get_atenciones_by_prestador_compare(self, prestador_nombre: str, cups_codes: list = None) -> dict:
        """
        Obtener atenciones comparando ambos regímenes (subsidiado y contributivo)
        """
        try:
            # Buscar el prestador
            lookup = self._find_prestador_codigo(prestador_nombre)
            if not lookup['success']:
                return lookup
            
            codigo_prestador = lookup['codigo']
            nombre_prestador = lookup['nombre']
            cod_10 = codigo_prestador[:10]
            
            # Query que agrupa por régimen - busca en CONSULTAS y PROCEDIMIENTOS
            cups_filter_consultas = ""
            cups_filter_procedimientos = ""
            if cups_codes:
                cups_list = ",".join([f"'{c}'" for c in cups_codes])
                cups_filter_consultas = f"AND c.codigo_consulta IN ({cups_list})"
                cups_filter_procedimientos = f"AND p.codigo_procedimiento IN ({cups_list})"
            
            query = f"""
                SELECT regimen, codigo_cups, SUM(total_atenciones) as total_atenciones, 
                       SUM(pacientes_unicos) as pacientes_unicos, SUM(valor_total) as valor_total
                FROM (
                    SELECT 
                        a.regimen,
                        c.codigo_consulta as codigo_cups,
                        COUNT(*) as total_atenciones,
                        COUNT(DISTINCT c.numero_identificacion) as pacientes_unicos,
                        SUM(c.valor_consulta) as valor_total
                    FROM rips_consultas c
                    INNER JOIN afiliados_completa a ON c.numero_identificacion = a.numero_identificacion
                    WHERE c.codigo_prestador LIKE '{cod_10}%'
                    {cups_filter_consultas}
                    GROUP BY a.regimen, c.codigo_consulta
                    
                    UNION ALL
                    
                    SELECT 
                        a.regimen,
                        p.codigo_procedimiento as codigo_cups,
                        COUNT(*) as total_atenciones,
                        COUNT(DISTINCT p.numero_identificacion) as pacientes_unicos,
                        SUM(p.valor_procedimiento) as valor_total
                    FROM rips_procedimientos p
                    INNER JOIN afiliados_completa a ON p.numero_identificacion = a.numero_identificacion
                    WHERE p.codigo_prestador LIKE '{cod_10}%'
                    {cups_filter_procedimientos}
                    GROUP BY a.regimen, p.codigo_procedimiento
                ) combined
                GROUP BY regimen, codigo_cups
                ORDER BY regimen, total_atenciones DESC
            """
            
            df = pd.read_sql(query, self.engine)
            
            # Organizar resultados por régimen
            por_regimen = {}
            for regimen in df['regimen'].unique():
                df_reg = df[df['regimen'] == regimen]
                items = []
                for _, row in df_reg.iterrows():
                    cups_desc = self.get_cups_description(row['codigo_cups'])
                    desc = cups_desc['data']['descripcion'] if cups_desc['success'] else 'Sin descripción'
                    items.append({
                        'codigo': row['codigo_cups'],
                        'descripcion': desc[:60] + '...' if len(desc) > 60 else desc,
                        'atenciones': int(row['total_atenciones']),
                        'pacientes': int(row['pacientes_unicos']),
                        'valor': float(row['valor_total'] or 0)
                    })
                por_regimen[regimen] = {
                    'total': sum(i['atenciones'] for i in items),
                    'pacientes': sum(i['pacientes'] for i in items),
                    'valor': sum(i['valor'] for i in items),
                    'cups': items[:10]  # Top 10 CUPS por régimen
                }
            
            return {
                'success': True,
                'data': {
                    'prestador': nombre_prestador,
                    'codigo_prestador': codigo_prestador,
                    'cups_filtro': cups_codes,
                    'por_regimen': por_regimen,
                    'total_atenciones': sum(r['total'] for r in por_regimen.values())
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al comparar atenciones: {str(e)}'
            }

    def get_invoice_stats(self) -> dict:
        """
        Obtener estadísticas generales de facturas
        """
        try:
            # Estadísticas generales
            query = """
                SELECT 
                    COUNT(*) as total_facturas,
                    COUNT(DISTINCT razon_social) as prestadores_unicos,
                    SUM(valor_factura) as valor_total_facturado,
                    SUM(total_glosas) as total_glosas,
                    SUM(total_pagar) as total_a_pagar,
                    SUM(valor_factura) - SUM(COALESCE(total_glosas, 0)) as valor_neto
                FROM facturas_radicadas
            """
            stats = pd.read_sql(query, self.engine)
            
            # Por estado
            estados_query = """
                SELECT 
                    COALESCE(estado_factura_conciliacion, 'Sin estado') as estado, 
                    COUNT(*) as cantidad,
                    SUM(valor_factura) as valor
                FROM facturas_radicadas 
                GROUP BY estado_factura_conciliacion
                ORDER BY valor DESC
            """
            estados = pd.read_sql(estados_query, self.engine)
            
            # Top prestadores
            top_query = """
                SELECT 
                    razon_social as prestador, 
                    COUNT(*) as facturas, 
                    SUM(valor_factura) as total_facturado,
                    SUM(total_glosas) as glosas
                FROM facturas_radicadas 
                GROUP BY razon_social 
                ORDER BY total_facturado DESC 
                LIMIT 10
            """
            top_prestadores = pd.read_sql(top_query, self.engine)
            
            return {
                'success': True,
                'data': {
                    'resumen': stats.iloc[0].to_dict(),
                    'por_estado': estados.to_dict('records'),
                    'top_prestadores': top_prestadores.to_dict('records')
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al obtener estadísticas de facturas: {str(e)}'
            }

    def get_invoice_by_number(self, numero_factura: str) -> dict:
        """
        Obtener información de una factura específica
        """
        try:
            query = f"""
                SELECT 
                    numero_radicacion,
                    factura,
                    razon_social as prestador,
                    tipo_regimen,
                    modalidad_contrato,
                    valor_factura,
                    total_glosas,
                    total_pagar,
                    estado_factura_conciliacion as estado,
                    estado_tecnica,
                    estado_medica,
                    fecha_radicado,
                    numero_contrato
                FROM facturas_radicadas 
                WHERE factura LIKE '%{numero_factura}%' 
                   OR numero_radicacion LIKE '%{numero_factura}%'
                LIMIT 10
            """
            df = pd.read_sql(query, self.engine)
            
            if len(df) == 0:
                return {
                    'success': False,
                    'error': f'No se encontró factura con número {numero_factura}'
                }
            
            return {
                'success': True,
                'data': df.to_dict('records'),
                'record_count': len(df)
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al buscar factura: {str(e)}'
            }

    def get_glosa_summary(self, prestador_nombre: str = None) -> dict:
        """
        Obtener resumen de glosas, opcionalmente filtrado por prestador
        """
        try:
            # Construir filtro de prestador si se proporciona
            prestador_filter = ""
            if prestador_nombre:
                prestador_filter = f"AND UPPER(razon_social) LIKE '%{prestador_nombre.upper()}%'"
            
            query = f"""
                SELECT 
                    COUNT(*) as facturas_con_glosa,
                    SUM(total_glosas) as total_glosas,
                    AVG(total_glosas) as promedio_glosa,
                    MAX(total_glosas) as glosa_maxima
                FROM facturas_radicadas
                WHERE total_glosas > 0
                {prestador_filter}
            """
            glosas = pd.read_sql(query, self.engine)
            
            # Si hay filtro de prestador, obtener el nombre exacto
            prestador_info = None
            if prestador_nombre:
                prest_query = f"""
                    SELECT DISTINCT razon_social, 
                           COUNT(*) as facturas,
                           SUM(total_glosas) as total_glosas
                    FROM facturas_radicadas 
                    WHERE UPPER(razon_social) LIKE '%{prestador_nombre.upper()}%'
                    AND total_glosas > 0
                    GROUP BY razon_social
                """
                prest_df = pd.read_sql(prest_query, self.engine)
                if len(prest_df) > 0:
                    prestador_info = prest_df.to_dict('records')
            
            # Top glosas por prestador (solo si no hay filtro específico)
            if not prestador_nombre:
                top_glosas = pd.read_sql("""
                    SELECT 
                        razon_social as prestador,
                        SUM(total_glosas) as total_glosas,
                        COUNT(*) as facturas
                    FROM facturas_radicadas
                    WHERE total_glosas > 0
                    GROUP BY razon_social
                    ORDER BY total_glosas DESC
                    LIMIT 10
                """, self.engine)
            else:
                top_glosas = pd.DataFrame()
            
            result_data = {
                'resumen': glosas.iloc[0].to_dict(),
                'prestador_filtro': prestador_nombre
            }
            
            if prestador_info:
                result_data['prestador_detalle'] = prestador_info
            
            if not top_glosas.empty:
                result_data['top_glosas_prestador'] = top_glosas.to_dict('records')
            
            return {
                'success': True,
                'data': result_data
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al obtener resumen de glosas: {str(e)}'
            }

    def get_rips_facturas_by_prestador(self, prestador_nombre: str = None, codigo_prestador: str = None) -> dict:
        """
        Obtener facturas de rips_facturas por prestador (usando codigo o nombre)
        """
        try:
            # Si se proporciona nombre, buscar el codigo en contratos
            if prestador_nombre and not codigo_prestador:
                q_cod = f"""
                    SELECT DISTINCT codigo_habilitacion 
                    FROM contratos 
                    WHERE UPPER(razon_social) LIKE '%{prestador_nombre.upper()}%'
                """
                df_cod = pd.read_sql(q_cod, self.engine)
                if len(df_cod) > 0:
                    codigo_prestador = df_cod.iloc[0]['codigo_habilitacion']
            
            if not codigo_prestador:
                return {
                    'success': False,
                    'error': f'No se encontró el prestador {prestador_nombre}'
                }
            
            # Buscar en rips_facturas
            # Probar con diferentes longitudes del codigo
            cod_12 = codigo_prestador
            cod_10 = codigo_prestador[:10] if len(codigo_prestador) >= 10 else codigo_prestador
            
            query = f"""
                SELECT 
                    COUNT(*) as total_facturas,
                    SUM(valor_neto) as valor_total,
                    SUM(valor_total_copago) as total_copagos,
                    SUM(valor_total_comision) as total_comision,
                    SUM(valor_total_descuento) as total_descuento
                FROM rips_facturas 
                WHERE codigo_prestador LIKE '{cod_10}%'
            """
            df = pd.read_sql(query, self.engine)
            
            # Obtener nombre del prestador
            q_nombre = f"""
                SELECT DISTINCT razon_social 
                FROM contratos 
                WHERE codigo_habilitacion LIKE '{cod_10}%'
                LIMIT 1
            """
            df_nombre = pd.read_sql(q_nombre, self.engine)
            nombre_prestador = df_nombre.iloc[0]['razon_social'] if len(df_nombre) > 0 else codigo_prestador
            
            return {
                'success': True,
                'data': {
                    'prestador': nombre_prestador,
                    'codigo': codigo_prestador,
                    'resumen': df.iloc[0].to_dict()
                }
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': f'Error al buscar facturas RIPS: {str(e)}'
            }


# Instancia global del generador de reportes
report_generator = ReportGenerator()
