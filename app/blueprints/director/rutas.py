from flask import render_template, request, make_response
from flask_login import login_required
from app.blueprints.director import bp
from app.utils.decoradores import requiere_rol
from app.extensions import db
from app.models.cita import Cita
from app.models.atencion import Atencion
from app.models.paciente import Paciente
from app.models.psicologo import Psicologo
from app.models.pago import Pago
from app.models.usuario import Usuario
from app.models.consultorio import Consultorio
from datetime import datetime, timedelta
from collections import defaultdict
import json
from app.utils.exportar import exportar_excel, exportar_pdf

def _rango_fechas():
    """Obtiene rango de fechas desde los parámetros GET o usa el mes actual."""
    hoy   = datetime.utcnow().date()
    desde = request.args.get('desde', hoy.replace(day=1).isoformat())
    hasta = request.args.get('hasta', hoy.isoformat())
    try:
        desde_dt = datetime.strptime(desde, '%Y-%m-%d')
        hasta_dt = datetime.strptime(hasta, '%Y-%m-%d')
    except ValueError:
        desde_dt = datetime(hoy.year, hoy.month, 1)
        hasta_dt = datetime.utcnow()
    # hasta incluye todo el día
    hasta_dt = hasta_dt.replace(hour=23, minute=59, second=59)
    return desde_dt, hasta_dt, desde, hasta

# ── Dashboard principal ────────────────────────────────────────────────────
@bp.route('/dashboard')
@login_required
@requiere_rol('director', 'administrador')
def dashboard():
    hoy = datetime.utcnow().date()
    mes = hoy.replace(day=1)

    total_citas       = Cita.query.count()
    citas_mes         = Cita.query.filter(
                            db.func.date(Cita.fecha_hora) >= mes).count()
    total_atenciones  = Atencion.query.count()
    total_pacientes   = Paciente.query.filter_by(activo=True).count()
    total_psicologos  = Psicologo.query.filter_by(activo=True).count()
    ingresos_total    = db.session.query(db.func.sum(Pago.monto))\
                                   .filter_by(estado='pagado').scalar() or 0
    ingresos_mes      = db.session.query(db.func.sum(Pago.monto))\
                                   .filter(Pago.estado == 'pagado',
                                           Pago.fecha_pago >= mes).scalar() or 0

    estados = ['pendiente', 'confirmada', 'completada', 'cancelada', 'no_asistio']
    citas_por_estado  = {e: Cita.query.filter_by(estado=e).count() for e in estados}

    psicologos        = Psicologo.query.filter_by(activo=True).all()
    citas_por_psi     = [{'nombre': p.usuario.nombre_completo(),
                          'total': Cita.query.filter_by(psicologo_id=p.id).count()}
                         for p in psicologos]

    # Citas últimos 7 días
    citas_7dias = []
    labels_7dias = []
    for i in range(6, -1, -1):
        dia = hoy - timedelta(days=i)
        total_dia = Cita.query.filter(
            db.func.date(Cita.fecha_hora) == dia).count()
        citas_7dias.append(total_dia)
        labels_7dias.append(dia.strftime('%d/%m'))

    # Tasa de asistencia
    completadas  = citas_por_estado.get('completada', 0)
    no_asistio   = citas_por_estado.get('no_asistio', 0)
    base_asist   = completadas + no_asistio
    tasa_asist   = round((completadas / base_asist * 100), 1) if base_asist > 0 else 0

    return render_template('director/dashboard.html',
        total_citas=total_citas, citas_mes=citas_mes,
        total_atenciones=total_atenciones, total_pacientes=total_pacientes,
        total_psicologos=total_psicologos, ingresos_total=ingresos_total,
        ingresos_mes=ingresos_mes, citas_por_estado=citas_por_estado,
        citas_por_psi=citas_por_psi, citas_7dias=citas_7dias,
        labels_7dias=labels_7dias, tasa_asist=tasa_asist, hoy=hoy)

