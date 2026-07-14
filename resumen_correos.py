"""
AI Email Summarizer & Auto-Triage Assistant
Autora: Miriam García Sollo
"""

import os
import json
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import pandas as pd
from datetime import date, timedelta
import time
from imap_tools import MailBox, A, MailMessageFlags
from dotenv import load_dotenv
import openai

# Cargar variables de entorno desde el archivo .env (en local; en GitHub Actions
# las variables ya vienen inyectadas como Secrets, load_dotenv no hace nada si no hay .env)
load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

if DEEPSEEK_API_KEY:
    client = openai.OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com")
else:
    client = None

# Servidores IMAP por proveedor
SERVIDORES_IMAP = {
    "GMAIL": "imap.gmail.com",
    "OUTLOOK": "outlook.office365.com",  # imap-mail.outlook.com está obsoleto
}


def obtener_cuentas(proveedor):
    """Obtiene todas las cuentas configuradas (ej. GMAIL_EMAIL_1, GMAIL_EMAIL_2, etc.)"""
    cuentas = []
    i = 1
    while True:
        email = os.getenv(f"{proveedor}_EMAIL_{i}")
        password = os.getenv(f"{proveedor}_APP_PASSWORD_{i}")
        if email and password:
            cuentas.append((email, password))
            i += 1
        else:
            break

    # Retrocompatibilidad (si solo usó GMAIL_EMAIL sin número)
    if not cuentas:
        email = os.getenv(f"{proveedor}_EMAIL")
        password = os.getenv(f"{proveedor}_APP_PASSWORD")
        if email and password:
            cuentas.append((email, password))

    return cuentas


def obtener_correos(email_address, password, server, dias=1):
    if not email_address or not password:
        return []

    correos_texto = []
    fecha_limite = date.today() - timedelta(days=dias)

    try:
        with MailBox(server).login(email_address, password) as mailbox:
            for msg in mailbox.fetch(A(date_gte=fecha_limite)):
                texto_cuerpo = msg.text[:1200] if msg.text else (msg.html[:1200] if msg.html else "")
                fecha_str = msg.date.strftime('%Y-%m-%d %H:%M') if msg.date else "Desconocida"
                texto = (
                    f"[ID: {email_address}|{msg.uid}] Fecha: {fecha_str}\n"
                    f"Cuenta Destino: {email_address}\n"
                    f"De: {msg.from_}\n"
                    f"Asunto: {msg.subject}\n"
                    f"Cuerpo:\n{texto_cuerpo}...\n"
                )
                correos_texto.append(texto)
        return correos_texto
    except Exception as e:
        print(f"Error al conectar con {email_address}: {e}")
        return []


