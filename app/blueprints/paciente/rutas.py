from flask import render_template, redirect, url_for, flash, request
from flask_login import login_required, current_user
from app.blueprints.paciente import bp
from app.utils.decoradores import requiere_rol
from app.extensions import db
from app.models.cita import Cita
from app.models.paciente import Paciente
from app.models.psicologo import Psicologo
from app.models.consultorio import Consultorio
from app.models.pago import Pago
from datetime import datetime
import random, string

def _get_paciente():
    return Paciente.query.filter_by(usuario_id=current_user.id).first_or_404()

# ── Dashboard ──────────────────────────────────────────────────────────────
@bp.route('/dashboard')
@login_required
@requiere_rol('paciente')
def dashboard():
    pac      = _get_paciente()
    proximas = Cita.query.filter(
        Cita.paciente_id == pac.id,
        Cita.fecha_hora  > datetime.utcnow(),
        Cita.estado.in_(['confirmada','pendiente'])
    ).order_by(Cita.fecha_hora).limit(3).all()
    historial = Cita.query.filter(
        Cita.paciente_id == pac.id,
        Cita.estado      == 'completada'
    ).order_by(Cita.fecha_hora.desc()).limit(5).all()
    pagos_pend = Pago.query.filter_by(
        paciente_id=pac.id, estado='pendiente').count()
    return render_template('paciente/dashboard.html',
        pac=pac, proximas=proximas, historial=historial,
        pagos_pend=pagos_pend)

# ── Solicitar cita ─────────────────────────────────────────────────────────
@bp.route('/solicitar-cita', methods=['GET', 'POST'])
@login_required
@requiere_rol('paciente')
def solicitar_cita():
    pac          = _get_paciente()
    psicologos   = Psicologo.query.filter_by(activo=True).all()
    consultorios = Consultorio.query.filter_by(activo=True).all()
    if request.method == 'POST':
        f          = request.form
        fecha_hora = datetime.strptime(f['fecha_hora'], '%Y-%m-%dT%H:%M')
        cita = Cita(
            paciente_id    = pac.id,
            psicologo_id   = f['psicologo_id'],
            consultorio_id = f.get('consultorio_id') or None,
            fecha_hora     = fecha_hora,
            tipo           = f.get('tipo', 'primera_vez'),
            motivo         = f.get('motivo',''),
            estado         = 'pendiente',  # la recepcionista confirma
            creado_por     = current_user.id
        )
        db.session.add(cita)
        db.session.commit()
        flash('Solicitud enviada. La recepcionista confirmará tu cita.', 'success')
        return redirect(url_for('paciente.mis_citas'))
    return render_template('paciente/solicitar_cita.html',
        pac=pac, psicologos=psicologos, consultorios=consultorios)

# ── Mis citas ──────────────────────────────────────────────────────────────
@bp.route('/mis-citas')
@login_required
@requiere_rol('paciente')
def mis_citas():
    pac   = _get_paciente()
    citas = Cita.query.filter_by(paciente_id=pac.id)\
                      .order_by(Cita.fecha_hora.desc()).all()
    return render_template('paciente/mis_citas.html', citas=citas, pac=pac)

@bp.route('/mis-citas/<int:id>/cancelar')
@login_required
@requiere_rol('paciente')
def cancelar_cita(id):
    pac  = _get_paciente()
    cita = Cita.query.get_or_404(id)
    if cita.paciente_id != pac.id:
        flash('No tienes permiso para cancelar esta cita.', 'danger')
        return redirect(url_for('paciente.mis_citas'))
    if cita.estado in ['completada', 'cancelada']:
        flash('No puedes cancelar esta cita.', 'warning')
        return redirect(url_for('paciente.mis_citas'))
    cita.estado = 'cancelada'
    db.session.commit()
    flash('Cita cancelada.', 'info')
    return redirect(url_for('paciente.mis_citas'))

# ── Mis pagos (simulado) ───────────────────────────────────────────────────
@bp.route('/mis-pagos')
@login_required
@requiere_rol('paciente')
def mis_pagos():
    pac   = _get_paciente()
    pagos = Pago.query.filter_by(paciente_id=pac.id)\
                      .order_by(Pago.registrado_en.desc()).all()
    return render_template('paciente/mis_pagos.html', pagos=pagos, pac=pac)

@bp.route('/pagar/<int:cita_id>', methods=['GET', 'POST'])
@login_required
@requiere_rol('paciente')
def pagar_cita(cita_id):
    pac  = _get_paciente()
    cita = Cita.query.get_or_404(cita_id)
    if cita.paciente_id != pac.id:
        flash('Acceso no autorizado.', 'danger')
        return redirect(url_for('paciente.mis_pagos'))
    if request.method == 'POST':
        f   = request.form
        ref = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        pago = Pago(
            cita_id        = cita.id,
            paciente_id    = pac.id,
            monto          = float(f['monto']),
            metodo         = 'simulado',
            estado         = 'pagado',
            referencia     = ref,
            fecha_pago     = datetime.utcnow(),
            registrado_por = current_user.id
        )
        db.session.add(pago)
        db.session.commit()
        flash(f'Pago simulado exitoso. Referencia: {ref}', 'success')
        return redirect(url_for('paciente.mis_pagos'))
    return render_template('paciente/pagar.html', cita=cita, pac=pac)