# ── Reporte de citas ───────────────────────────────────────────────────────
@bp.route('/reportes/citas')
@login_required
@requiere_rol('director', 'administrador')
def reporte_citas():
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()
    psicologos   = Psicologo.query.filter_by(activo=True).all()
    psicologo_id = request.args.get('psicologo_id', '')
    estado_fil   = request.args.get('estado', '')
    tipo_fil     = request.args.get('tipo', '')

    query = Cita.query.filter(
        Cita.fecha_hora >= desde_dt,
        Cita.fecha_hora <= hasta_dt
    )
    if psicologo_id:
        query = query.filter_by(psicologo_id=int(psicologo_id))
    if estado_fil:
        query = query.filter_by(estado=estado_fil)
    if tipo_fil:
        query = query.filter_by(tipo=tipo_fil)

    citas = query.order_by(Cita.fecha_hora.desc()).all()

    # Métricas del rango
    total        = len(citas)
    completadas  = sum(1 for c in citas if c.estado == 'completada')
    canceladas   = sum(1 for c in citas if c.estado == 'cancelada')
    no_asistio   = sum(1 for c in citas if c.estado == 'no_asistio')
    tasa_asist   = round(completadas / (completadas + no_asistio) * 100, 1) \
                   if (completadas + no_asistio) > 0 else 0

    # Agrupación por día para gráfica
    por_dia = defaultdict(int)
    for c in citas:
        por_dia[c.fecha_hora.strftime('%d/%m')] += 1
    labels_dias  = list(por_dia.keys())
    datos_dias   = list(por_dia.values())

    # Agrupación por psicólogo
    por_psi = defaultdict(int)
    for c in citas:
        por_psi[c.psicologo.usuario.nombre_completo()] += 1
    labels_psi  = list(por_psi.keys())
    datos_psi   = list(por_psi.values())

    return render_template('director/reportes/citas.html',
        citas=citas, desde=desde, hasta=hasta,
        psicologos=psicologos, psicologo_id=psicologo_id,
        estado_fil=estado_fil, tipo_fil=tipo_fil,
        total=total, completadas=completadas,
        canceladas=canceladas, no_asistio=no_asistio,
        tasa_asist=tasa_asist,
        labels_dias=json.dumps(labels_dias),
        datos_dias=json.dumps(datos_dias),
        labels_psi=json.dumps(labels_psi),
        datos_psi=json.dumps(datos_psi))

# ── Reporte de ingresos ────────────────────────────────────────────────────
@bp.route('/reportes/ingresos')
@login_required
@requiere_rol('director', 'administrador')
def reporte_ingresos():
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()

    pagos = Pago.query.filter(
        Pago.registrado_en >= desde_dt,
        Pago.registrado_en <= hasta_dt
    ).order_by(Pago.registrado_en.desc()).all()

    total_ingresado  = sum(p.monto for p in pagos if p.estado == 'pagado')
    total_pendiente  = sum(p.monto for p in pagos if p.estado == 'pendiente')
    total_anulado    = sum(p.monto for p in pagos if p.estado == 'anulado')
    cant_pagados     = sum(1 for p in pagos if p.estado == 'pagado')

    # Por método de pago
    por_metodo = defaultdict(float)
    for p in pagos:
        if p.estado == 'pagado':
            por_metodo[p.metodo] += p.monto
    labels_metodo = list(por_metodo.keys())
    datos_metodo  = [round(v, 2) for v in por_metodo.values()]

    # Ingresos por día
    por_dia = defaultdict(float)
    for p in pagos:
        if p.estado == 'pagado' and p.fecha_pago:
            por_dia[p.fecha_pago.strftime('%d/%m')] += p.monto
    labels_dias  = list(por_dia.keys())
    datos_dias   = [round(v, 2) for v in por_dia.values()]

    # Por psicólogo (a través de la cita)
    por_psi = defaultdict(float)
    for p in pagos:
        if p.estado == 'pagado' and p.cita:
            nombre = p.cita.psicologo.usuario.nombre_completo()
            por_psi[nombre] += p.monto
    labels_psi  = list(por_psi.keys())
    datos_psi   = [round(v, 2) for v in por_psi.values()]

    import json
    return render_template('director/reportes/ingresos.html',
        pagos=pagos, desde=desde, hasta=hasta,
        total_ingresado=total_ingresado,
        total_pendiente=total_pendiente,
        total_anulado=total_anulado,
        cant_pagados=cant_pagados,
        labels_metodo=json.dumps(labels_metodo),
        datos_metodo=json.dumps(datos_metodo),
        labels_dias=json.dumps(labels_dias),
        datos_dias=json.dumps(datos_dias),
        labels_psi=json.dumps(labels_psi),
        datos_psi=json.dumps(datos_psi))

