from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify , json
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timedelta
from flask_migrate import Migrate
from flask_mail import Mail, Message
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
import random
import string
import os
import re
import pytz  # Nueva importación


import pandas as pd
from io import BytesIO
from flask import send_file

app = Flask(__name__)
app.secret_key = 'your_secret_key'


# Configuración de zona horaria
TIMEZONE = pytz.timezone('America/Bogota')
# Configuración de la base de datos
# Configuración de la base de datos PostgreSQL (usa TU URL real de Render)
                                        
app.config['SQLALCHEMY_DATABASE_URI'] = "postgresql://tenis_bd_nueva_24hj_user:3JQDcdvV5oXfzBHRGzQFXAlXFVJsI45y@dpg-d5m0tedactks73c0qtb0-a.virginia-postgres.render.com/tenis_bd_nueva_24hj?sslmode=require"
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'connect_args': {
        'options': '-c timezone=America/Bogota'
    }
}


# Configuración de Flask-Mail (segura y compatible con Render)
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USE_SSL'] = os.getenv('MAIL_USE_SSL', 'False') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', 'trejostiven62@gmail.com')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', 'dsfixyrupevlfizn')
app.config['MAIL_DEFAULT_SENDER'] = os.getenv('MAIL_DEFAULT_SENDER', app.config['MAIL_USERNAME'])



mail = Mail(app)
db = SQLAlchemy(app)
migrate = Migrate(app, db)

# Modelo para los usuarios
class Usuario(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), unique=True, nullable=False)
    rol = db.Column(db.String(20), nullable=False, default="usuario") 
    correo = db.Column(db.String(120), unique=True, nullable=False)
    cedula = db.Column(db.String(20), unique=True, nullable=False)
    contraseña = db.Column(db.String(20), unique=True, nullable=False)