def generar_resumen(correos):
    if not correos:
        return "<p>No se encontraron correos nuevos para resumir hoy.</p>", [], []

    if not client:
        return "<p>Error: No se ha configurado la API Key de DeepSeek (DEEPSEEK_API_KEY).</p>", [], []

    texto_completo = "\n\n---\n\n".join(correos)

    prompt = f"""
Eres un asistente ejecutivo de alto nivel experto en productividad.
Tu tarea es analizar los siguientes correos electrónicos de las últimas 24 horas y generar un resumen impecable, visualmente atractivo y MUY DETALLADO.

REGLAS ESTRICTAS DE CONTENIDO:
1. IGNORA por completo correos irrelevantes: alertas de seguridad de Google (como inicios de sesión o creación de contraseñas de aplicación), correos de prueba del sistema, notificaciones de redes sociales sin importancia, y spam.
2. Aporta VALOR: No hagas simplemente una lista básica. Para cada correo importante, extrae la información más relevante, contexto útil, precios, detalles clave e incluye los ENLACES (usando la etiqueta <a> de HTML) si los encuentras en el cuerpo del texto para que el usuario pueda hacer clic directamente.
3. Especifica siempre a qué cuenta llegó el correo usando el dato "Cuenta Destino". Usa una etiqueta visual sutil (ej. una "pill" o texto pequeño) que diga "Recibido en: tu_correo@...".
4. Categoriza los correos estrictamente en estas 3 secciones (si no hay correos para una sección, no la muestres):
   - 🔴 URGENTE Y ACCIÓN REQUERIDA (Cosas que requieren atención, registros pendientes, etc.).
   - 🗓️ CITAS Y EVENTOS (Fechas, horarios, reuniones, vuelos).
   - ℹ️ INFORMATIVO (Otros correos de interés explicados con buen nivel de detalle).

REGLAS ESTRICTAS DE FORMATO (JSON):
Debes devolver ÚNICAMENTE un objeto JSON válido con exactamente tres claves:
1. "html_resumen": Un string que contenga todo el código HTML del resumen.
2. "ids_basura": Un array de strings con los IDs de los correos que sean promociones, spam o alertas de seguridad irrelevantes. Los IDs tienen el formato "correo@dominio.com|12345" que encontrarás al principio de cada correo. Si no hay basura, devuelve un array vacío [].
3. "datos_excel": Un array de objetos JSON con información estructurada de cada correo importante (solo los correos que incluyas en el resumen). Cada objeto debe tener:
   - "Fecha": (string) Extraída del correo.
   - "Cuenta Destino": (string) Extraída del correo.
   - "Remitente": (string)
   - "Asunto": (string)
   - "Categoría": (string) "Urgente", "Eventos" o "Informativo".
   - "Enlaces": (string) Enlaces relevantes encontrados (separados por comas si hay varios, o "Ninguno").
   - "Acciones a realizar": (string) Breve descripción de qué se debe hacer o "Ninguna".

REGLAS PARA EL HTML DENTRO DE "html_resumen":
ATENCIÓN: El valor de esta clave DEBE ser código HTML 100% real (usando etiquetas <div>, <span>, <h1>, <p>, <a>, etc.). ¡PROHIBIDO USAR MARKDOWN como **negritas** o listas con guiones! Escribe cada elemento con su etiqueta HTML correspondiente y sus estilos en el atributo style="".
1. Crea un diseño ultra-moderno, limpio y minimalista (estilo Apple o Notion) usando CSS en línea (inline).
2. Envuelve todo en un contenedor con fondo general gris muy claro (#f4f4f5) y padding de 20px.
3. Dentro, crea un contenedor principal blanco (#ffffff) centrado, ancho máximo 650px, bordes redondeados (12px), padding de 30px, y sombra suave (box-shadow: 0 4px 12px rgba(0,0,0,0.05)).
4. Usa tipografía sans-serif limpia: font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif. Color de texto principal: #3f3f46.
5. Encabezado principal del correo: Título grande, color #18181b, con un icono elegante y un subtítulo gris sutil.
6. Títulos de cada categoría (Urgente, Eventos, Informativo): Usa bordes inferiores (border-bottom: 2px solid #e4e4e7), margin-top de 30px, color oscuro, y emojis integrados con elegancia.
7. PARA CADA CORREO: Usa una "tarjeta" individual (div con background #fafafa, border 1px solid #e4e4e7, border-radius 8px, padding 16px, margin-bottom 16px).
8. La etiqueta "Recibido en:" debe ser un badge moderno: background #f4f4f5, color #71717a, padding 4px 10px, border-radius 12px, font-size 12px, font-weight 600, display inline-block, margin-bottom 10px.
9. Los enlaces (<a>) deben ser azules y limpios (color: #2563eb, text-decoration: none, font-weight: 500). Enlaces muy importantes pueden parecer botones (padding 8px 12px, bg azul, texto blanco, border-radius 6px).

Correos a resumir:
{texto_completo}
    """

    max_retries = 3
    response = None
    for attempt in range(max_retries):
        try:
            response = client.chat.completions.create(
                model='deepseek-chat',
                response_format={"type": "json_object"},
                messages=[
                    {"role": "system", "content": "Eres un asistente experto en organizar correos y extraer JSON estructurado."},
                    {"role": "user", "content": prompt}
                ]
            )
            break
        except Exception as e:
            if attempt < max_retries - 1:
                print(f"Error con DeepSeek (intento {attempt + 1}/{max_retries}): {e}. Reintentando en 15s...")
                time.sleep(15)
            else:
                return f"<h3>Hubo un error al generar el resumen después de {max_retries} intentos:</h3><p>{e}</p>", [], []

    content_str = response.choices[0].message.content.strip()
    try:
        data = json.loads(content_str)
        html_content = data.get("html_resumen", "<p>Error al extraer el HTML del JSON.</p>")
        ids_basura = data.get("ids_basura", [])
        datos_excel = data.get("datos_excel", [])

        html_content = html_content.strip()
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.startswith("```"):
            html_content = html_content[3:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]

    except json.JSONDecodeError as e:
        html_content = f"<p>Error procesando el JSON de DeepSeek: {e}</p><p>Respuesta cruda: {content_str}</p>"
        ids_basura = []
        datos_excel = []

    return html_content.strip(), ids_basura, datos_excel