# ── Reporte de psicólogos ──────────────────────────────────────────────────
@bp.route('/reportes/psicologos')
@login_required
@requiere_rol('director', 'administrador')
def reporte_psicologos():
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()
    psicologos = Psicologo.query.filter_by(activo=True).all()

    datos = []
    for p in psicologos:
        citas_rango = Cita.query.filter(
            Cita.psicologo_id == p.id,
            Cita.fecha_hora  >= desde_dt,
            Cita.fecha_hora  <= hasta_dt
        ).all()
        completadas = sum(1 for c in citas_rango if c.estado == 'completada')
        canceladas  = sum(1 for c in citas_rango if c.estado == 'cancelada')
        no_asistio  = sum(1 for c in citas_rango if c.estado == 'no_asistio')
        ingresos    = db.session.query(db.func.sum(Pago.monto)).join(Cita).filter(
            Cita.psicologo_id == p.id,
            Pago.estado == 'pagado',
            Pago.registrado_en >= desde_dt,
            Pago.registrado_en <= hasta_dt
        ).scalar() or 0
        pacientes_unicos = db.session.query(Cita.paciente_id).filter(
            Cita.psicologo_id == p.id
        ).distinct().count()
        base    = completadas + no_asistio
        tasa    = round(completadas / base * 100, 1) if base > 0 else 0

        datos.append({
            'psicologo':        p,
            'total_citas':      len(citas_rango),
            'completadas':      completadas,
            'canceladas':       canceladas,
            'no_asistio':       no_asistio,
            'ingresos':         round(ingresos, 2),
            'pacientes_unicos': pacientes_unicos,
            'tasa_asistencia':  tasa
        })

    # Ordenar por total de citas descendente
    datos.sort(key=lambda x: x['total_citas'], reverse=True)

    import json
    labels_psi   = [d['psicologo'].usuario.nombre_completo() for d in datos]
    datos_citas  = [d['total_citas'] for d in datos]
    datos_ingr   = [d['ingresos'] for d in datos]

    return render_template('director/reportes/psicologos.html',
        datos=datos, desde=desde, hasta=hasta,
        labels_psi=json.dumps(labels_psi),
        datos_citas=json.dumps(datos_citas),
        datos_ingr=json.dumps(datos_ingr))