# Modelo para las reservas
class Reserva(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    cancha = db.Column(db.String(20), nullable=False)
    fecha = db.Column(db.String(20), nullable=False)
    hora = db.Column(db.String(20), nullable=False)
    reservado_por = db.Column(db.String(100), nullable=False)

#modelo para cambiar las canchas 
class ConfiguracionCancha(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    cancha_numero = db.Column(db.String(10), nullable=False)
    imagen_actual = db.Column(db.String(50), nullable=False, default="imagen_cancha_normal.png")
    fecha_cambio = db.Column(db.DateTime, default=datetime.utcnow)
    cambiado_por = db.Column(db.String(100), nullable=False)
    dia_aplicable = db.Column(db.String(30), nullable=False, default="ambas")
    fecha_especifica = db.Column(db.String(20))
    fecha_inicio_mantenimiento = db.Column(db.String(20))  # Nueva columna
    fecha_fin_mantenimiento = db.Column(db.String(20))    # Nueva columna
    hora_inicio = db.Column(db.String(8))  # Formato HH:MM
    hora_fin = db.Column(db.String(8))    # Formato HH:MM

# Añade este modelo después de los otros modelos en app.py estons modelos son del ranking de jugadores 
class Jugador(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    categoria = db.Column(db.String(20), nullable=False)
    puntos = db.Column(db.Integer, default=0)
    imagen = db.Column(db.String(100), default='default_player.jpg')
    
    # Relación
    usuario = db.relationship('Usuario', backref='jugador')


class Reto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    jugador_retador_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    jugador_retado_id = db.Column(db.Integer, db.ForeignKey('usuario.id'), nullable=False)
    estado = db.Column(db.String(20), default='pendiente')  # 'pendiente', 'aceptado', 'rechazado'
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    mensaje = db.Column(db.String(500))  # Mensaje opcional con el reto
    
    # Relaciones
    retador = db.relationship('Usuario', foreign_keys=[jugador_retador_id])
    retado = db.relationship('Usuario', foreign_keys=[jugador_retado_id])

class Notificacion(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    mensaje = db.Column(db.String(200))
    leida = db.Column(db.Boolean, default=False)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    tipo = db.Column(db.String(50))  # 'reto', 'mensaje', etc.  # 'reto_pendiente', 'reto_aceptado', 'reto_rechazado', 'reto_enviado'
    datos_extra = db.Column(db.JSON)  # Para guardar info adicional como ID del reto


# Crear tablas y administrador inicial
with app.app_context():
    db.create_all()
    admin = Usuario.query.filter_by(nombre="Stiven").first()
    if not admin:
        nuevo_admin = Usuario(
            nombre="Stiven", 
            cedula="2", 
            rol="admin", 
            correo="jhohanalvarez1080040976@gmail.com",
            contraseña="56"
        )
        db.session.add(nuevo_admin)
        db.session.commit()

#CERRAR CESSION 
#ESTE CODIGO ES PARA EL BOTON DE CERRAR CESSION 
@app.route('/logout')
def logout():
    session.clear()   # elimina toda la sesión
    return redirect(url_for('index'))  # vuelve al login (index.html)

# Función mejorada para convertir hora a minutos con validación
def hora_a_minutos(hora_str):
    """Convierte una hora en formato 'HH:MM' a Minutos totales con validación."""
    if not hora_str or not isinstance(hora_str, str):
        return 0
    
    # Verificar formato con expresión regular
    if not re.match(r'^\d{1,2}:\d{2}$', hora_str):
        return 0
    
    try:
        horas, minutos = map(int, hora_str.split(':'))
        # Validar rangos (0-23 horas, 0-59 minutos)
        if 0 <= horas <= 23 and 0 <= minutos <= 59:
            return horas * 60 + minutos
        return 0
    except (ValueError, AttributeError):
        return 0

def hora_ya_paso(fecha_str, hora_seleccionada_str):
    """
    Verifica si una hora ya pasó para la fecha actual.
    Retorna True si la hora ya pasó, False si aún no llega.
    """
    try:
        # Convertir fecha de string a objeto datetime
        dia, mes, año = map(int, fecha_str.split('/'))
        horas, minutos = map(int, hora_seleccionada_str.split(':'))
        
        # Crear objeto datetime para la reserva
        fecha_reserva = datetime(año, mes, dia, horas, minutos)
        
        # Obtener fecha y hora actual
        ahora = datetime.now()
        
        # Comparar
        return fecha_reserva < ahora
    except Exception as e:
        print(f"Error al verificar hora: {e}")
        return False

# Función para validar formato de fecha
def validar_fecha(fecha_str):
    """Valida que la fecha tenga formato DD/MM/YYYY."""
    try:
        dia, mes, año = map(int, fecha_str.split('/'))
        datetime(año, mes, dia)
        return True
    except:
        return False

@app.route("/")
def index():
    return render_template('index.html')

@app.route('/bienvenida')
def bienvenida():
    nombre = session.get('nombre')
    return render_template('bienvenida.html', nombre=nombre)

#esto es para redireccionar a la hoja de botones inicio
@app.route("/botones_inicio")
def botones_inicio():
    return render_template('botones_inicio.html')

@app.route('/verificar_contraseña', methods=['POST'])
def verificar_contraseña():
    cedula = request.form['cedula']
    contraseña = request.form['contraseña']
    
    usuario = Usuario.query.filter_by(cedula=cedula, contraseña=contraseña).first()
    
    if usuario:
        session['nombre'] = usuario.nombre
        session['cedula'] = usuario.cedula
        flash(f'Bienvenido, {usuario.nombre}!', 'success')
        if usuario.rol == 'admin':
            return redirect(url_for('botones_inicio'))
        return redirect(url_for('bienvenida'))
    
    return render_template('index.html', notificacion='incorrecto')

@app.route('/hoy_mañana', methods=['GET'])
def hoy_mañana():
    return render_template('hoy_mañana.html')

@app.route('/horas', methods=['GET'])
def horas():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    selected_day = request.args.get('day')
    if selected_day:
        session['day'] = selected_day
        hoy = datetime.now()
        dias_semana_espanol = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
        
        if selected_day == 'HOY':
            fecha_str = hoy.strftime('%d/%m/%Y')
            session['date'] = fecha_str
            session['weekday'] = dias_semana_espanol[hoy.weekday()]
        elif selected_day == 'MAÑANA':
            manana = hoy + timedelta(days=1)
            fecha_str = manana.strftime('%d/%m/%Y')
            session['date'] = fecha_str
            session['weekday'] = dias_semana_espanol[manana.weekday()]
        
        # Verificar reservas existentes del usuario para este día
        usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
        if usuario:
            # Obtener TODAS las reservas del usuario para este día
            reservas_existentes = Reserva.query.filter_by(
                usuario_id=usuario.id,
                fecha=fecha_str
            ).all()
            
            # Clasificar reservas por turno
            reservas_manana = []
            reservas_tarde = []
            
            for reserva in reservas_existentes:
                hora_reserva = hora_a_minutos(reserva.hora)
                # Mañana: 6:00 (360 min) hasta antes de 12:00 (720 min)
                if 360 <= hora_reserva < 720:
                    reservas_manana.append(reserva)
                # Tarde: 12:00 (720 min) en adelante
                elif hora_reserva >= 720:
                    reservas_tarde.append(reserva)
            
            # Guardar en sesión para usar en /canchas
            session['reservas_manana'] = len(reservas_manana)
            session['reservas_tarde'] = len(reservas_tarde)
            
            # Calcular límite total (solo para mensaje de información)
            total_reservas = len(reservas_existentes)
            if total_reservas >= 2:
                flash(f'Ya tienes {total_reservas} reservas para {selected_day.lower()}. El límite es 1 por turno (mañana y tarde).', 'info')
    
    return render_template('horas.html')

@app.route('/canchas', methods=['GET'])
def canchas():
    selected_time = request.args.get('time')
    if selected_time:
        if re.match(r'^\d{1,2}:\d{2}$', selected_time):
            session['time'] = selected_time
        else:
            flash('Formato de hora inválido', 'error')
            return redirect(url_for('horas'))
    
    fecha_actual = session.get('date')
    hora_actual = session.get('time', '00:00')  # Hora seleccionada por el usuario
    
    # Nueva variable para controlar si la hora ya pasó
    hora_pasada = False
    if fecha_actual:
        # Verificar si es la fecha de hoy
        hoy = datetime.now().strftime('%d/%m/%Y')
        if fecha_actual == hoy:
            hora_pasada = hora_ya_paso(fecha_actual, hora_actual)
    
    # Convertir a minutos para comparación
    hora_actual_min = hora_a_minutos(hora_actual)
    
    # Determinar el turno actual y si puede reservar
    puede_reservar = False
    turno_actual = ""
    es_manana = False
    es_tarde = False
    
    # Verificar en qué turno está la hora seleccionada
    if 360 <= hora_actual_min < 720:  # 6:00 AM a 11:59 AM
        es_manana = True
        turno_actual = "mañana"
        # Verificar si ya tiene reserva en la mañana
        tiene_reserva_manana = session.get('reservas_manana', 0)
        puede_reservar = tiene_reserva_manana == 0
        
    elif hora_actual_min >= 720:  # 12:00 PM en adelante
        es_tarde = True
        turno_actual = "tarde"
        # Verificar si ya tiene reserva en la tarde
        tiene_reserva_tarde = session.get('reservas_tarde', 0)
        puede_reservar = tiene_reserva_tarde == 0
    
    # Si la hora ya pasó, no se puede reservar
    if hora_pasada:
        puede_reservar = False
    
    # Obtener TODAS las configuraciones para la fecha actual
    configuraciones_db = ConfiguracionCancha.query.filter(
        ConfiguracionCancha.fecha_especifica == fecha_actual
    ).all()
    
    # Filtrar las configuraciones que aplican para la hora actual
    configuraciones_canchas = {}
    for config in configuraciones_db:
        hora_inicio_min = hora_a_minutos(config.hora_inicio) if config.hora_inicio else 0
        hora_fin_min = hora_a_minutos(config.hora_fin) if config.hora_fin else 1439  # 23:59
        
        # Verificar si la hora actual está dentro del rango configurado
        if hora_inicio_min <= hora_actual_min <= hora_fin_min:
            configuraciones_canchas[config.cancha_numero] = {
                'imagen_actual': config.imagen_actual,
                'fecha_cambio': config.fecha_cambio,
                'cambiado_por': config.cambiado_por
            }
    
    # Obtener reservas existentes para esa fecha y hora
    reservas = Reserva.query.filter_by(
        fecha=fecha_actual,
        hora=hora_actual
    ).all()
    
    # Inicializar estado de canchas
    canchas_estado = {}
    for i in range(1, 7):
        cancha = f'cancha{i}'
        config = configuraciones_canchas.get(cancha, {})
        
        canchas_estado[cancha] = {
            'estado': 'disponible',
            'reservado_por': None,
            'imagen': config.get('imagen_actual', 'imagen_cancha_normal.png'),
            'hora_pasada': hora_pasada  # Agregar este campo
        }
    
    # Marcar canchas reservadas
    for reserva in reservas:
        if reserva.cancha in canchas_estado:
            canchas_estado[reserva.cancha]['estado'] = 'reservado'
            canchas_estado[reserva.cancha]['reservado_por'] = reserva.reservado_por
    
    return render_template('canchass.html',
                         day=session.get('day'),
                         time=selected_time,
                         canchas_estado=canchas_estado,
                         configuraciones_canchas=configuraciones_canchas,
                         puede_reservar=puede_reservar,
                         turno_actual=turno_actual,
                         es_manana=es_manana,
                         es_tarde=es_tarde,
                         hora_pasada=hora_pasada)  # Pasar esta variable al template

@app.route('/recibo', methods=['GET'])
def recibo():
    selected_court = request.args.get('court')
    if selected_court:
        session['court'] = selected_court
    return render_template('recibo.html', 
                         nombre=session.get('nombre'), 
                         day=session.get('day'), 
                         time=session.get('time'), 
                         court=session.get('court'), 
                         date=session.get('date'), 
                         weekday=session.get('weekday'))

@app.route('/finalizar_reserva', methods=['POST'])
def finalizar_reserva():
    if 'nombre' not in session:
        return redirect(url_for('bienvenida'))
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    fecha = session.get('date')
    cancha = session.get('court')
    hora = session.get('time')

    # ❌ NO BLOQUEAR POR DÍA (se maneja por turnos)
    # reservas_existentes = Reserva.query.filter_by(
    #     usuario_id=usuario.id,
    #     fecha=fecha
    # ).count()
    #
    # if reservas_existentes >= 2:
    #     flash('Ya has alcanzado el límite de 2 reservas por día.', 'error')
    #     return redirect(url_for('bienvenida'))

    # Verificar si la cancha ya está reservada en esa hora
    if Reserva.query.filter_by(cancha=cancha, fecha=fecha, hora=hora).first():
        flash('Esa cancha ya está reservada.', 'error')
        return redirect(url_for('bienvenida'))

    # Crear reserva
    nueva_reserva = Reserva(
        usuario_id=usuario.id,
        cancha=cancha,
        fecha=fecha,
        hora=hora,
        reservado_por=usuario.nombre
    )

    db.session.add(nueva_reserva)
    db.session.commit()

    # 🔄 ACTUALIZAR CONTADOR POR TURNO (CLAVE)
    hora_min = hora_a_minutos(hora)

    if 360 <= hora_min < 720:  # mañana
        session['reservas_manana'] = session.get('reservas_manana', 0) + 1
    elif hora_min >= 720:     # tarde
        session['reservas_tarde'] = session.get('reservas_tarde', 0) + 1

    flash('Reserva realizada con éxito!', 'success')
    return redirect(url_for('bienvenida'))
    
    
    #este codigo es para que hagan una reserva por dia 
    reserva_existente = Reserva.query.filter_by(
        usuario_id=usuario.id,
        fecha=fecha
    ).first()
    
    if reserva_existente:
        flash(f'Ya tienes una reserva para este día ({reserva_existente.cancha} a las {reserva_existente.hora})', 'error')
        return redirect(url_for('bienvenida'))
    
    
    cancha = session.get('court')
    hora = session.get('time')
    
    if Reserva.query.filter_by(cancha=cancha, fecha=fecha, hora=hora).first():
        flash('Esa cancha ya está reservada.', 'error')
    else:
        nueva_reserva = Reserva(
            usuario_id=usuario.id,
            cancha=cancha,
            fecha=fecha,
            hora=hora,
            reservado_por=usuario.nombre
        )
        db.session.add(nueva_reserva)
        db.session.commit()
        flash('Reserva realizada con éxito!', 'success')
    return redirect(url_for('bienvenida'))

def generar_contraseña():
    return ''.join(random.choices(string.digits, k=4))

#esto es para agregar usuarios y administradores y los elimino
#esto es para agregar usuarios y administradores y los elimino
@app.route('/admin', methods=['GET', 'POST'])
def admin():
    usuario_actual = session.get('nombre')
    admin_usuario = Usuario.query.filter_by(nombre=usuario_actual, rol="admin").first()
    
    if not admin_usuario:
        return redirect(url_for('index'))
    
    if request.method == 'POST':
        if 'add_user' in request.form:
            nuevo_nombre = request.form['nombre'].strip()
            nueva_cedula = request.form['cedula'].strip()
            nuevo_correo = request.form['correo'].strip().lower()
            
            if not all([nuevo_nombre, nueva_cedula, nuevo_correo]):
                flash('Por favor, completa todos los campos.', 'error')
            elif Usuario.query.filter_by(correo=nuevo_correo).first():
                flash('El correo electrónico ya está registrado.', 'error')
            elif Usuario.query.filter_by(cedula=nueva_cedula).first():
                flash('La cédula ya está registrada.', 'error')
            else:
                nueva_contraseña = generar_contraseña()
                nuevo_usuario = Usuario(
                    nombre=nuevo_nombre, 
                    contraseña=nueva_contraseña, 
                    cedula=nueva_cedula, 
                    correo=nuevo_correo, 
                    rol="usuario"
                )
                
                try:
                    db.session.add(nuevo_usuario)
                    db.session.commit()
                    
                    msg = Message("Credenciales de acceso - Club Tennnis", recipients=[nuevo_correo])
                    msg.body = f"""
                    Estimado/a  {nuevo_nombre},

                    ¡Nos complace confirmar que tu registro en Club Tennis se ha completado con éxito! Bienvenido/a a nuestra comunidad.
                    Estamos encantados de tenerte a bordo y esperamos que disfrutes de todas las ventajas y experiencias 
                    que nuestro club tiene para ofrecer.A continuación, encontrarás tus datos de inicio de sesión:

                    Cédula: {nueva_cedula}
                    Contraseña: {nueva_contraseña}

                    link de la aplicacion:
                    https://tenis-cancha-tenis-cancha-11.onrender.com

                    Recuerda guardar esta información en un lugar seguro para acceder a tu cuenta en cualquier momento.

                    En el Club Tennis, nos esforzamos por brindar a nuestros miembros una experiencia excepcional en cada visita. 
                    Si tienes alguna pregunta sobre nuestras canchas, torneos, horarios o cualquier otra consulta, no dudes en ponerte
                    en contacto con nuestro equipo de atención al cliente. Estamos disponibles para ayudarte en nuestras instalaciones, 
                    por teléfono o por correo electrónico a clubcolombiapasto@gmail.com.

                    Una vez más, gracias por unirte a nosotros.

                    ¡Bienvenido/a a Club Tennis!

                    Atentamente,
                    Club Tennis
                    """
                    try:
                        mail.send(msg)
                    except Exception as e:
                        print(f"⚠️ Error enviando correo: {e}")

                    
                    flash(f'Usuario {nuevo_nombre} agregado con éxito. Se envió su contraseña al correo.', 'success')
                except Exception as e:
                    db.session.rollback()
                    flash('Error al registrar el usuario. Por favor, intenta nuevamente.', 'error')

        elif 'add_admin' in request.form:
            nuevo_admin = request.form['admin_nombre'].strip()
            admin_cedula = request.form['admin_cedula'].strip()
            admin_correo = request.form['admin_correo'].strip().lower()
            
            if not all([nuevo_admin, admin_cedula, admin_correo]):
                flash('Por favor, completa todos los campos.', 'error')
            elif Usuario.query.filter_by(correo=admin_correo).first():
                flash('El correo electrónico ya está registrado.', 'error')
            elif Usuario.query.filter_by(cedula=admin_cedula).first():
                flash('La cédula ya está registrada.', 'error')
            else:
                nueva_contraseña = generar_contraseña()
                nuevo_administrador = Usuario(
                    nombre=nuevo_admin, 
                    contraseña=nueva_contraseña, 
                    cedula=admin_cedula, 
                    correo=admin_correo, 
                    rol="admin"
                )
                
                try:
                    db.session.add(nuevo_administrador)
                    db.session.commit()
                    
                    msg = Message("Credenciales de acceso - Club Tennis (Administrador)", recipients=[admin_correo])
                    msg.body = f"""
                    Estimado/a  {nuevo_admin}, 

                    ¡Nos complace confirmar que tu registro en el Club Tennis se ha completado con éxito! Bienvenido/a a nuestra comunidad.
                    Estamos encantados de tenerte a bordo y esperamos que disfrutes de todas las ventajas y experiencias que nuestro club 
                    tiene para ofrecer.

                    Tu cuenta ha sido generada con privilegios de administrador.
                    A continuación, encontrarás tus datos de inicio de sesión:

                    Cédula: {admin_cedula}
                    Contraseña: {nueva_contraseña}

                    LINK APP WEB :
                    https://tenis-cancha-tenis-cancha-11.onrender.com

                    Recuerda guardar esta información en un lugar seguro para acceder a tu cuenta en cualquier momento.

                    En el Club Tennis, nos esforzamos por brindar a nuestros miembros una experiencia excepcional en cada visita. 
                    Si tienes alguna pregunta sobre nuestras canchas, torneos, horarios o cualquier otra consulta, no dudes en ponerte 
                    en contacto con nuestro equipo de atención al cliente. Estamos disponibles para ayudarte en nuestras instalaciones, 
                    por teléfono o por correo electrónico a clubcolombiapasto@gmail.com.

                    Una vez más, gracias por unirte a nosotros.

                    ¡Bienvenido/a a Club Tennis!

                    Atentamente,
                    Club Tennis
                    """
                    try:
                        mail.send(msg)
                    except Exception as e:
                        print(f"⚠️ Error enviando correo: {e}")

                    
                    flash(f'Administrador {nuevo_admin} agregado con éxito. Se envió su contraseña al correo.', 'success')
                except Exception as e:
                    db.session.rollback()
                    flash('Error al registrar el administrador. Por favor, intenta nuevamente.', 'error')

        elif 'delete_user' in request.form:
            nombre_a_eliminar = request.form['nombre_a_eliminar'].strip()
            # Búsqueda insensible a mayúsculas/minúsculas
            usuario = Usuario.query.filter(
                func.lower(Usuario.nombre) == func.lower(nombre_a_eliminar),
                Usuario.rol == "usuario"
            ).first()
            
            if usuario:
                nombre_original = usuario.nombre  # Conserva la capitalización original
                db.session.delete(usuario)
                db.session.commit()
                flash(f'Usuario "{nombre_original}" eliminado correctamente.', 'success')
            else:
                flash(f'No se encontró el usuario "{nombre_a_eliminar}".', 'error')
                
        elif 'delete_admin' in request.form:
            admin_a_eliminar = request.form['admin_a_eliminar'].strip()
            # Búsqueda insensible a mayúsculas/minúsculas
            admin = Usuario.query.filter(
                func.lower(Usuario.nombre) == func.lower(admin_a_eliminar),
                Usuario.rol == "admin"
            ).first()
            
            if admin:
                nombre_original = admin.nombre  # Conserva la capitalización original
                db.session.delete(admin)
                db.session.commit()
                flash(f'Administrador "{nombre_original}" eliminado correctamente.', 'success')
            else:
                flash(f'No se encontró el administrador "{admin_a_eliminar}".', 'error')

    usuarios = Usuario.query.filter_by(rol="usuario").all()
    administradores = Usuario.query.filter_by(rol="admin").all()
    return render_template('admin.html', usuarios=usuarios, administradores=administradores)

#buscador usuarios
@app.route("/adminn", methods=["GET", "POST"])
def adminn():
    usuario_encontrado = None
    cedula_encontrada = None
    usuario_buscar = None

    # Obtener usuarios desde la base de datos
    usuarios_db = Usuario.query.all()

    # Convertir usuarios en diccionario {nombre: cedula}
    nombres_identificaciones = {usuario.nombre.lower(): [usuario.cedula, usuario.rol] for usuario in usuarios_db}

    if request.method == "POST" and "buscador_nombres" in request.form:
        usuario_buscar = request.form.get("nombre_buscar", "").strip().lower()

        # Buscar ignorando mayúsculas y minúsculas
        if usuario_buscar in nombres_identificaciones:
            usuario_encontrado = usuario_buscar
            cedula_encontrada = nombres_identificaciones[usuario_buscar][0]


        else:
            flash("El usuario no está en la lista.", "error")

    return render_template("buscador_usuario.html", 
                        usuario_encontrado=usuario_encontrado, 
                        cedula_encontrada=cedula_encontrada, 
                        usuario_buscar=usuario_buscar, 
                        usuarios=nombres_identificaciones)

# Ruta mejorada para mis_reservas con manejo de errores
@app.route('/mis_reservas')
def mis_reservas():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        flash("Usuario no encontrado", "error")
        return redirect(url_for('index'))
    
    ahora = datetime.now(TIMEZONE)
    fecha_actual_str = ahora.strftime('%d/%m/%Y')
    hora_actual_str = ahora.strftime('%H:%M')
    
    reservas = Reserva.query.filter(
        Reserva.usuario_id == usuario.id
    ).order_by(Reserva.fecha.asc(), Reserva.hora.asc()).all()
    
    reservas_validas = []
    for reserva in reservas:
        try:
            # Convertir fecha de reserva a objeto datetime con zona horaria
            dia_r, mes_r, año_r = map(int, reserva.fecha.split('/'))
            fecha_reserva = datetime(año_r, mes_r, dia_r, tzinfo=TIMEZONE)
            
            hora_reserva_min = hora_a_minutos(reserva.hora)
            if hora_reserva_min == 0:
                continue
                
            tiempo_reserva = fecha_reserva + timedelta(minutes=hora_reserva_min)
            
            # Filtrar reservas futuras o del día actual que aún no han pasado
            if tiempo_reserva > ahora - timedelta(minutes=30):
                reservas_validas.append({
                    'id': reserva.id,
                    'cancha': reserva.cancha,
                    'fecha': reserva.fecha,
                    'hora': reserva.hora,
                    'reservado_por': reserva.reservado_por,
                    'puede_cancelar': (tiempo_reserva - ahora).total_seconds() > 1800
                })
        except:
            continue
    
    return render_template('Mis_reservas.html', reservas=reservas_validas)

@app.route('/cancelar_reserva/<int:reserva_id>', methods=['POST'])
def cancelar_reserva(reserva_id):
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    reserva = Reserva.query.get(reserva_id)
    if not reserva:
        flash("Reserva no encontrada", "error")
        return redirect(url_for('mis_reservas'))
    
    # Verificar que la reserva pertenece al usuario actual
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if reserva.usuario_id != usuario.id:
        flash("No tienes permiso para cancelar esta reserva", "error")
        return redirect(url_for('mis_reservas'))
    
    ahora = datetime.now()
    fecha_actual_str = ahora.strftime('%d/%m/%Y')
    hora_actual_str = ahora.strftime('%H:%M')
    hora_actual_min = hora_a_minutos(hora_actual_str)
    
    hora_reserva_min = hora_a_minutos(reserva.hora)
    if hora_reserva_min == 0:
        flash("La reserva tiene un formato de hora inválido", "error")
        return redirect(url_for('mis_reservas'))
    
    # Convertir fecha de reserva a objeto datetime para comparación
    try:
        dia_r, mes_r, año_r = map(int, reserva.fecha.split('/'))
        fecha_reserva = datetime(año_r, mes_r, dia_r)
    except:
        flash("Formato de fecha inválido en la reserva", "error")
        return redirect(url_for('mis_reservas'))
    
    # Calcular diferencia de tiempo
    tiempo_reserva = datetime.combine(fecha_reserva, datetime.min.time()) + timedelta(minutes=hora_reserva_min)
    tiempo_actual = datetime.now()
    diferencia = tiempo_reserva - tiempo_actual
    
    # Permitir cancelación si faltan más de 30 minutos para la reserva
    if diferencia.total_seconds() > 1800:  # 30 minutos = 1800 segundos
        db.session.delete(reserva)
        db.session.commit()
        flash("Reserva cancelada con éxito.", "success")
    else:
        flash("Solo puedes cancelar reservas con al menos 30 minutos de anticipación.", "error")
    
    return redirect(url_for('mis_reservas'))


#ESTO ES PARA ENVIAR INFORME  A CUALQUIER CORREO DE LAS RESERVA  POR FICHA DE INICIO Y FINAL
@app.route('/enviar_informe', methods=['GET', 'POST'])
def enviar_informe():
    if request.method == 'POST':
        correo_destino = request.form['correo']
        fecha_inicio = request.form['fecha_inicio']
        fecha_fin = request.form['fecha_fin']

        # Convertir fechas de string a objetos datetime para validación
        try:
            dia_i, mes_i, año_i = map(int, fecha_inicio.split('/'))
            dia_f, mes_f, año_f = map(int, fecha_fin.split('/'))
            fecha_inicio_dt = datetime(año_i, mes_i, dia_i)
            fecha_fin_dt = datetime(año_f, mes_f, dia_f)
            
            if fecha_fin_dt < fecha_inicio_dt:
                flash("La fecha final no puede ser anterior a la fecha inicial.", "error")
                return render_template('informe_reservas.html')
        except:
            flash("Formato de fecha incorrecto. Use DD/MM/AAAA.", "error")
            return render_template('informe_reservas.html')

        # Obtener reservas en el rango de fechas
        reservas = Reserva.query.all()
        reservas_filtradas = []
        
        for reserva in reservas:
            try:
                dia_r, mes_r, año_r = map(int, reserva.fecha.split('/'))
                fecha_reserva = datetime(año_r, mes_r, dia_r)
                if fecha_inicio_dt <= fecha_reserva <= fecha_fin_dt:
                    reservas_filtradas.append(reserva)
            except:
                continue  # Si hay error en formato de fecha, saltamos esta reserva

        if not reservas_filtradas:
            flash(f"No hay reservas registradas entre {fecha_inicio} y {fecha_fin}.", "warning")
        else:
            # Generar contenido del correo
            contenido = f"Reporte de Reservas desde {fecha_inicio} hasta {fecha_fin}:\n\n"
            for reserva in reservas_filtradas:
                contenido += f"Cancha: {reserva.cancha}, Fecha: {reserva.fecha}, Hora: {reserva.hora}, Reservado por: {reserva.reservado_por}\n"

            # Enviar correo
            msg = Message(f"Reporte de Reservas {fecha_inicio} a {fecha_fin}", 
                         recipients=[correo_destino])
            msg.body = contenido
            
            try:
                mail.send(msg)
                flash(f"Informe enviado correctamente a {correo_destino} (Reservas de {fecha_inicio} a {fecha_fin}).", "success")
            except Exception as e:
                flash(f"Error al enviar el correo: {str(e)}", "error")

    return render_template('informe_reservas.html')

@app.route('/reserva_admin', methods=['GET', 'POST'])
def reserva_admin():
    # Verificación de autenticación y permisos
    if 'nombre' not in session:
        flash('Debe iniciar sesión para acceder a esta función', 'error')
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        flash('No tiene permisos de administrador', 'error')
        return redirect(url_for('index'))
    
    # Obtener socios para el dropdown
    socios = Usuario.query.filter_by(rol="usuario").order_by(Usuario.nombre).all()
    
    if request.method == 'POST':
        # Obtener datos del formulario
        dia = request.form.get('dia')
        hora_completa = request.form.get('hora')  # Ej: "7:00-8:00 am"
        cancha = request.form.get('cancha')
        nombre_reserva = request.form.get('nombre_reserva', '').strip()
        socio_id = request.form.get('socio_id')
        
        # Validación de campos
        if not all([dia, hora_completa, cancha, nombre_reserva, socio_id]):
            flash('Por favor complete todos los campos obligatorios', 'error')
            return render_template('reservas_admin.html', socios=socios)
        
        # LÓGICA MODIFICADA PARA CAMBIO A MEDIANOCHE
        ahora = datetime.now(TIMEZONE)
        fecha_hoy = ahora.date()  # Fecha actual (día de hoy)
        fecha_manana = fecha_hoy + timedelta(days=1)  # Siempre día siguiente
        
        if dia == 'HOY':
            fecha = fecha_hoy.strftime('%d/%m/%Y')
        else:
            fecha = fecha_manana.strftime('%d/%m/%Y')
        
        # Extraer solo la hora inicial (ej: "7:00-8:00 am" -> "7:00")
        hora = hora_completa.split('-')[0].strip()
        
        # Validación de disponibilidad de cancha
        reserva_existente_cancha = Reserva.query.filter_by(
            cancha=cancha,
            fecha=fecha,
            hora=hora
        ).first()
        
        if reserva_existente_cancha:
            flash(f'La {cancha} ya está reservada para {hora} del {fecha}', 'error')
            return render_template('reservas_admin.html', socios=socios)
        
        # Verificar que el socio existe
        socio = Usuario.query.get(socio_id)
        if not socio:
            flash('El socio seleccionado no existe en el sistema', 'error')
            return render_template('reservas_admin.html', socios=socios)
        
        """# Verificar cuántas reservas tiene el socio para este día (límite de 2)
        reservas_existentes_socio = Reserva.query.filter_by(
            usuario_id=socio.id,
            fecha=fecha
        ).count()
        
        if reservas_existentes_socio >= 2:
            flash(f'El socio {socio.nombre} ya tiene {reservas_existentes_socio} reservas para este día. El límite es 2 por día.', 'error')
            return render_template('reservas_admin.html', socios=socios)"""
        
        try:
            # Crear nueva reserva con el formato condicional
            if nombre_reserva.lower() == socio.nombre.lower():
                nombre_mostrar = socio.nombre  # Solo nombre del socio si coinciden
            else:
                nombre_mostrar = f"{socio.nombre} / Invitad@: {nombre_reserva}"
            
            nueva_reserva = Reserva(
                usuario_id=socio.id,
                cancha=cancha,
                fecha=fecha,
                hora=hora,
                reservado_por=nombre_mostrar
            )
            
            db.session.add(nueva_reserva)
            db.session.commit()
            
            # Enviar correo de confirmación
            try:
                msg = Message("Reserva realizada - Club Tenniss", 
                             recipients=[socio.correo])
                msg.body = f"""
                Estimado/a {socio.nombre},
                
                Se ha realizado una reserva a tu nombre:
                
                Detalles:
                - Cancha: {cancha}
                - Fecha: {fecha}
                - Hora: {hora_completa}
                - Nombre en reserva: {nombre_mostrar}
                - Realizada por: {usuario_actual.nombre} (Administrador)
                
                ¡Te esperamos en el club!

                link de la aplicacion:
                https://tenis-cancha-tenis-cancha-11.onrender.com

                Atentamente,
                Club Tennis
                """
                mail.send(msg)
                flash(f'Se envió notificación por correo a {socio.correo}', 'info')
            except Exception as e:
                print(f"Error enviando correo: {str(e)}")
                flash('Reserva creada pero no se pudo enviar el correo de notificación', 'warning')
            
            flash(f'Reserva para {nombre_mostrar} realizada con éxito', 'success')
            return redirect(url_for('reserva_admin'))
            
        except Exception as e:
            db.session.rollback()
            print(f"Error en la base de datos: {str(e)}")
            flash('Ocurrió un error al procesar la reserva. Por favor intente nuevamente.', 'error')
    
    return render_template('reservas_admin.html', socios=socios)

@app.route('/canchas_disponibles')
def canchas_disponibles():
    """Endpoint AJAX para obtener canchas disponibles"""
    try:
        dia = request.args.get('dia')
        hora = request.args.get('hora')
        
        if not dia or not hora:
            return jsonify({'error': 'Parámetros incompletos'}), 400
        
        # Extraer solo la hora inicial (ej: "7:00-8:00 am" -> "7:00")
        hora_inicio = hora.split('-')[0].strip()
        
        # Calcular fecha
        hoy = datetime.now()
        fecha = hoy.strftime('%d/%m/%Y') if dia == 'HOY' else (hoy + timedelta(days=1)).strftime('%d/%m/%Y')
        
        # Obtener canchas reservadas para esa fecha y hora
        reservadas = {r.cancha for r in Reserva.query.filter_by(fecha=fecha, hora=hora_inicio).all()}
        
        # Generar lista de todas las canchas
        todas_canchas = [f'cancha{i}' for i in range(1, 7)]
        
        # Filtrar disponibles
        disponibles = [c for c in todas_canchas if c not in reservadas]
        
        return jsonify({
            'success': True,
            'canchas_disponibles': disponibles,
            'fecha': fecha,
            'hora': hora_inicio
        })
        
    except Exception as e:
        print(f"Error en canchas_disponibles: {str(e)}")
        return jsonify({'error': 'Error Interno del servidor'}), 500

#esto es para que el administrador pueda cancelar cualquier reserva de los socios 

@app.route('/admin_reservas')
def admin_reservas():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    search_query = request.args.get('search', '').strip().lower()
    filter_type = request.args.get('filter', '')
    
    ahora = datetime.now(TIMEZONE)
    fecha_actual_str = ahora.strftime('%d/%m/%Y')
    hora_actual_str = ahora.strftime('%H:%M')
    hora_actual_min = hora_a_minutos(hora_actual_str)
    
    query = Reserva.query
    
    if filter_type == 'today':
        query = query.filter(Reserva.fecha == fecha_actual_str)
    elif filter_type == 'tomorrow':
        manana = ahora + timedelta(days=1)
        fecha_manana_str = manana.strftime('%d/%m/%Y')
        query = query.filter(Reserva.fecha == fecha_manana_str)
    
    if search_query:
        query = query.filter(Reserva.reservado_por.ilike(f'%{search_query}%'))
    
    reservas_todas = query.order_by(Reserva.fecha.asc(), Reserva.hora.asc()).all()
    reservas_validas = []
    
    for reserva in reservas_todas:
        if not validar_fecha(reserva.fecha):
            continue
            
        hora_reserva_min = hora_a_minutos(reserva.hora)
        if hora_reserva_min == 0:
            continue
            
        dia_r, mes_r, año_r = map(int, reserva.fecha.split('/'))
        fecha_reserva = datetime(año_r, mes_r, dia_r, tzinfo=TIMEZONE)
        
        tiempo_reserva = fecha_reserva + timedelta(minutes=hora_reserva_min)
        
        if tiempo_reserva > ahora - timedelta(minutes=30):
            reservas_validas.append(reserva)
    
    return render_template('admin_reservas.html', 
                         reservas=reservas_validas, 
                         search_query=search_query,
                         filter_type=filter_type)

# Modifica la función cancelar_reserva_admin
@app.route('/cancelar_reserva_admin/<int:reserva_id>', methods=['POST'])
def cancelar_reserva_admin(reserva_id):
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    reserva = Reserva.query.get(reserva_id)
    
    if reserva:
        ahora = datetime.now(TIMEZONE)
        fecha_actual_str = ahora.strftime('%d/%m/%Y')
        hora_actual_str = ahora.strftime('%H:%M')
        hora_actual_min = hora_a_minutos(hora_actual_str)
        hora_reserva_min = hora_a_minutos(reserva.hora)
        
        if hora_reserva_min == 0:
            flash("La reserva tiene un formato de hora inválido", "error")
        else:
            dia_r, mes_r, año_r = map(int, reserva.fecha.split('/'))
            fecha_reserva = datetime(año_r, mes_r, dia_r, tzinfo=TIMEZONE)
            tiempo_reserva = fecha_reserva + timedelta(minutes=hora_reserva_min)
            
            if tiempo_reserva > ahora - timedelta(minutes=30):
                usuario_reserva = Usuario.query.get(reserva.usuario_id)
                
                db.session.delete(reserva)
                db.session.commit()
                
                try:
                    msg = Message("Reserva Cancelada - Club Tennis", 
                                 recipients=[usuario_reserva.correo])
                    msg.body = f"""
                    Estimado/a {usuario_reserva.nombre},
                    
                    Lamentamos informarte que el administrador ha cancelado tu reserva:
                    
                    Cancha: {reserva.cancha}
                    Fecha: {reserva.fecha}
                    Hora: {reserva.hora}


                    LINK PAGUINA WEB:
                    https://tenis-cancha-tenis-cancha-11.onrender.com

                    Si tienes alguna pregunta, por favor contáctanos.
                    
                    Atentamente,
                    Club Tennis
                    """
                    mail.send(msg)
                    flash(f'Reserva de {reserva.reservado_por} cancelada correctamente y notificación enviada.', 'success')
                except Exception as e:
                    print(f"Error enviando correo: {e}")
                    flash(f'Reserva de {reserva.reservado_por} cancelada pero no se pudo enviar la notificación.', 'warning')
            else:
                flash('No se puede cancelar la reserva porque ya ha pasado su horario.', 'error')
    else:
        flash('La reserva no existe o ya fue cancelada.', 'error')
    
    return redirect(url_for('admin_reservas'))
    
#ESto es para recuperar contraseña 
# Ruta para mostrar el formulario de recuperación
@app.route('/recuperar_contraseña', methods=['GET'])
def recuperar_contraseña():
    return render_template('recuperar_contraseña.html')

# Ruta para procesar la recuperación
@app.route('/procesar_recuperacion', methods=['POST'])
def procesar_recuperacion():
    correo = request.form['correo'].strip().lower()
    cedula = request.form['cedula'].strip()
    
    # Buscar usuario por correo y cédula
    usuario = Usuario.query.filter(
        func.lower(Usuario.correo) == correo,
        Usuario.cedula == cedula
    ).first()
    
    if not usuario:
        return render_template('recuperar_contraseña.html', 
                            mensaje='No se encontró un usuario con esos datos. Verifica tu correo y cédula.',
                            exito=False)
    
    # Generar nueva contraseña (4 dígitos como en tu función original)
    nueva_contraseña = generar_contraseña()
    
    try:
        # Actualizar contraseña en la base de datos
        usuario.contraseña = nueva_contraseña
        db.session.commit()
        
        # Enviar correo con la nueva contraseña
        msg = Message("Recuperación de Contraseña - Club Tennis", 
                     recipients=[usuario.correo])
        msg.body = f"""
        Estimado/a {usuario.nombre},

        Hemos generado una nueva contraseña para tu cuenta en el Club Tennis

        Cédula: {usuario.cedula}
        Nueva contraseña: {nueva_contraseña}

        link de la aplicacion:
        https://tenis-cancha-tenis-cancha-11.onrender.com

        Esta será tu contraseña permanente hasta que solicites otro cambio a través del sistema de recuperación.

        Si no solicitaste este cambio, por favor contacta inmediatamente al administrador del sistema.

        Atentamente,
        Club Tennis
        """
        mail.send(msg)
        
        return render_template('recuperar_contraseña.html', 
                            mensaje=f'Se ha enviado una nueva contraseña a {usuario.correo}',
                            exito=True)
        
    except Exception as e:
        db.session.rollback()
        print(f"Error al procesar recuperación: {str(e)}")
        return render_template('recuperar_contraseña.html', 
                            mensaje='Ocurrió un Error al procesar tu solicitud. Por favor intenta nuevamente.',
                            exito=False)






#CAMBIAR IMAGENES CAMBIAR IMAGENES CAMBIAR IMAGENES CAMBIAR IMAGENES 

@app.route('/admin_cambiar_imagen', methods=['GET', 'POST'])
def admin_cambiar_imagen():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    # Obtener fechas de hoy y mañana
    ahora = datetime.now(pytz.timezone('America/Bogota'))
    fecha_hoy = ahora.strftime('%d/%m/%Y')
    fecha_manana = (ahora + timedelta(days=1)).strftime('%d/%m/%Y')
    hoy_iso = ahora.strftime('%Y-%m-%d')
    hoy_obj = ahora.date()  # Necesario para comparar fechas
    
    if request.method == 'POST':
        cancha_seleccionada = request.form['cancha']
        nueva_imagen = request.form['imagen']
        hora_inicio = request.form.get('hora_inicio', '00:00')
        hora_fin = request.form.get('hora_fin', '23:59')
        tipo_config = request.form.get('tipo_config', 'normal')
        
        # Validar horas
        if not re.match(r'^\d{1,2}:\d{2}$', hora_inicio) or not re.match(r'^\d{1,2}:\d{2}$', hora_fin):
            flash('Formato de hora inválido. Use HH:MM', 'error')
            return redirect(url_for('admin_cambiar_imagen'))
        
        # Convertir horas a minutos para comparación
        def hora_a_minutos(hora_str):
            h, m = map(int, hora_str.split(':'))
            return h * 60 + m
        
        hora_inicio_min = hora_a_minutos(hora_inicio)
        hora_fin_min = hora_a_minutos(hora_fin)
        
        # Procesar imágenes que requieren fechas específicas (mantenimiento, torneo y escuela)
        if nueva_imagen in ['mantenimiento.png', 'imagen_cancha_torneo.png', 'imagen_cancha_escuela.png']:
            # Determinar campos según tipo de imagen
            if nueva_imagen == 'mantenimiento.png':
                fecha_inicio_form = request.form.get('fecha_inicio_mantenimiento')
                fecha_fin_form = request.form.get('fecha_fin_mantenimiento')
                tipo_evento = 'mantenimiento'
            elif nueva_imagen == 'imagen_cancha_torneo.png':
                fecha_inicio_form = request.form.get('fecha_inicio_torneo')
                fecha_fin_form = request.form.get('fecha_fin_torneo')
                tipo_evento = 'torneo'
            else:  # imagen_cancha_escuela.png
                fecha_inicio_form = request.form.get('fecha_inicio_escuela')
                fecha_fin_form = request.form.get('fecha_fin_escuela')
                tipo_evento = 'escuela'
            
            # Validar fechas
            if not fecha_inicio_form or not fecha_fin_form:
                flash(f'Para {tipo_evento} debe especificar las fechas de inicio y fin', 'error')
                return redirect(url_for('admin_cambiar_imagen'))
            
            try:
                # Convertir fechas de formato YYYY-MM-DD a DD/MM/YYYY
                fecha_inicio_obj = datetime.strptime(fecha_inicio_form, '%Y-%m-%d')
                fecha_fin_obj = datetime.strptime(fecha_fin_form, '%Y-%m-%d')
                
                # Verificar que la fecha de fin no sea menor a la de inicio
                if fecha_fin_obj < fecha_inicio_obj:
                    flash('La fecha de fin no puede ser anterior a la fecha de inicio', 'error')
                    return redirect(url_for('admin_cambiar_imagen'))
                
                # Convertir a string en formato DD/MM/YYYY
                fecha_inicio_str = fecha_inicio_obj.strftime('%d/%m/%Y')
                fecha_fin_str = fecha_fin_obj.strftime('%d/%m/%Y')
                
                # Eliminar configuraciones existentes para esta cancha en el rango de fechas que se superpongan con el horario
                configs_existentes = ConfiguracionCancha.query.filter(
                    ConfiguracionCancha.cancha_numero == cancha_seleccionada
                ).all()
                
                # Eliminamos solo las que se superpongan en fecha y horario
                for config in configs_existentes:
                    try:
                        # Verificar si la configuración está en el rango de fechas
                        config_date = datetime.strptime(config.fecha_especifica, '%d/%m/%Y')
                        if fecha_inicio_obj <= config_date <= fecha_fin_obj:
                            # Verificar si hay superposición de horarios
                            config_hora_inicio_min = hora_a_minutos(config.hora_inicio) if config.hora_inicio else 0
                            config_hora_fin_min = hora_a_minutos(config.hora_fin) if config.hora_fin else 23*60+59
                            
                            # Si hay superposición de horarios, eliminar la configuración existente
                            if not (hora_fin_min <= config_hora_inicio_min or hora_inicio_min >= config_hora_fin_min):
                                db.session.delete(config)
                    except:
                        continue
                
                # Crear configuraciones para cada día del rango
                current_date = fecha_inicio_obj
                while current_date <= fecha_fin_obj:
                    fecha_str = current_date.strftime('%d/%m/%Y')
                    
                    nueva_config = ConfiguracionCancha(
                        cancha_numero=cancha_seleccionada,
                        imagen_actual=nueva_imagen,
                        cambiado_por=usuario_actual.nombre,
                        dia_aplicable=tipo_evento,
                        fecha_especifica=fecha_str,
                        fecha_inicio_mantenimiento=fecha_inicio_str,
                        fecha_fin_mantenimiento=fecha_fin_str,
                        hora_inicio=hora_inicio,
                        hora_fin=hora_fin
                    )
                    db.session.add(nueva_config)
                    current_date += timedelta(days=1)
                
                db.session.commit()
                flash(f'Cancha {cancha_seleccionada} en {tipo_evento} desde {fecha_inicio_str} hasta {fecha_fin_str}', 'success')
                
            except ValueError as e:
                flash(f'Error en el formato de fechas: {str(e)}', 'error')
                return redirect(url_for('admin_cambiar_imagen'))
                
        else:
            # Procesar imágenes normales (lluvia, normal)
            dia_aplicable = request.form.get('dia_aplicable')
            
            if not dia_aplicable:
                flash('Por favor seleccione el día aplicable', 'error')
                return redirect(url_for('admin_cambiar_imagen'))
            
            # Determinar las fechas a las que se aplicará el cambio
            fechas_a_aplicar = []
            if dia_aplicable == 'ambas':
                fechas_a_aplicar = [fecha_hoy, fecha_manana]
            elif dia_aplicable == 'hoy':
                fechas_a_aplicar = [fecha_hoy]
            elif dia_aplicable == 'mañana':
                fechas_a_aplicar = [fecha_manana]
            
            # Para cada fecha, eliminar solo configuraciones que se superpongan con el nuevo horario
            for fecha in fechas_a_aplicar:
                # Obtener configuraciones existentes para esta cancha en esta fecha
                configs_existentes = ConfiguracionCancha.query.filter(
                    ConfiguracionCancha.cancha_numero == cancha_seleccionada,
                    ConfiguracionCancha.fecha_especifica == fecha
                ).all()
                
                # Eliminar solo las configuraciones que se superpongan con el nuevo horario
                for config in configs_existentes:
                    config_hora_inicio_min = hora_a_minutos(config.hora_inicio) if config.hora_inicio else 0
                    config_hora_fin_min = hora_a_minutos(config.hora_fin) if config.hora_fin else 23*60+59
                    
                    # Verificar si hay superposición de horarios
                    if not (hora_fin_min <= config_hora_inicio_min or hora_inicio_min >= config_hora_fin_min):
                        db.session.delete(config)
                
                # Crear nueva configuración para este horario
                nueva_config = ConfiguracionCancha(
                    cancha_numero=cancha_seleccionada,
                    imagen_actual=nueva_imagen,
                    cambiado_por=usuario_actual.nombre,
                    dia_aplicable=dia_aplicable,
                    fecha_especifica=fecha,
                    fecha_inicio_mantenimiento=None,
                    fecha_fin_mantenimiento=None,
                    hora_inicio=hora_inicio,
                    hora_fin=hora_fin
                )
                db.session.add(nueva_config)
            
            db.session.commit()
            flash(f'Imagen de {cancha_seleccionada} cambiada a {nueva_imagen} para {dia_aplicable} entre {hora_inicio} y {hora_fin}', 'success')
        
        return redirect(url_for('admin_cambiar_imagen'))
    
    # Obtener configuraciones actuales para hoy y mañana
    configuraciones = ConfiguracionCancha.query.filter(
        ConfiguracionCancha.fecha_especifica.in_([fecha_hoy, fecha_manana])
    ).order_by(ConfiguracionCancha.cancha_numero, ConfiguracionCancha.fecha_especifica).all()
    
    # Obtener mantenimientos, torneos y escuelas activos (sin duplicados)
    # Filtrar solo los que aún están activos (fecha de fin >= hoy)
    todas_eventos = ConfiguracionCancha.query.filter(
        ConfiguracionCancha.fecha_inicio_mantenimiento.isnot(None)
    ).all()
    
    eventos_dict = {}
    
    for evento in todas_eventos:
        if evento.fecha_inicio_mantenimiento and evento.fecha_fin_mantenimiento:
            try:
                # Convertir fecha de fin a objeto para comparar
                fecha_fin_obj = datetime.strptime(evento.fecha_fin_mantenimiento, '%d/%m/%Y').date()
                
                # Solo incluir si la fecha de fin es mayor o igual a hoy
                if fecha_fin_obj >= hoy_obj:
                    key = f"{evento.cancha_numero}_{evento.imagen_actual}_{evento.fecha_inicio_mantenimiento}_{evento.fecha_fin_mantenimiento}"
                    if key not in eventos_dict:
                        eventos_dict[key] = {
                            'id': evento.id,
                            'cancha_numero': evento.cancha_numero,
                            'imagen_actual': evento.imagen_actual,
                            'fecha_inicio_mantenimiento': evento.fecha_inicio_mantenimiento,
                            'fecha_fin_mantenimiento': evento.fecha_fin_mantenimiento,
                            'hora_inicio': evento.hora_inicio,
                            'hora_fin': evento.hora_fin
                        }
            except:
                # Si hay error en el formato de fecha, ignorar este registro
                continue
    
    eventos_activos = list(eventos_dict.values())
    
    return render_template('admin_cambiar_imagen.html', 
                         configuraciones=configuraciones,
                         mantenimientos_activos=eventos_activos,  # Renombrado para claridad
                         fecha_hoy=fecha_hoy,
                         fecha_manana=fecha_manana,
                         hoy_iso=hoy_iso)

# Puedes crear una ruta adicional para limpiar eventos pasados manualmente
#esta es para borrar si un evento como torneo , mantenimiento ya no esta activo para que no aparesca en la interfaz
@app.route('/limpiar_eventos_pasados')
def limpiar_eventos_pasados():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    # Obtener fecha actual
    ahora = datetime.now(pytz.timezone('America/Bogota')).date()
    
    # Encontrar todos los eventos con fecha fin menor a hoy
    eventos = ConfiguracionCancha.query.filter(
        ConfiguracionCancha.fecha_inicio_mantenimiento.isnot(None)
    ).all()
    
    eventos_a_eliminar = []
    
    for evento in eventos:
        if evento.fecha_fin_mantenimiento:
            try:
                fecha_fin_obj = datetime.strptime(evento.fecha_fin_mantenimiento, '%d/%m/%Y').date()
                if fecha_fin_obj < ahora:
                    eventos_a_eliminar.append(evento)
            except:
                continue
    
    # Eliminar eventos pasados
    for evento in eventos_a_eliminar:
        db.session.delete(evento)
    
    if eventos_a_eliminar:
        db.session.commit()
        flash(f'Se eliminaron {len(eventos_a_eliminar)} eventos pasados', 'success')
    else:
        flash('No hay eventos pasados para eliminar', 'info')
    
    return redirect(url_for('admin_cambiar_imagen'))


@app.route('/cancelar_mantenimiento/<int:mantenimiento_id>', methods=['POST'])
def cancelar_mantenimiento(mantenimiento_id):
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    # Encontrar la configuración principal del mantenimiento
    config_principal = ConfiguracionCancha.query.get(mantenimiento_id)
    
    if config_principal:
        # Obtener todas las configuraciones del mismo mantenimiento
        mantenimientos_a_eliminar = ConfiguracionCancha.query.filter(
            ConfiguracionCancha.cancha_numero == config_principal.cancha_numero,
            ConfiguracionCancha.fecha_inicio_mantenimiento == config_principal.fecha_inicio_mantenimiento,
            ConfiguracionCancha.fecha_fin_mantenimiento == config_principal.fecha_fin_mantenimiento
        ).all()
        
        # Contar cuántas eliminamos
        cantidad_eliminada = len(mantenimientos_a_eliminar)
        
        # Eliminar todas las configuraciones de este mantenimiento
        for config in mantenimientos_a_eliminar:
            db.session.delete(config)
        
        db.session.commit()
        flash(f'Mantenimiento de {config_principal.cancha_numero} cancelado ({cantidad_eliminada} días eliminados)', 'success')
    
    return redirect(url_for('admin_cambiar_imagen'))

@app.route('/restablecer_imagen/<int:config_id>', methods=['POST'])
def restablecer_imagen(config_id):
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    config = ConfiguracionCancha.query.get(config_id)
    if config:
        db.session.delete(config)
        db.session.commit()
        flash(f'Imagen de {config.cancha_numero} restablecida a normal para {config.fecha_especifica}', 'success')
    
    return redirect(url_for('admin_cambiar_imagen'))







#ESTA FUNCION ES PARA EL RAKING DE LOS JUGADORES  
#ESTA FUNCION ES PARA EL RAKING DE LOS JUGADORES  


# Agrega estas extensiones permitidas al inicio del archivo para poder escoger difernetes tipos de archivoz para ponerle a la targeta 
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi', 'mov', 'wmv'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# Ruta para usuarios
@app.route('/ranking')
def ranking():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    session['user_id'] = usuario_actual.id  # Guardar en sesión también
    return render_template('ranking.html', user_id=usuario_actual.id, current_user=usuario_actual)

@app.route('/get_jugadores')
def get_jugadores():
    categoria = request.args.get('categoria')
    
    # Obtener usuario actual pero NO excluirlo de la consulta
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    
    # Solo excluir administradores, pero incluir al usuario actual
    jugadores = Jugador.query.filter_by(categoria=categoria)\
        .join(Usuario)\
        .filter(Usuario.rol != 'admin')\
        .order_by(Jugador.puntos.desc()).all()
    
    return jsonify([{
        'id': j.usuario.id,
        'nombre': j.usuario.nombre,
        'categoria': j.categoria,
        'puntos': j.puntos,
        'imagen': j.imagen,
        'es_mismo_usuario': j.usuario.id == usuario_actual.id  # ← AGREGAR ESTA LÍNEA
    } for j in jugadores])

# Agregar estas rutas nuevas para manejar retos
@app.route('/get_usuarios_para_retar')
def get_usuarios_para_retar():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    # Obtener todos los usuarios excepto el actual
    usuarios = Usuario.query.filter(Usuario.nombre != session['nombre']).all()
    return jsonify([{
        'id': u.id,
        'nombre': u.nombre
    } for u in usuarios])

@app.route('/enviar_reto_usuario', methods=['POST'])
def enviar_reto_usuario():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401

    data = request.get_json()
    retador = Usuario.query.filter_by(nombre=session['nombre']).first()
    retado_id = data['retado_id']
    retado = Usuario.query.get(retado_id)

    if not retador or not retado:
        return jsonify({'success': False, 'error': 'Usuario no encontrado'})

    # Verificar que el retado no sea el mismo que el retador
    if retador.id == retado.id:
        return jsonify({'success': False, 'error': 'No puedes retarte a ti mismo'})

    # Verificar que el retado no sea administrador
    if retado.rol == 'admin':
        return jsonify({'success': False, 'error': 'No puedes retar a un administrador'})

    # Verificar si ya existe un reto pendiente entre estos usuarios
    reto_existente = Reto.query.filter(
        ((Reto.jugador_retador_id == retador.id) & 
         (Reto.jugador_retado_id == retado.id) &
         (Reto.estado == 'pendiente')) | 
        ((Reto.jugador_retador_id == retado.id) & 
         (Reto.jugador_retado_id == retador.id) &
         (Reto.estado == 'pendiente'))
    ).first()

    if reto_existente:
        return jsonify({'success': False, 'error': 'Ya existe un reto pendiente entre estos jugadores'})

    # Crear nuevo reto
    nuevo_reto = Reto(
        jugador_retador_id=retador.id,
        jugador_retado_id=retado.id,
        estado='pendiente',
        mensaje=data.get('mensaje', '')
    )
    db.session.add(nuevo_reto)
    db.session.commit()

    print(f"DEBUG ENVÍO RETO:")
    print(f"  - Retador: {retador.nombre} (ID: {retador.id})")
    print(f"  - Retado: {retado.nombre} (ID: {retado.id})")
    print(f"  - Notificación para retado: {retado.nombre}")

    # Crear notificación SOLO para el jugador RETADO
    notificacion_retado = Notificacion(
        usuario_id=retado.id,  # Esto es CLAVE - debe ser el ID del retado
        mensaje=f"🎾 {retador.nombre} te ha retado a un partido",
        tipo='reto_pendiente',
        datos_extra={
            'reto_id': nuevo_reto.id,
            'retador_id': retador.id,
            'retador_nombre': retador.nombre
        }
    )
    db.session.add(notificacion_retado)
    
    # Crear notificación de confirmación para el RETADOR
    notificacion_retador = Notificacion(
        usuario_id=retador.id,
        mensaje=f"📤 Reto enviado a {retado.nombre}",
        tipo='reto_enviado',
        datos_extra={
            'reto_id': nuevo_reto.id,
            'retado_id': retado.id,
            'retado_nombre': retado.nombre
        }
    )
    db.session.add(notificacion_retador)
    
    db.session.commit()

    return jsonify({
        'success': True, 
        'message': f'Reto enviado correctamente a {retado.nombre}',
        'reto_id': nuevo_reto.id
    })

@app.route('/get_retos_pendientes')
def get_retos_pendientes():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    retos = Reto.query.filter_by(
        jugador_retado_id=usuario.id,
        estado='pendiente'
    ).join(Usuario, Reto.jugador_retador_id == Usuario.id).add_columns(
        Usuario.nombre,
        Reto.id,
        Reto.fecha
    ).all()
    
    return jsonify([{
        'id': reto.id,
        'retador': nombre,
        'fecha': fecha.strftime('%d/%m/%Y %H:%M')
    } for reto, nombre, fecha in retos])

@app.route('/check_retos')
def check_retos():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    # Buscar retos pendientes donde el usuario actual es el RETADO
    reto = Reto.query.filter_by(
        jugador_retado_id=usuario.id,
        estado='pendiente'
    ).first()
    
    if reto:
        retador = Usuario.query.get(reto.jugador_retador_id)
        return jsonify({
            'tiene_reto': True,
            'reto_id': reto.id,
            'retador': retador.nombre,
            'mensaje': reto.mensaje
        })
    
    return jsonify({'tiene_reto': False})

@app.route('/responder_reto_usuario', methods=['POST'])
def responder_reto_usuario():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    data = request.get_json()
    reto = Reto.query.get(data['reto_id'])
    
    if not reto or reto.jugador_retado_id != Usuario.query.filter_by(nombre=session['nombre']).first().id:
        return jsonify({'success': False, 'error': 'Reto no encontrado o no autorizado'})
    
    # Actualizar estado del reto
    reto.estado = data['respuesta']
    db.session.commit()
    
    # Obtener información para notificación
    retador = Usuario.query.get(reto.jugador_retador_id)
    retado = Usuario.query.get(reto.jugador_retado_id)
    
    return jsonify({
        'success': True,
        'retador_nombre': retador.nombre,
        'retado_nombre': retado.nombre,
        'respuesta': data['respuesta']
    })

# Rutas para administradores
@app.route('/admin/ranking')
def admin_ranking():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return redirect(url_for('index'))
    
    usuarios = Usuario.query.all()
    return render_template('admin_ranking.html', usuarios=usuarios)

@app.route('/admin/get_jugadores')
def admin_get_jugadores():
    jugadores = Jugador.query.join(Usuario).order_by(Jugador.categoria, Jugador.puntos.desc()).all()
    return jsonify([{
        'id': j.id,
        'nombre': j.usuario.nombre,
        'categoria': j.categoria,
        'puntos': j.puntos,
        'imagen': j.imagen
    } for j in jugadores])

@app.route('/admin/get_jugador/<int:id>')
def admin_get_jugador(id):
    jugador = Jugador.query.get(id)
    if not jugador:
        return jsonify({})
    
    return jsonify({
        'id': jugador.id,
        'usuario_id': jugador.usuario_id,
        'categoria': jugador.categoria,
        'puntos': jugador.puntos,
        'imagen': jugador.imagen
    })

# Modifica la función admin_guardar_jugador
@app.route('/admin/guardar_jugador', methods=['POST'])
def admin_guardar_jugador():
    try:
        id = request.form.get('id')
        usuario_id = request.form.get('usuario_id')
        categoria = request.form.get('categoria')
        puntos = int(request.form.get('puntos'))
        multimedia = request.files.get('multimedia')  # Cambiado de 'imagen' a 'multimedia'
        
        if id:  # Edición
            jugador = Jugador.query.get(id)
            if not jugador:
                return jsonify({'success': False, 'error': 'Jugador no encontrado'})
            
            jugador.usuario_id = usuario_id
            jugador.categoria = categoria
            jugador.puntos = puntos
        else:  # Nuevo
            existente = Jugador.query.filter_by(usuario_id=usuario_id).first()
            if existente:
                return jsonify({'success': False, 'error': 'Este usuario ya tiene un jugador asociado'})
            
            jugador = Jugador(
                usuario_id=usuario_id,
                categoria=categoria,
                puntos=puntos,
                imagen='default_player.jpg'
            )
            db.session.add(jugador)
        
        if multimedia and allowed_file(multimedia.filename):
            # Guardar con extensión original
            extension = multimedia.filename.rsplit('.', 1)[1].lower()
            filename = f"jugador_{jugador.id}.{extension}"
            filepath = os.path.join(app.static_folder, 'img/jugadores', filename)
            
            # Guardar el archivo
            multimedia.save(filepath)
            jugador.imagen = filename
        
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

# Modifica también la función admin_eliminar_jugador
@app.route('/admin/eliminar_jugador/<int:id>', methods=['DELETE'])
def admin_eliminar_jugador(id):
    jugador = Jugador.query.get(id)
    if not jugador:
        return jsonify({'success': False})
    
    try:
        # Eliminar archivo multimedia si no es el default
        if jugador.imagen != 'default_player.jpg':
            try:
                filepath = os.path.join(app.static_folder, 'img/jugadores', jugador.imagen)
                if os.path.exists(filepath):
                    os.remove(filepath)
            except Exception as e:
                print(f"Error al eliminar archivo: {e}")
        
        db.session.delete(jugador)
        db.session.commit()
        return jsonify({'success': True})
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'error': str(e)})

@app.route('/admin/modificar_puntos', methods=['POST'])
def admin_modificar_puntos():
    data = request.get_json()
    
    if 'nombre' not in session:
        return jsonify({'success': False, 'message': 'No autorizado'}), 401
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        return jsonify({'success': False, 'message': 'No tienes permisos de administrador'}), 403
    
    jugador_id = data.get('jugador_id')
    puntos = data.get('puntos')
    accion = data.get('accion')
    
    if not all([jugador_id, puntos, accion]):
        return jsonify({'success': False, 'message': 'Datos incompletos'}), 400
    
    try:
        jugador = Jugador.query.get(jugador_id)
        if not jugador:
            return jsonify({'success': False, 'message': 'Jugador no encontrado'}), 404
        
        puntos = int(puntos)
        
        if accion == 'sumar':
            jugador.puntos += puntos
        elif accion == 'restar':
            jugador.puntos = max(0, jugador.puntos - puntos)
        else:
            return jsonify({'success': False, 'message': 'Acción no válida'}), 400
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'nuevos_puntos': jugador.puntos,
            'message': f'Puntos actualizados correctamente. Nuevo total: {jugador.puntos}'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': f'Error en el servidor: {str(e)}'}), 500

@app.route('/check_notificaciones')
def check_notificaciones():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    # Buscar retos donde el usuario es el retador y han sido respondidos recientemente
    reto = Reto.query.filter(
        Reto.jugador_retador_id == usuario.id,
        Reto.estado.in_(['aceptado', 'rechazado']),
        Reto.fecha >= datetime.utcnow() - timedelta(minutes=1)
    ).join(Usuario, Reto.jugador_retado_id == Usuario.id).first()
    
    if reto:
        return jsonify({
            'reto_respondido': True,
            'aceptado': reto.estado == 'aceptado',
            'retado_nombre': reto.retado.nombre
        })
    
    return jsonify({'reto_respondido': False})

@app.route('/enviar_notificacion', methods=['POST'])
def enviar_notificacion():
    data = request.get_json()
    nueva_notificacion = Notificacion(
        usuario_id=data['usuario_id'],
        mensaje=data['mensaje'],
        tipo=data.get('tipo', 'reto'),
        datos_extra=data.get('datos_extra', {})
    )
    db.session.add(nueva_notificacion)
    db.session.commit()
    return jsonify({'success': True})

@app.route('/obtener_notificaciones')
def obtener_notificaciones():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    notificaciones = Notificacion.query.filter_by(
        usuario_id=usuario.id,
        leida=False
    ).order_by(Notificacion.fecha.desc()).all()
    
    return jsonify([{
        'id': n.id,
        'mensaje': n.mensaje,
        'fecha': n.fecha.strftime('%Y-%m-%d %H:%M:%S'),
        'tipo': n.tipo,
        'leida': n.leida,
        'datos_extra': n.datos_extra if n.datos_extra else {}
    } for n in notificaciones])

@app.route('/aceptar_reto', methods=['POST'])
def aceptar_reto():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    data = request.get_json()
    reto_id = data['reto_id']
    reto = Reto.query.get(reto_id)
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    
    if not reto:
        return jsonify({'success': False, 'error': 'Reto no encontrado'})
    
    if reto.jugador_retado_id != usuario_actual.id:
        return jsonify({'success': False, 'error': 'No tienes permiso para aceptar este reto'})
    
    reto.estado = 'aceptado'
    
    # 🔥 ALTERNATIVA SIMPLE: Obtener todas y filtrar en Python
    notificaciones_pendientes = Notificacion.query.filter(
        Notificacion.usuario_id == usuario_actual.id,
        Notificacion.tipo == 'reto_pendiente',
        Notificacion.leida == False
    ).all()
    
    # Filtrar en Python por reto_id
    for notif in notificaciones_pendientes:
        if notif.datos_extra and notif.datos_extra.get('reto_id') == reto_id:
            notif.leida = True
    
    # Crear notificación para el RETADOR
    retador = Usuario.query.get(reto.jugador_retador_id)
    notificacion_retador = Notificacion(
        usuario_id=retador.id,
        mensaje=f"🎉 {usuario_actual.nombre} ha aceptado tu reto",
        tipo='reto_aceptado',
        datos_extra={'reto_id': reto.id}
    )
    db.session.add(notificacion_retador)
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/rechazar_reto', methods=['POST'])
def rechazar_reto():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    data = request.get_json()
    reto_id = data['reto_id']
    reto = Reto.query.get(reto_id)
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    
    if not reto:
        return jsonify({'success': False, 'error': 'Reto no encontrado'})
    
    if reto.jugador_retado_id != usuario_actual.id:
        return jsonify({'success': False, 'error': 'No tienes permiso para rechazar este reto'})
    
    reto.estado = 'rechazado'
    
    # 🔥 ALTERNATIVA SIMPLE: Obtener todas y filtrar en Python
    notificaciones_pendientes = Notificacion.query.filter(
        Notificacion.usuario_id == usuario_actual.id,
        Notificacion.tipo == 'reto_pendiente',
        Notificacion.leida == False
    ).all()
    
    # Filtrar en Python por reto_id
    for notif in notificaciones_pendientes:
        if notif.datos_extra and notif.datos_extra.get('reto_id') == reto_id:
            notif.leida = True
    
    # Crear notificación para el RETADOR
    retador = Usuario.query.get(reto.jugador_retador_id)
    notificacion_retador = Notificacion(
        usuario_id=retador.id,
        mensaje=f"❌ {usuario_actual.nombre} ha rechazado tu reto",
        tipo='reto_rechazado',
        datos_extra={'reto_id': reto.id}
    )
    db.session.add(notificacion_retador)
    db.session.commit()
    
    return jsonify({'success': True})


@app.route('/obtener_todas_notificaciones')
def obtener_todas_notificaciones():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    # Obtener todas las notificaciones del usuario actual
    notificaciones = Notificacion.query.filter_by(
        usuario_id=usuario.id
    ).order_by(Notificacion.fecha.desc()).all()
    
    return jsonify([{
        'id': n.id,
        'mensaje': n.mensaje,
        'fecha': n.fecha.strftime('%Y-%m-%d %H:%M:%S'),
        'tipo': n.tipo,
        'leida': n.leida,
        'datos_extra': n.datos_extra if n.datos_extra else {}
    } for n in notificaciones])

@app.route('/marcar_notificacion_leida/<int:notificacion_id>', methods=['POST'])
def marcar_notificacion_leida(notificacion_id):
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    notificacion = Notificacion.query.get(notificacion_id)
    if not notificacion:
        return jsonify({'success': False, 'error': 'Notificación no encontrada'})
    
    # Verificar que la notificación pertenece al usuario actual
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if notificacion.usuario_id != usuario.id:
        return jsonify({'success': False, 'error': 'No autorizado'})
    
    notificacion.leida = True
    db.session.commit()
    
    return jsonify({'success': True})

@app.route('/obtener_historial_retos')
def obtener_historial_retos():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    # Obtener todos los retos donde el usuario es retador o retado
    retos = Reto.query.filter(
        (Reto.jugador_retador_id == usuario.id) | 
        (Reto.jugador_retado_id == usuario.id)
    ).order_by(Reto.fecha.desc()).all()
    
    historial = []
    for reto in retos:
        retador = Usuario.query.get(reto.jugador_retador_id)
        retado = Usuario.query.get(reto.jugador_retado_id)
        
        historial.append({
            'id': reto.id,
            'retador': retador.nombre,
            'retado': retado.nombre,
            'estado': reto.estado,
            'fecha': reto.fecha.strftime('%d/%m/%Y %H:%M'),
            'mensaje': reto.mensaje,
            'es_retador': reto.jugador_retador_id == usuario.id
        })
    
    return jsonify(historial)


@app.route('/obtener_retos_pendientes')
def obtener_retos_pendientes():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    # Obtener solo retos PENDIENTES donde el usuario es el retado
    retos_pendientes = Reto.query.filter(
        Reto.jugador_retado_id == usuario.id,
        Reto.estado == 'pendiente'
    ).join(Usuario, Reto.jugador_retador_id == Usuario.id).all()
    
    return jsonify([{
        'id': reto.id,
        'retador': reto.retador.nombre,  # Usando la relación
        'fecha': reto.fecha.strftime('%d/%m/%Y %H:%M')
    } for reto in retos_pendientes])

@app.route('/debug_usuarios')
def debug_usuarios():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    usuarios = Usuario.query.all()
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    
    debug_info = {
        'usuario_actual': {
            'id': usuario_actual.id,
            'nombre': usuario_actual.nombre,
            'rol': usuario_actual.rol
        },
        'todos_usuarios': [{
            'id': u.id,
            'nombre': u.nombre,
            'rol': u.rol
        } for u in usuarios]
    }
    
    return jsonify(debug_info)

@app.route('/limpiar_notificaciones', methods=['POST'])
def limpiar_notificaciones():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    usuario = Usuario.query.filter_by(nombre=session['nombre']).first()
    
    # Eliminar notificaciones leídas con más de 30 días
    fecha_limite = datetime.utcnow() - timedelta(days=30)
    Notificacion.query.filter(
        Notificacion.usuario_id == usuario.id,
        Notificacion.leida == True,
        Notificacion.fecha < fecha_limite
    ).delete()
    
    db.session.commit()
    
    return jsonify({'success': True})





#MODIFIACACION DE IMAGEN O VIDEO CADA USUARIO PUEDA CAMBIAR 
#CODIGO PARA PODER MODIFICAR LA IMAGEN O VIDEO DE SU PROPIO USUARIO DE SU TARGETA DE RANKING

import os
import time  # Necesario para usar time.time()
from werkzeug.utils import secure_filename

# Configuración - Agrega esto junto con las otras configuraciones
UPLOAD_FOLDER = 'static/img/jugadores'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'mp4', 'avi', 'mov', 'wmv'}

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

# Rutas para manejar archivos de perfil
@app.route('/obtener_archivos_usuario')
def obtener_archivos_usuario():
    if 'nombre' not in session:
        return jsonify({'error': 'No autorizado'}), 401
    
    jugador_id = request.args.get('jugador_id')
    
    # Verificar que el usuario solo pueda ver sus propios archivos
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if str(usuario_actual.id) != str(jugador_id):
        return jsonify({'error': 'No autorizado para ver estos archivos'}), 403
    
    # Obtener todos los archivos del usuario
    archivos = []
    try:
        if os.path.exists(UPLOAD_FOLDER):
            for filename in os.listdir(UPLOAD_FOLDER):
                if filename.startswith(f'user_{jugador_id}_'):
                    archivos.append(filename)
    except Exception as e:
        print(f"Error al leer archivos: {e}")
    
    return jsonify({'archivos': archivos})

@app.route('/subir_media_perfil', methods=['POST'])
def subir_media_perfil():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    
    if 'archivo' not in request.files:
        return jsonify({'success': False, 'error': 'No se subió ningún archivo'})
    
    file = request.files['archivo']
    if file.filename == '':
        return jsonify({'success': False, 'error': 'No se seleccionó archivo'})
    
    print(f"DEBUG: Form data recibido: {request.form}")
    print(f"DEBUG: Archivo recibido: {file.filename}")
    
    # Intentar obtener jugador_id de diferentes maneras
    jugador_id = request.form.get('jugador_id')
    
    # Si no está en form, intentar obtenerlo de otra manera
    if not jugador_id or jugador_id == '':
        # Intentar obtener del usuario actual
        jugador_id = str(usuario_actual.id)
        print(f"DEBUG: Usando ID del usuario actual: {jugador_id}")
    
    print(f"DEBUG: usuario_actual.id = {usuario_actual.id}, tipo = {type(usuario_actual.id)}")
    print(f"DEBUG: jugador_id a usar = {jugador_id}, tipo = {type(jugador_id)}")
    
    # Verificar que el jugador_id sea válido
    if not jugador_id or jugador_id == '':
        return jsonify({'success': False, 'error': 'ID de jugador no proporcionado'}), 400
    
    # Verificar que el usuario solo pueda subir para sí mismo
    try:
        if int(usuario_actual.id) != int(jugador_id):
            print(f"ERROR: IDs no coinciden: {usuario_actual.id} != {jugador_id}")
            return jsonify({'success': False, 'error': 'No autorizado - IDs no coinciden'}), 403
    except ValueError as e:
        print(f"ERROR en conversión de IDs: {e}")
        return jsonify({'success': False, 'error': f'ID de jugador inválido: {jugador_id}'}), 400
    
    if file and allowed_file(file.filename):
        # Crear nombre único para el archivo
        extension = file.filename.rsplit('.', 1)[1].lower()
        filename = f"user_{jugador_id}_{int(time.time())}.{extension}"
        filename = secure_filename(filename)
        
        # Asegurar que la carpeta existe
        if not os.path.exists(UPLOAD_FOLDER):
            os.makedirs(UPLOAD_FOLDER)
        
        # Guardar archivo
        filepath = os.path.join(UPLOAD_FOLDER, filename)
        file.save(filepath)
        print(f"DEBUG: Archivo guardado en {filepath}")
        
        # Actualizar en la base de datos - Buscar el jugador asociado al usuario
        jugador = Jugador.query.filter_by(usuario_id=jugador_id).first()
        if jugador:
            # Eliminar archivo anterior si no es el default
            if jugador.imagen and jugador.imagen != 'default_player.jpg':
                try:
                    old_filepath = os.path.join(UPLOAD_FOLDER, jugador.imagen)
                    if os.path.exists(old_filepath) and old_filepath != filepath:
                        os.remove(old_filepath)
                        print(f"DEBUG: Archivo anterior eliminado: {old_filepath}")
                except Exception as e:
                    print(f"Error al eliminar archivo anterior: {e}")
            
            # Actualizar la imagen del jugador
            jugador.imagen = filename
            db.session.commit()
            
            print(f"DEBUG: Jugador actualizado con archivo {filename}")
            return jsonify({'success': True, 'filename': filename})
        else:
            # Si no existe el jugador, crearlo
            nuevo_jugador = Jugador(
                usuario_id=jugador_id,
                categoria='cuarta',  # Categoría por defecto
                puntos=0,
                imagen=filename
            )
            db.session.add(nuevo_jugador)
            db.session.commit()
            
            print(f"DEBUG: Jugador creado con archivo {filename}")
            return jsonify({'success': True, 'filename': filename})
    
    return jsonify({'success': False, 'error': 'Tipo de archivo no permitido'})

@app.route('/cambiar_media_perfil', methods=['POST'])
def cambiar_media_perfil():
    if 'nombre' not in session:
        return jsonify({'success': False, 'error': 'No autorizado'}), 401
    
    data = request.json
    jugador_id = data.get('jugador_id')
    archivo = data.get('archivo')
    
    # Verificar que el usuario solo pueda cambiar su propia media
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if int(usuario_actual.id) != int(jugador_id):  # CORREGIDO: convertir a int
        return jsonify({'success': False, 'error': 'No autorizado'}), 403
    
    # Verificar que el archivo pertenece al usuario
    if archivo.startswith(f'user_{jugador_id}_'):
        # Buscar el jugador
        jugador = Jugador.query.filter_by(usuario_id=jugador_id).first()
        if jugador:
            # Eliminar archivo anterior si no es el default
            if jugador.imagen and jugador.imagen != 'default_player.jpg' and jugador.imagen != archivo:
                try:
                    old_filepath = os.path.join(UPLOAD_FOLDER, jugador.imagen)
                    if os.path.exists(old_filepath):
                        os.remove(old_filepath)
                except Exception as e:
                    print(f"Error al eliminar archivo anterior: {e}")
            
            # Actualizar la imagen del jugador
            jugador.imagen = archivo
            db.session.commit()
            return jsonify({'success': True})
        else:
            # Si no existe el jugador, crearlo
            nuevo_jugador = Jugador(
                usuario_id=jugador_id,
                categoria='cuarta',  # Categoría por defecto
                puntos=0,
                imagen=archivo
            )
            db.session.add(nuevo_jugador)
            db.session.commit()
            return jsonify({'success': True})
    
    return jsonify({'success': False, 'error': 'Archivo no válido'})





# Ruta para ver todas las reservas del día
# Ruta para ver todas las reservas del día (VERSIÓN CORREGIDA)

# Ruta para ver todas las reservas del día
@app.route('/ver_reservas_dia', methods=['GET', 'POST'])
def ver_reservas_dia():
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    # Verificar permisos de administrador
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        flash('No tiene permisos de administrador', 'error')
        return redirect(url_for('index'))
    
    # Obtener la fecha seleccionada (hoy por defecto)
    selected_day = request.form.get('day', 'HOY')
    
    # Calcular fecha
    ahora = datetime.now()
    if selected_day == 'HOY':
        fecha_str = ahora.strftime('%d/%m/%Y')
        fecha_display = f"Hoy ({fecha_str})"
    else:
        manana = ahora + timedelta(days=1)
        fecha_str = manana.strftime('%d/%m/%Y')
        fecha_display = f"Mañana ({fecha_str})"
    
    print(f"🔍 BUSCANDO RESERVAS PARA: {fecha_str} ({selected_day})")
    
    # Obtener todas las reservas para esa fecha
    reservas = Reserva.query.filter_by(fecha=fecha_str).order_by(Reserva.hora.asc(), Reserva.cancha.asc()).all()
    
    print(f"📊 Total reservas encontradas: {len(reservas)}")
    for r in reservas:
        print(f"  - {r.hora} | {r.cancha} | {r.reservado_por}")
    
    # 🔍 BUSCAR CONFIGURACIONES DE TODAS LAS MANERAS POSIBLES
    print(f"🔍 BUSCANDO CONFIGURACIONES PARA: {fecha_str}")
    
    # 1. Buscar por fecha_especifica exacta
    configs_especificas = ConfiguracionCancha.query.filter(
        ConfiguracionCancha.fecha_especifica == fecha_str
    ).all()
    
    print(f"  1. Por fecha específica: {len(configs_especificas)} configs")
    
    # 2. Buscar por rango de mantenimiento
    configs_mantenimiento = ConfiguracionCancha.query.filter(
        ConfiguracionCancha.fecha_inicio_mantenimiento.isnot(None),
        ConfiguracionCancha.fecha_especifica == fecha_str
    ).all()
    
    print(f"  2. Por mantenimiento: {len(configs_mantenimiento)} configs")
    
    # 3. Buscar todas las configuraciones para ver cuáles existen
    todas_configs = ConfiguracionCancha.query.all()
    print(f"  TODAS las configuraciones en BD: {len(todas_configs)}")
    for c in todas_configs:
        print(f"    - Cancha: {c.cancha_numero}, Imagen: {c.imagen_actual}, "
              f"Fecha: {c.fecha_especifica}, Rango: {c.hora_inicio}-{c.hora_fin}")
    
    # Combinar configuraciones
    todas_configuraciones = configs_especificas + configs_mantenimiento
    
    # Eliminar duplicados
    configuraciones_dict = {}
    for config in todas_configuraciones:
        key = f"{config.cancha_numero}_{config.fecha_especifica}_{config.hora_inicio}_{config.hora_fin}"
        if key not in configuraciones_dict:
            configuraciones_dict[key] = config
    
    configuraciones = list(configuraciones_dict.values())
    
    print(f"📋 Total configuraciones aplicables: {len(configuraciones)}")
    for config in configuraciones:
        print(f"  ✅ APLICABLE: Cancha {config.cancha_numero} -> {config.imagen_actual} "
              f"({config.hora_inicio} a {config.hora_fin})")
    
    # Mapeo de nombres de canchas
    cancha_display_map = {
        'cancha1': 'Tenis C1',
        'cancha2': 'Tenis C2',
        'cancha3': 'Tenis C3',
        'cancha4': 'Tenis C4',
        'cancha5': 'Tenis C5',
        'cancha6': 'Tenis C6 Sintética'
    }
    
    # 📌 MAPEO COMPLETO DE IMÁGENES A ESTADOS
    # ¡IMPORTANTE! Ajusta estos nombres a lo que realmente usas
    imagen_estado_map = {
        'mantenimiento.png': ('Mantenimiento', '🛠️'),
        'imagen_cancha_torneo.png': ('Torneo', '🏆'),
        'imagen_lluvia1_cancha.png': ('Lluvia', '🌧️'),  # Nombre común
        'rain.png': ('Lluvia', '🌧️'),     # Nombre alternativo
        'imagen_lluvia.png': ('Lluvia', '🌧️'),  # Otro posible nombre
        'imagen_cancha_normal.png': ('Disponible', None),
        'imagen_cancha_escuela.png': ('Escuela', '👨‍🏫'),  # ¡AGREGADA!
        'default.png': ('Disponible', None),
        'normal.png': ('Disponible', None),
    }

    
    # Organizar reservas por hora
    reservas_por_hora = {}
    horas_disponibles = ['06:00', '07:00', '08:00', '09:00', '10:00', '11:00', 
                         '12:00', '13:00', '14:00', '15:00', '16:00', '17:00', '18:00' , '19:00']
    
    # Inicializar todas las canchas como disponibles
    for hora in horas_disponibles:
        reservas_por_hora[hora] = {}
        for display_name in cancha_display_map.values():
            reservas_por_hora[hora][display_name] = {
                'reservado_por': None,
                'estado': 'Disponible',
                'icono': None,
                'detalle': None,
                'imagen_original': None  # Para depuración
            }
    
    # Marcar canchas reservadas
    for reserva in reservas:
        hora_reserva = reserva.hora
        # Formatear hora
        if ':' in hora_reserva:
            partes = hora_reserva.split(':')
            if len(partes[0]) == 1:  # Hora de un dígito
                hora_reserva = f"0{partes[0]}:{partes[1]}"
        
        # Mapear nombre de cancha
        if reserva.cancha in cancha_display_map:
            display_name = cancha_display_map[reserva.cancha]
        else:
            display_name = reserva.cancha
        
        if hora_reserva in reservas_por_hora and display_name in reservas_por_hora[hora_reserva]:
            reservas_por_hora[hora_reserva][display_name]['reservado_por'] = reserva.reservado_por
            reservas_por_hora[hora_reserva][display_name]['estado'] = 'Reservado'
            reservas_por_hora[hora_reserva][display_name]['icono'] = '👤'
            print(f"  📌 RESERVA: {hora_reserva} - {display_name} por {reserva.reservado_por}")
    
    # Marcar canchas con configuraciones especiales
    for config in configuraciones:
        # Obtener nombre de visualización
        display_name = cancha_display_map.get(config.cancha_numero)
        if not display_name:
            print(f"  ⚠️ Cancha no encontrada en mapeo: {config.cancha_numero}")
            continue
        
        # Obtener nombre de imagen
        imagen_nombre = config.imagen_actual
        print(f"  🔍 Procesando: {display_name} -> Imagen: '{imagen_nombre}'")
        
        # Determinar estado e ícono según imagen
        if imagen_nombre in imagen_estado_map:
            estado, icono = imagen_estado_map[imagen_nombre]
            print(f"    ✅ Estado reconocido: {estado}")
        else:
            # Si la imagen no está en el mapa, mostrarla como texto
            estado = imagen_nombre.replace('.png', '').replace('_', ' ').title()
            icono = '❓'
            print(f"    ⚠️ Estado NO reconocido: '{imagen_nombre}' -> Mostrando como: {estado}")
        
        # Obtener rango de horas
        hora_inicio = config.hora_inicio or '06:00'
        hora_fin = config.hora_fin or '19:00'
        
        # Formatear horas
        def formatear_hora(h):
            if h and ':' in h:
                partes = h.split(':')
                if len(partes[0]) == 1:
                    return f"0{partes[0]}:{partes[1]}"
            return h
        
        hora_inicio = formatear_hora(hora_inicio)
        hora_fin = formatear_hora(hora_fin)
        
        print(f"    ⏰ Rango de horas: {hora_inicio} a {hora_fin}")
        
        # Marcar horas afectadas
        horas_afectadas = 0
        for hora in horas_disponibles:
            if hora_inicio <= hora <= hora_fin:
                if display_name in reservas_por_hora[hora]:
                    celda = reservas_por_hora[hora][display_name]
                    # Solo cambiar si no está reservada
                    if celda['estado'] != 'Reservado':
                        celda['estado'] = estado
                        celda['icono'] = icono
                        celda['imagen_original'] = imagen_nombre
                        
                        # Añadir detalle según tipo
                        if estado == 'Mantenimiento' and config.fecha_inicio_mantenimiento and config.fecha_fin_mantenimiento:
                            celda['detalle'] = f"Mantenimiento programado: {config.fecha_inicio_mantenimiento} a {config.fecha_fin_mantenimiento}"
                        elif estado == 'Torneo':
                            celda['detalle'] = f"Torneo programado ({hora_inicio} a {hora_fin})"
                        elif estado == 'Lluvia':
                            celda['detalle'] = f"Suspensión por lluvia ({hora_inicio} a {hora_fin})"
                        else:
                            celda['detalle'] = f"{estado} ({hora_inicio} a {hora_fin})"
                        
                        horas_afectadas += 1
        
        print(f"    ✅ {horas_afectadas} horas afectadas para {display_name}")
    
    # Depuración final: mostrar cómo quedó todo
    print(f"\n🎯 ESTADO FINAL DE LAS CANCHAS:")
    for hora in ['13:00']:  # Solo mostrar la hora que mencionaste (1 PM)
        print(f"\n🕐 HORA {hora}:")
        for cancha in cancha_display_map.values():
            info = reservas_por_hora[hora][cancha]
            print(f"  {cancha}: {info['estado']} {info['icono'] or ''} "
                  f"(Imagen: {info['imagen_original'] or 'N/A'})")
    
    return render_template('ver_reservas_dia.html',
                         selected_day=selected_day,
                         fecha_display=fecha_display,
                         fecha_str=fecha_str,
                         reservas_por_hora=reservas_por_hora,
                         horas_disponibles=horas_disponibles,
                         canchas=list(cancha_display_map.values()))

@app.route('/exportar_excel', methods=['POST'])
def exportar_reservas_excel():
    """Exportar reservas a Excel - VERSIÓN CON ESCUELA CORREGIDA"""
    if 'nombre' not in session:
        return redirect(url_for('index'))
    
    usuario_actual = Usuario.query.filter_by(nombre=session['nombre']).first()
    if not usuario_actual or usuario_actual.rol != 'admin':
        flash('No tiene permisos de administrador', 'error')
        return redirect(url_for('ver_reservas_dia'))
    
    fecha_inicio = request.form.get('fecha_inicio')
    fecha_fin = request.form.get('fecha_fin')
    
    if not fecha_inicio or not fecha_fin:
        flash('Debe especificar ambas fechas', 'error')
        return redirect(url_for('ver_reservas_dia'))
    
    try:
        # Convertir fechas
        fecha_inicio_dt = datetime.strptime(fecha_inicio, '%Y-%m-%d')
        fecha_fin_dt = datetime.strptime(fecha_fin, '%Y-%m-%d')
        
        if fecha_fin_dt < fecha_inicio_dt:
            flash('La fecha fin no puede ser anterior a la fecha inicio', 'error')
            return redirect(url_for('ver_reservas_dia'))
        
        # =========== VERIFICAR QUÉ IMÁGENES TENEMOS ===========
        print("\n🔍 ANALIZANDO IMÁGENES EN LA BASE DE DATOS...")
        configs_todas = ConfiguracionCancha.query.all()
        
        imagenes_unicas = {}
        for config in configs_todas:
            if config.imagen_actual:
                img = config.imagen_actual
                imagenes_unicas[img] = imagenes_unicas.get(img, 0) + 1
        
        print("📸 Todas las imágenes encontradas en ConfiguracionCancha:")
        for img, count in sorted(imagenes_unicas.items()):
            print(f"  - '{img}': {count} configuraciones")
        
        # Buscar específicamente imágenes relacionadas con escuela
        print("\n🔍 BUSCANDO IMÁGENES DE ESCUELA:")
        imagenes_escuela = [img for img in imagenes_unicas.keys() 
                           if 'escuela' in img.lower()]
        
        if imagenes_escuela:
            print(f"✅ ENCONTRADAS: {imagenes_escuela}")
        else:
            print("⚠️ No se encontraron imágenes con 'escuela' en el nombre")
        
        # =========== OBTENER DATOS PARA EL PERÍODO ===========
        # Generar lista de fechas en formato dd/mm/yyyy
        fecha_actual = fecha_inicio_dt
        fechas_buscar = []
        
        while fecha_actual <= fecha_fin_dt:
            fechas_buscar.append(fecha_actual.strftime('%d/%m/%Y'))
            fecha_actual += timedelta(days=1)
        
        print(f"\n📅 Buscando datos para {len(fechas_buscar)} días")
        
        # 1. OBTENER RESERVAS
        reservas = Reserva.query.filter(Reserva.fecha.in_(fechas_buscar)).all()
        print(f"🎾 Reservas encontradas: {len(reservas)}")
        
        data = []
        
        # Agregar reservas
        for reserva in reservas:
            data.append({
                'Fecha': reserva.fecha,
                'Hora': reserva.hora,
                'Cancha': reserva.cancha,
                'Reservado por': reserva.reservado_por,
                'Estado': 'Reservado',
                'Tipo': 'Reserva',
                'Observaciones': f"Reserva ID: {reserva.id} | Usuario ID: {reserva.usuario_id}",
                'Configurado por': reserva.reservado_por
            })
        
        # 2. OBTENER CONFIGURACIONES ESPECIALES
        configuraciones = ConfiguracionCancha.query.filter(
            ConfiguracionCancha.fecha_especifica.in_(fechas_buscar)
        ).all()
        print(f"⚙️ Configuraciones encontradas: {len(configuraciones)}")
        
        # FUNCIÓN PARA DETERMINAR ESTADO SEGÚN IMAGEN
        def determinar_estado_imagen(imagen_nombre):
            """Determina el estado basado en el nombre exacto de la imagen"""
            if not imagen_nombre:
                return "Disponible", "Cancha disponible"
            
            # Convertir a minúsculas para comparación
            imagen = imagen_nombre.lower()
            
            # MAPEO EXACTO DE TUS IMÁGENES
            mapeo_exacto = {
                # Mantenimiento
                'mantenimiento.png': ('Mantenimiento', '🛠️ Mantenimiento programado'),
                
                # Torneo
                'torneo.png': ('Torneo', '🏆 Torneo programado'),
                
                # Lluvia
                'lluvia.png': ('Lluvia', '🌧️ Suspensión por lluvia'),
                'rain.png': ('Lluvia', '🌧️ Suspensión por lluvia'),
                'imagen_lluvia.png': ('Lluvia', '🌧️ Suspensión por lluvia'),
                
                # ESCUELA DE TENIS (¡TU IMAGEN ESPECÍFICA!)
                'imagen_cancha_escuela.png': ('Escuela', '👨‍🏫 Escuela de tenis'),
                
                # Estados normales
                'imagen_cancha_normal.png': ('Disponible', '✅ Cancha disponible'),
                'default.png': ('Disponible', '✅ Cancha disponible'),
                'normal.png': ('Disponible', '✅ Cancha disponible'),
            }
            
            # Buscar coincidencia exacta primero
            if imagen_nombre in mapeo_exacto:
                return mapeo_exacto[imagen_nombre]
            
            # Buscar por palabras clave si no hay coincidencia exacta
            if 'mantenimiento' in imagen:
                return 'Mantenimiento', '🛠️ Mantenimiento programado'
            elif 'torneo' in imagen:
                return 'Torneo', '🏆 Torneo programado'
            elif 'lluvia' in imagen or 'rain' in imagen:
                return 'Lluvia', '🌧️ Suspensión por lluvia'
            elif 'escuela' in imagen:
                return 'Escuela', '👨‍🏫 Escuela de tenis'
            elif 'normal' in imagen or 'default' in imagen:
                return 'Disponible', '✅ Cancha disponible'
            
            # Si no se reconoce
            nombre_legible = imagen_nombre.replace('.png', '').replace('_', ' ').title()
            return nombre_legible, f'Configuración: {nombre_legible}'
        
        # Procesar cada configuración
        configs_procesadas = 0
        configs_escuela = 0
        
        for config in configuraciones:
            estado, descripcion = determinar_estado_imagen(config.imagen_actual)
            
            # Contar configuraciones de escuela
            if estado == 'Escuela':
                configs_escuela += 1
            
            # Construir observaciones detalladas
            observaciones_partes = [descripcion]
            
            # Quién configuró
            if config.cambiado_por:
                observaciones_partes.append(f"Por: {config.cambiado_por}")
            
            # Rango de mantenimiento (si aplica)
            if config.fecha_inicio_mantenimiento and config.fecha_fin_mantenimiento:
                observaciones_partes.append(
                    f"Mantenimiento: {config.fecha_inicio_mantenimiento} a {config.fecha_fin_mantenimiento}"
                )
            
            # Horario específico
            hora_inicio = config.hora_inicio or '06:00'
            hora_fin = config.hora_fin or '18:00'
            
            if hora_inicio != '06:00' or hora_fin != '18:00':
                observaciones_partes.append(f"Horas: {hora_inicio} a {hora_fin}")
            
            # Día aplicable
            if config.dia_aplicable and config.dia_aplicable != 'ambas':
                observaciones_partes.append(f"Día: {config.dia_aplicable}")
            
            # Unir todas las observaciones
            observaciones = " | ".join(observaciones_partes)
            
            # Determinar tipo para Excel
            if estado == 'Escuela':
                tipo_excel = 'Clase/Escuela'
            elif estado == 'Mantenimiento':
                tipo_excel = 'Mantenimiento'
            elif estado == 'Torneo':
                tipo_excel = 'Evento'
            elif estado == 'Lluvia':
                tipo_excel = 'Clima'
            elif estado == 'Reservado':
                tipo_excel = 'Reserva'
            else:
                tipo_excel = 'Configuración'
            
            data.append({
                'Fecha': config.fecha_especifica,
                'Hora': f"{hora_inicio} - {hora_fin}",
                'Cancha': config.cancha_numero,
                'Reservado por': '-',
                'Estado': estado,
                'Tipo': tipo_excel,
                'Observaciones': observaciones,
                'Configurado por': config.cambiado_por or 'Sistema'
            })
            
            configs_procesadas += 1
        
        print(f"\n📊 RESUMEN DE PROCESAMIENTO:")
        print(f"  - Configuraciones procesadas: {configs_procesadas}")
        print(f"  - Configuraciones de Escuela: {configs_escuela}")
        
        # Mostrar distribución de estados
        if data:
            conteo_estados = {}
            for item in data:
                estado = item['Estado']
                conteo_estados[estado] = conteo_estados.get(estado, 0) + 1
            
            print(f"\n📈 DISTRIBUCIÓN FINAL:")
            for estado, cantidad in sorted(conteo_estados.items()):
                print(f"  - {estado}: {cantidad}")
        
        # =========== CREAR ARCHIVO EXCEL ===========
        if not data:
            df = pd.DataFrame({
                'Información': [
                    'REPORTE DE RESERVAS Y CONFIGURACIONES',
                    f'Período: {fecha_inicio_dt.strftime("%d/%m/%Y")} a {fecha_fin_dt.strftime("%d/%m/%Y")}',
                    'No se encontraron datos para el período seleccionado.'
                ]
            })
            print("⚠️ No hay datos para exportar")
        else:
            df = pd.DataFrame(data)
            
            # Ordenar los datos
            try:
                # Crear columnas para ordenamiento
                df['_FechaDT'] = pd.to_datetime(df['Fecha'], format='%d/%m/%Y', errors='coerce')
                
                # Función para extraer hora de inicio
                def obtener_hora_inicio(hora_str):
                    try:
                        if isinstance(hora_str, str) and ' - ' in hora_str:
                            return hora_str.split(' - ')[0].strip()
                        return str(hora_str)
                    except:
                        return '00:00'
                
                df['_HoraInicio'] = df['Hora'].apply(obtener_hora_inicio)
                
                # Ordenar por fecha, hora y cancha
                df = df.sort_values(['_FechaDT', '_HoraInicio', 'Cancha'])
                
                # Eliminar columnas temporales
                df = df.drop(['_FechaDT', '_HoraInicio'], axis=1)
                
                print("✅ Datos ordenados correctamente")
                
            except Exception as e:
                print(f"⚠️ Error al ordenar, usando orden simple: {e}")
                df = df.sort_values(['Fecha', 'Hora', 'Cancha'])
        
        # Crear el archivo Excel en memoria
        output = BytesIO()
        
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            # Hoja principal con todos los datos
            nombre_hoja_principal = 'Reservas y Configuraciones'
            df.to_excel(writer, sheet_name=nombre_hoja_principal, index=False)
            
            # Si hay datos, crear hojas adicionales
            if data and len(data) > 0:
                try:
                    # Resumen por Fecha
                    resumen_fecha = df.groupby('Fecha').size().reset_index(name='Total Registros')
                    resumen_fecha = resumen_fecha.sort_values('Fecha')
                    resumen_fecha.to_excel(writer, sheet_name='Resumen por Fecha', index=False)
                    
                    # Resumen por Estado
                    resumen_estado = df.groupby('Estado').size().reset_index(name='Cantidad')
                    resumen_estado = resumen_estado.sort_values('Cantidad', ascending=False)
                    resumen_estado.to_excel(writer, sheet_name='Resumen por Estado', index=False)
                    
                    # Resumen por Cancha
                    resumen_cancha = df.groupby('Cancha').size().reset_index(name='Cantidad')
                    resumen_cancha = resumen_cancha.sort_values('Cantidad', ascending=False)
                    resumen_cancha.to_excel(writer, sheet_name='Resumen por Cancha', index=False)
                    
                    print("✅ Hojas de resumen creadas")
                    
                except Exception as e:
                    print(f"⚠️ Error al crear hojas de resumen: {e}")
            
            # Ajustar el ancho de todas las columnas
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    
                    for cell in column:
                        try:
                            cell_value = str(cell.value) if cell.value is not None else ''
                            max_length = max(max_length, len(cell_value))
                        except:
                            pass
                    
                    # Ancho ajustado, máximo 50 caracteres
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        # Preparar el archivo para descarga
        output.seek(0)
        
        # Nombre del archivo con fecha
        nombre_archivo = f"Reporte_Tenis_{fecha_inicio_dt.strftime('%d-%m-%Y')}_al_{fecha_fin_dt.strftime('%d-%m-%Y')}.xlsx"
        
        print(f"\n✅ ARCHIVO GENERADO: {nombre_archivo}")
        print(f"✅ TOTAL REGISTROS EXPORTADOS: {len(data)}")
        
        # Mensaje flash para el usuario
        flash(f'✅ Reporte generadoo exitosamente con {len(data)} registros', 'success')
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=nombre_archivo
        )
        
    except Exception as e:
        print(f"\n❌ ERROR CRÍTICO: {str(e)}")
        import traceback
        traceback.print_exc()
        flash(f'Error al generar reporte: {str(e)}', 'error')
        return redirect(url_for('ver_reservas_dia'))


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=10000)