def actualizar_excel(datos_nuevos, archivo_excel="historico_correos.xlsx"):
    if not datos_nuevos:
        return

    df_nuevos = pd.DataFrame(datos_nuevos)

    columnas = ["Fecha", "Cuenta Destino", "Remitente", "Asunto", "Categoría", "Enlaces", "Acciones a realizar"]
    for col in columnas:
        if col not in df_nuevos.columns:
            df_nuevos[col] = ""

    df_nuevos = df_nuevos[columnas]

    if os.path.exists(archivo_excel):
        try:
            df_existente = pd.read_excel(archivo_excel)
            df_final = pd.concat([df_existente, df_nuevos], ignore_index=True)
        except Exception as e:
            print(f"Error al leer el excel existente: {e}")
            df_final = df_nuevos
    else:
        df_final = df_nuevos

    try:
        with pd.ExcelWriter(archivo_excel, engine='openpyxl') as writer:
            df_final.to_excel(writer, index=False, sheet_name='Histórico')
            worksheet = writer.sheets['Histórico']

            from openpyxl.styles import Font, PatternFill, Alignment
            from openpyxl.utils import get_column_letter

            header_font = Font(bold=True, color="FFFFFF")
            header_fill = PatternFill(start_color="4F81BD", end_color="4F81BD", fill_type="solid")

            for cell in worksheet["1:1"]:
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = Alignment(horizontal="center", vertical="center")

            for col_num, column_cells in enumerate(worksheet.columns, 1):
                max_length = 0
                col_letter = get_column_letter(col_num)
                for cell in column_cells:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except Exception:
                        pass

                if max_length > 60:
                    worksheet.column_dimensions[col_letter].width = 60
                    for cell in column_cells:
                        cell.alignment = Alignment(wrap_text=True, vertical="top")
                else:
                    worksheet.column_dimensions[col_letter].width = max_length + 2
                    for cell in column_cells:
                        if cell.row > 1:
                            cell.alignment = Alignment(vertical="top")

            worksheet.freeze_panes = "A2"

        print(f"Archivo {archivo_excel} actualizado y formateado correctamente con {len(datos_nuevos)} nuevos registros.")
    except Exception as e:
        print(f"Error al guardar el excel: {e}")


def marcar_como_leidos(email_address, password, server, uids):
    """Se conecta al buzón y marca la lista de UIDs como leídos (\\Seen)"""
    if not uids:
        return

    print(f"Marcando {len(uids)} correos basura como leídos en {email_address}...")
    try:
        with MailBox(server).login(email_address, password) as mailbox:
            mailbox.flag(uids, MailMessageFlags.SEEN, True)
            print("Correos basura marcados como leídos exitosamente.")
    except Exception as e:
        print(f"Error al marcar correos en {email_address}: {e}")