# ── Reporte de pacientes ───────────────────────────────────────────────────
@bp.route('/reportes/pacientes')
@login_required
@requiere_rol('director', 'administrador')
def reporte_pacientes():
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()

    pacientes = Paciente.query.join(Usuario).filter(Usuario.activo == True).all()

    datos = []
    for p in pacientes:
        citas_total = Cita.query.filter_by(paciente_id=p.id).count()
        ultima_cita = Cita.query.filter_by(paciente_id=p.id)\
                                .order_by(Cita.fecha_hora.desc()).first()
        total_pagado = db.session.query(db.func.sum(Pago.monto)).filter_by(
            paciente_id=p.id, estado='pagado').scalar() or 0
        datos.append({
            'paciente':     p,
            'citas_total':  citas_total,
            'ultima_cita':  ultima_cita,
            'total_pagado': round(total_pagado, 2)
        })

    datos.sort(key=lambda x: x['citas_total'], reverse=True)

    # Por género
    import json
    generos = defaultdict(int)
    for p in pacientes:
        generos[p.genero or 'no especificado'] += 1
    labels_gen  = list(generos.keys())
    datos_gen   = list(generos.values())

    # Nuevos pacientes por mes (últimos 6 meses)
    hoy = datetime.utcnow().date()
    labels_meses = []
    datos_meses  = []
    for i in range(5, -1, -1):
        mes_ini = (hoy.replace(day=1) - timedelta(days=i * 30)).replace(day=1)
        if i == 0:
            mes_fin = hoy
        else:
            mes_fin = (mes_ini.replace(day=28) + timedelta(days=4)).replace(day=1)
        count = Paciente.query.join(Usuario).filter(
            db.func.date(Usuario.creado_en) >= mes_ini,
            db.func.date(Usuario.creado_en) <  mes_fin
        ).count()
        labels_meses.append(mes_ini.strftime('%b %Y'))
        datos_meses.append(count)

    return render_template('director/reportes/pacientes.html',
        datos=datos, desde=desde, hasta=hasta,
        labels_gen=json.dumps(labels_gen),
        datos_gen=json.dumps(datos_gen),
        labels_meses=json.dumps(labels_meses),
        datos_meses=json.dumps(datos_meses))   

# ── Exportar reporte de citas ──────────────────────────────────────────────
@bp.route('/exportar/citas/<formato>')
@login_required
@requiere_rol('director', 'administrador')
def exportar_citas(formato):
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()
    psicologo_id = request.args.get('psicologo_id', '')
    estado_fil   = request.args.get('estado', '')

    query = Cita.query.filter(
        Cita.fecha_hora >= desde_dt,
        Cita.fecha_hora <= hasta_dt
    )
    if psicologo_id:
        query = query.filter_by(psicologo_id=int(psicologo_id))
    if estado_fil:
        query = query.filter_by(estado=estado_fil)
    citas = query.order_by(Cita.fecha_hora.desc()).all()

    encabezados = ['#', 'Paciente', 'Psicólogo', 'Consultorio',
                   'Fecha', 'Hora', 'Tipo', 'Estado', 'Pago Bs.']
    filas = []
    for c in citas:
        filas.append([
            c.id,
            c.paciente.usuario.nombre_completo(),
            c.psicologo.usuario.nombre_completo(),
            c.consultorio.nombre if c.consultorio else '—',
            c.fecha_hora.strftime('%d/%m/%Y'),
            c.fecha_hora.strftime('%H:%M'),
            c.tipo.replace('_', ' '),
            c.estado.replace('_', ' '),
            c.pago.monto if c.pago else 0
        ])

    completadas = sum(1 for c in citas if c.estado == 'completada')
    canceladas  = sum(1 for c in citas if c.estado == 'cancelada')
    total_bs    = sum(c.pago.monto for c in citas if c.pago)
    totales = ['', f'Total: {len(citas)}', '', '', '', '',
               f'Completadas: {completadas}',
               f'Canceladas: {canceladas}',
               total_bs]

    nombre   = f'reporte_citas_{desde}_{hasta}'
    subtitulo = f'Período: {desde} al {hasta}'

    if formato == 'excel':
        return exportar_excel(nombre, [{
            'titulo': 'Citas',
            'titulo_largo': f'Reporte de Citas — {subtitulo}',
            'encabezados': encabezados,
            'filas': filas,
            'totales': totales
        }])
    return exportar_pdf(nombre, 'Reporte de Citas', subtitulo,
                        encabezados, filas, totales, 'landscape')


# ── Exportar reporte de ingresos ───────────────────────────────────────────
@bp.route('/exportar/ingresos/<formato>')
@login_required
@requiere_rol('director', 'administrador')
def exportar_ingresos(formato):
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()

    pagos = Pago.query.filter(
        Pago.registrado_en >= desde_dt,
        Pago.registrado_en <= hasta_dt
    ).order_by(Pago.registrado_en.desc()).all()

    encabezados = ['#', 'Paciente', 'Cita #', 'Fecha Cita',
                   'Monto Bs.', 'Método', 'Estado', 'Referencia', 'Fecha Pago']
    filas = []
    for p in pagos:
        filas.append([
            p.id,
            p.paciente.usuario.nombre_completo(),
            p.cita_id,
            p.cita.fecha_hora.strftime('%d/%m/%Y'),
            p.monto,
            p.metodo,
            p.estado,
            p.referencia or '—',
            p.fecha_pago.strftime('%d/%m/%Y %H:%M') if p.fecha_pago else '—'
        ])

    total_pag  = sum(p.monto for p in pagos if p.estado == 'pagado')
    total_pend = sum(p.monto for p in pagos if p.estado == 'pendiente')
    totales    = ['', f'Pagados: {sum(1 for p in pagos if p.estado=="pagado")}',
                  '', '', total_pag, '',
                  f'Pendiente: Bs.{total_pend:.2f}', '', '']

    nombre    = f'reporte_ingresos_{desde}_{hasta}'
    subtitulo = f'Período: {desde} al {hasta}'

    if formato == 'excel':
        return exportar_excel(nombre, [{
            'titulo': 'Ingresos',
            'titulo_largo': f'Reporte de Ingresos — {subtitulo}',
            'encabezados': encabezados,
            'filas': filas,
            'totales': totales
        }])
    return exportar_pdf(nombre, 'Reporte de Ingresos', subtitulo,
                        encabezados, filas, totales, 'landscape')


# ── Exportar reporte de psicólogos ─────────────────────────────────────────
@bp.route('/exportar/psicologos/<formato>')
@login_required
@requiere_rol('director', 'administrador')
def exportar_psicologos(formato):
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()
    psicologos = Psicologo.query.filter_by(activo=True).all()

    encabezados = ['Psicólogo', 'Especialidad', 'Total Citas',
                   'Completadas', 'Canceladas', 'No Asistió',
                   'Pacientes Únicos', 'Tasa Asist. %', 'Ingresos Bs.']
    filas   = []
    t_citas = t_comp = t_canc = t_noas = t_ingr = 0

    for p in psicologos:
        citas_rango = Cita.query.filter(
            Cita.psicologo_id == p.id,
            Cita.fecha_hora  >= desde_dt,
            Cita.fecha_hora  <= hasta_dt
        ).all()
        completadas = sum(1 for c in citas_rango if c.estado == 'completada')
        canceladas  = sum(1 for c in citas_rango if c.estado == 'cancelada')
        no_asistio  = sum(1 for c in citas_rango if c.estado == 'no_asistio')
        ingresos    = db.session.query(db.func.sum(Pago.monto)).join(Cita).filter(
            Cita.psicologo_id == p.id,
            Pago.estado == 'pagado',
            Pago.registrado_en >= desde_dt,
            Pago.registrado_en <= hasta_dt
        ).scalar() or 0
        pac_unicos  = db.session.query(Cita.paciente_id).filter(
            Cita.psicologo_id == p.id).distinct().count()
        base  = completadas + no_asistio
        tasa  = round(completadas / base * 100, 1) if base > 0 else 0
        total = len(citas_rango)

        filas.append([
            p.usuario.nombre_completo(),
            p.especialidad or '—',
            total, completadas, canceladas,
            no_asistio, pac_unicos,
            f'{tasa}%', round(ingresos, 2)
        ])
        t_citas += total; t_comp += completadas
        t_canc  += canceladas; t_noas += no_asistio
        t_ingr  += ingresos

    totales   = ['TOTAL', '', t_citas, t_comp, t_canc,
                 t_noas, '', '', round(t_ingr, 2)]
    nombre    = f'reporte_psicologos_{desde}_{hasta}'
    subtitulo = f'Período: {desde} al {hasta}'

    if formato == 'excel':
        return exportar_excel(nombre, [{
            'titulo': 'Psicólogos',
            'titulo_largo': f'Reporte de Psicólogos — {subtitulo}',
            'encabezados': encabezados,
            'filas': filas,
            'totales': totales
        }])
    return exportar_pdf(nombre, 'Reporte de Psicólogos', subtitulo,
                        encabezados, filas, totales, 'landscape')