def enviar_correo(destinatario, correo_origen, password_origen, asunto, cuerpo, archivo_adjunto=None):
    if not correo_origen or not password_origen:
        print("Faltan credenciales de origen para enviar el correo.")
        return

    msg = MIMEMultipart()
    msg['From'] = correo_origen
    msg['To'] = destinatario
    msg['Subject'] = asunto

    msg.attach(MIMEText(cuerpo, 'html', 'utf-8'))

    if archivo_adjunto and os.path.exists(archivo_adjunto):
        try:
            with open(archivo_adjunto, "rb") as attachment:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(attachment.read())
            encoders.encode_base64(part)
            part.add_header(
                "Content-Disposition",
                f"attachment; filename= {os.path.basename(archivo_adjunto)}",
            )
            msg.attach(part)
        except Exception as e:
            print(f"Error al adjuntar el archivo: {e}")

    try:
        server = smtplib.SMTP('smtp.gmail.com', 587)
        server.starttls()
        server.login(correo_origen, password_origen)
        server.sendmail(correo_origen, destinatario, msg.as_string())
        server.quit()
        print("¡Resumen enviado correctamente a tu correo!")
    except Exception as e:
        print(f"Error al enviar el correo: {e}")


def main():
    print("Iniciando automatización de resumen de correos multicuentas...")
    todos_los_correos = []

    cuentas_gmail = obtener_cuentas("GMAIL")
    cuentas_outlook = obtener_cuentas("OUTLOOK")

    if not cuentas_gmail and not cuentas_outlook:
        print("Error: No se han configurado cuentas de correo en el archivo .env / Secrets.")
        return

    for email, password in cuentas_gmail:
        print(f"Obteniendo correos de Gmail: {email}...")
        todos_los_correos.extend(obtener_correos(email, password, SERVIDORES_IMAP["GMAIL"]))

    for email, password in cuentas_outlook:
        print(f"Obteniendo correos de Outlook: {email}...")
        todos_los_correos.extend(obtener_correos(email, password, SERVIDORES_IMAP["OUTLOOK"]))

    print(f"Se descargaron un total de {len(todos_los_correos)} correos recientes.")

    print("Generando el resumen con Inteligencia Artificial...")
    resumen, ids_basura, datos_excel = generar_resumen(todos_los_correos)

    archivo_excel = "historico_correos.xlsx"
    if datos_excel:
        print("Actualizando histórico de Excel...")
        actualizar_excel(datos_excel, archivo_excel)

    if ids_basura:
        print(f"Se identificaron {len(ids_basura)} correos como basura/promociones.")
        basura_por_cuenta = {}
        for item in ids_basura:
            if "|" in item:
                cuenta, uid = item.split("|", 1)
                basura_por_cuenta.setdefault(cuenta, []).append(uid)

        for cuenta_objetivo, uids in basura_por_cuenta.items():
            for email, password in cuentas_gmail:
                if email == cuenta_objetivo:
                    marcar_como_leidos(email, password, SERVIDORES_IMAP["GMAIL"], uids)
            for email, password in cuentas_outlook:
                if email == cuenta_objetivo:
                    marcar_como_leidos(email, password, SERVIDORES_IMAP["OUTLOOK"], uids)
    else:
        print("No se encontraron correos basura para descartar.")

    print("Preparando envío del resumen...")

    destinatario = os.getenv("DESTINO_EMAIL")

    if not destinatario:
        destinatario = cuentas_gmail[0][0] if cuentas_gmail else cuentas_outlook[0][0]

    remitente_email = cuentas_gmail[0][0] if cuentas_gmail else None
    remitente_password = cuentas_gmail[0][1] if cuentas_gmail else None

    if remitente_email and remitente_password:
        adjunto = archivo_excel if os.path.exists(archivo_excel) else None
        enviar_correo(destinatario, remitente_email, remitente_password, "🤖 Tu Resumen Diario Multicuentas - 9:00 AM", resumen, adjunto)
    else:
        print("Error: Se necesita al menos una cuenta de Gmail configurada (GMAIL_EMAIL_1) para poder ENVIAR el email de resumen.")

    print("Proceso finalizado con éxito.")


if __name__ == "__main__":
    main()