# ── Exportar reporte de pacientes ──────────────────────────────────────────
@bp.route('/exportar/pacientes/<formato>')
@login_required
@requiere_rol('director', 'administrador')
def exportar_pacientes(formato):
    pacientes = Paciente.query.join(Usuario).filter(Usuario.activo == True).all()

    encabezados = ['Paciente', 'Correo', 'Teléfono', 'Género',
                   'Fecha Nac.', 'Total Citas', 'Última Cita',
                   'Estado Última', 'Total Pagado Bs.', 'Clasificación']
    filas = []
    for p in pacientes:
        citas_total  = Cita.query.filter_by(paciente_id=p.id).count()
        ultima       = Cita.query.filter_by(paciente_id=p.id)\
                                 .order_by(Cita.fecha_hora.desc()).first()
        total_pagado = db.session.query(db.func.sum(Pago.monto)).filter_by(
            paciente_id=p.id, estado='pagado').scalar() or 0
        if citas_total == 0:
            clasif = 'Sin citas'
        elif citas_total < 3:
            clasif = 'Nuevo'
        elif citas_total < 8:
            clasif = 'Regular'
        else:
            clasif = 'Frecuente'

        filas.append([
            p.usuario.nombre_completo(),
            p.usuario.email,
            p.telefono or '—',
            p.genero or '—',
            p.fecha_nacimiento.strftime('%d/%m/%Y') if p.fecha_nacimiento else '—',
            citas_total,
            ultima.fecha_hora.strftime('%d/%m/%Y') if ultima else '—',
            ultima.estado.replace('_', ' ') if ultima else '—',
            round(total_pagado, 2),
            clasif
        ])

    totales = [f'Total: {len(pacientes)}', '', '', '', '',
               sum(f[5] for f in filas), '', '',
               round(sum(f[8] for f in filas), 2), '']

    nombre    = f'reporte_pacientes_{datetime.utcnow().strftime("%Y%m%d")}'
    subtitulo = f'Generado: {datetime.utcnow().strftime("%d/%m/%Y")}'

    if formato == 'excel':
        return exportar_excel(nombre, [{
            'titulo': 'Pacientes',
            'titulo_largo': 'Reporte de Pacientes',
            'encabezados': encabezados,
            'filas': filas,
            'totales': totales
        }])
    return exportar_pdf(nombre, 'Reporte de Pacientes', subtitulo,
                        encabezados, filas, totales, 'landscape')


# ── Exportar reporte completo (Excel multi-hoja) ───────────────────────────
@bp.route('/exportar/completo/excel')
@login_required
@requiere_rol('director', 'administrador')
def exportar_completo_excel():
    """Excel con 4 hojas: citas, ingresos, psicólogos, pacientes."""
    desde_dt, hasta_dt, desde, hasta = _rango_fechas()
    hojas = []

    # Hoja 1: Citas
    citas = Cita.query.filter(
        Cita.fecha_hora >= desde_dt,
        Cita.fecha_hora <= hasta_dt
    ).order_by(Cita.fecha_hora.desc()).all()
    hojas.append({
        'titulo': 'Citas',
        'titulo_largo': f'Citas — {desde} al {hasta}',
        'encabezados': ['#', 'Paciente', 'Psicólogo', 'Fecha',
                        'Tipo', 'Estado', 'Pago Bs.'],
        'filas': [[
            c.id,
            c.paciente.usuario.nombre_completo(),
            c.psicologo.usuario.nombre_completo(),
            c.fecha_hora.strftime('%d/%m/%Y %H:%M'),
            c.tipo.replace('_', ' '),
            c.estado.replace('_', ' '),
            c.pago.monto if c.pago else 0
        ] for c in citas],
        'totales': ['', f'Total: {len(citas)}', '', '', '',
                    f'Completadas: {sum(1 for c in citas if c.estado=="completada")}',
                    round(sum(c.pago.monto for c in citas if c.pago), 2)]
    })

    # Hoja 2: Ingresos
    pagos = Pago.query.filter(
        Pago.registrado_en >= desde_dt,
        Pago.registrado_en <= hasta_dt
    ).all()
    hojas.append({
        'titulo': 'Ingresos',
        'titulo_largo': f'Ingresos — {desde} al {hasta}',
        'encabezados': ['#', 'Paciente', 'Monto Bs.', 'Método',
                        'Estado', 'Referencia', 'Fecha Pago'],
        'filas': [[
            p.id,
            p.paciente.usuario.nombre_completo(),
            p.monto, p.metodo, p.estado,
            p.referencia or '—',
            p.fecha_pago.strftime('%d/%m/%Y') if p.fecha_pago else '—'
        ] for p in pagos],
        'totales': ['', f'Total pagos: {len(pagos)}',
                    round(sum(p.monto for p in pagos if p.estado=="pagado"), 2),
                    '', '', '', '']
    })

    # Hoja 3: Psicólogos
    psicologos = Psicologo.query.filter_by(activo=True).all()
    filas_psi  = []
    for p in psicologos:
        total = Cita.query.filter_by(psicologo_id=p.id).count()
        comp  = Cita.query.filter_by(psicologo_id=p.id,
                                      estado='completada').count()
        ingr  = db.session.query(db.func.sum(Pago.monto)).join(Cita).filter(
            Cita.psicologo_id == p.id, Pago.estado == 'pagado'
        ).scalar() or 0
        filas_psi.append([
            p.usuario.nombre_completo(),
            p.especialidad or '—',
            total, comp, round(ingr, 2)
        ])
    hojas.append({
        'titulo': 'Psicólogos',
        'titulo_largo': 'Resumen por Psicólogo',
        'encabezados': ['Psicólogo', 'Especialidad', 'Total Citas',
                        'Completadas', 'Ingresos Bs.'],
        'filas': filas_psi,
        'totales': ['TOTAL', '',
                    sum(f[2] for f in filas_psi),
                    sum(f[3] for f in filas_psi),
                    round(sum(f[4] for f in filas_psi), 2)]
    })

    # Hoja 4: Pacientes
    pacientes  = Paciente.query.join(Usuario)\
                               .filter(Usuario.activo == True).all()
    filas_pac  = []
    for p in pacientes:
        ct = Cita.query.filter_by(paciente_id=p.id).count()
        tp = db.session.query(db.func.sum(Pago.monto)).filter_by(
            paciente_id=p.id, estado='pagado').scalar() or 0
        filas_pac.append([
            p.usuario.nombre_completo(),
            p.usuario.email,
            p.genero or '—',
            ct, round(tp, 2)
        ])
    hojas.append({
        'titulo': 'Pacientes',
        'titulo_largo': 'Listado de Pacientes',
        'encabezados': ['Paciente', 'Correo', 'Género',
                        'Total Citas', 'Total Pagado Bs.'],
        'filas': filas_pac,
        'totales': [f'Total: {len(filas_pac)}', '', '',
                    sum(f[3] for f in filas_pac),
                    round(sum(f[4] for f in filas_pac), 2)]
    })

    return exportar_excel(
        f'reporte_completo_{desde}_{hasta}', hojas)