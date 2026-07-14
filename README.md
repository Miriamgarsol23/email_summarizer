# 📧 AI Email Summarizer & Auto-Triage Assistant

**Autora: Miriam García Sollo**

![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![DeepSeek](https://img.shields.io/badge/AI-DeepSeek_LLM-4F81BD?logo=openai)
![GitHub Actions](https://img.shields.io/badge/CI%2FCD-GitHub_Actions-2088FF?logo=github-actions)
![Pandas](https://img.shields.io/badge/Data-Pandas_Excel-150458?logo=pandas)

Pipeline en Python totalmente automatizado que se conecta a varias cuentas de correo (Gmail, Outlook), extrae los correos no leídos recientes y usa **DeepSeek (LLM)** para triarlos y resumirlos en un informe HTML diario con diseño moderno.

Además del informe, el script **construye automáticamente una base de datos histórica en Excel** y **marca en silencio como leídos** el spam/promociones para mantener la bandeja de entrada limpia.

> 🌍 **Este repositorio es público y genérico**: no contiene ningún correo, contraseña ni clave de nadie. Cualquier persona puede copiar este proyecto y ponerlo en marcha con **sus propias cuentas de correo y su propia clave de IA**, sin tocar el código. Toda la configuración personal vive en Secrets/variables de entorno, nunca en el repositorio. Ver la sección [🧑‍💻 Usar este proyecto con tu propio correo](#-usar-este-proyecto-con-tu-propio-correo) más abajo.
>
> *Nota para la propietaria del repositorio*: para que aparezca el botón verde **"Use this template"** (más cómodo para otros usuarios que el "Fork"), activa **Settings → General → Template repository**.

## 🌟 Características

- **🧠 Auto-triaje inteligente**: el LLM clasifica cada correo en `URGENTE`, `EVENTOS` o `INFORMATIVO`.
- **🧹 Eliminación de spam**: identifica alertas de seguridad, newsletters genéricos y spam, y los marca como leídos (`\Seen`) vía IMAP.
- **📊 Histórico en Excel**: extrae metadatos estructurados (remitente, fecha, categoría, acciones, enlaces) y los añade a `historico_correos.xlsx`, que se adjunta al correo diario.
- **🎨 Diseño cuidado**: HTML responsive estilo Apple/Notion con badges y botones.
- **☁️ Ejecución en la nube o local**: GitHub Actions (cron) o Windows Task Scheduler.

## 🚀 Cómo funciona

1. **Lectura IMAP**: se conecta a las cuentas configuradas y descarga los correos de las últimas 24 h.
2. **Procesado con IA**: envía el contenido a la API de DeepSeek con un esquema JSON estricto.
3. **Estructuración de datos**: genera el HTML, extrae los UIDs de la basura y los datos para Excel.
4. **Acción**:
   - Actualiza `historico_correos.xlsx` (Pandas + Openpyxl).
   - Marca la basura como leída vía IMAP.
   - Envía el resumen final (con el Excel adjunto) por SMTP a tu dirección principal.

## 🛠️ Instalación

### 1. Requisitos
- Python 3.10+
- Una API Key de DeepSeek: https://platform.deepseek.com/api_keys
- Contraseñas de aplicación para tus cuentas de correo (las contraseñas normales no funcionan si tienes verificación en dos pasos, que es obligatoria para generar contraseñas de aplicación).

### 2. Instalación local
```bash
git clone https://github.com/TU_USUARIO/email_summarizer.git
cd email_summarizer
pip install -r requirements.txt
```
(Sustituye `TU_USUARIO` por tu propio nombre de usuario de GitHub, tras hacer fork o "Use this template" como se explica en la siguiente sección.)

### 3. Variables de entorno
Copia `.env.example` como `.env` y rellena tus datos:
```bash
cp .env.example .env
```
```env
DEEPSEEK_API_KEY=tu_clave_api_deepseek
DESTINO_EMAIL=tu_correo_principal@gmail.com

# Cuenta 1 (Gmail)
GMAIL_EMAIL_1=cuenta1@gmail.com
GMAIL_APP_PASSWORD_1=abcd efgh ijkl mnop

# Cuenta 2 (Outlook, opcional)
OUTLOOK_EMAIL_1=cuenta2@outlook.com
OUTLOOK_APP_PASSWORD_1=xxxx xxxx xxxx xxxx
```

### 4. Ejecución manual
```bash
python resumen_correos.py
```
O usa `programar_tarea.bat` (Windows) para programarlo automáticamente a las 09:00 AM con el Programador de tareas de Windows.

## ☁️ Desplegar en GitHub Actions (gratis, en la nube)

1. Sube este proyecto a un repositorio en tu cuenta de GitHub.
2. Ve a **Settings → Secrets and variables → Actions → New repository secret** y añade cada variable de tu `.env` como un Secret (nunca subas el `.env` real al repositorio).
3. Ve a **Settings → Actions → General → Workflow permissions** y activa **"Read and write permissions"** (necesario para que el workflow pueda commitear el Excel actualizado).
4. El workflow en `.github/workflows/cron.yml` se ejecutará automáticamente cada día a las 07:00 UTC (09:00 en España en horario de verano), o puedes lanzarlo manualmente desde la pestaña **Actions → Resumen Diario de Mis Correos → Run workflow**.

## 🧑‍💻 Usar este proyecto con tu propio correo

Este repositorio es **público** y no contiene datos de nadie: todo el mundo puede usarlo con sus propias cuentas siguiendo estos pasos, sin modificar ni una línea del código.

### Paso 1 — Consigue tu propia copia del repositorio
En la parte superior de esta página de GitHub, pulsa:
- **"Use this template"** (si el propietario lo ha habilitado como plantilla), o
- **"Fork"** para crear tu propia copia independiente en tu cuenta.

Ambas opciones te dan un repositorio propio donde configurar tus Secrets, totalmente separado del original.

### Paso 2 — Genera tus propias credenciales
Nadie más puede ver ni usar estas claves; son solo tuyas y se guardan cifradas por GitHub:
- **Gmail**: activa la verificación en 2 pasos → genera una "contraseña de aplicación" en https://myaccount.google.com/apppasswords
- **Outlook** (opcional): mismo proceso en https://account.live.com/proofs/AppPassword
- **DeepSeek**: crea tu API key en https://platform.deepseek.com/api_keys

### Paso 3 — Configura tus Secrets en tu copia del repositorio
En **tu** repositorio (el fork/copia, no el original): **Settings → Secrets and variables → Actions → New repository secret**. Añade:
- `GMAIL_EMAIL_1`, `GMAIL_APP_PASSWORD_1` (y `_2`, `_3`... si tienes más cuentas)
- `OUTLOOK_EMAIL_1`, `OUTLOOK_APP_PASSWORD_1` (opcional)
- `DESTINO_EMAIL` — a qué dirección quieres recibir el resumen
- `DEEPSEEK_API_KEY`

### Paso 4 — Activa permisos de escritura
**Settings → Actions → General → Workflow permissions** → marca **"Read and write permissions"** → Save.

### Paso 5 — Actívalo
Ve a la pestaña **Actions** de tu repositorio, acepta la activación de workflows si te lo pide GitHub, y lanza una ejecución manual con **Run workflow** para probarlo. A partir de ahí correrá solo cada día a la hora programada en `cron.yml`.

> 🔒 **Nota de seguridad**: tus Secrets viven únicamente en tu copia del repositorio y nunca son visibles ni accesibles para el dueño del repositorio original, ni para nadie que solo tenga acceso de lectura al código. Los Secrets tampoco se imprimen en los logs de GitHub Actions (GitHub los enmascara automáticamente). Aun así, mantén tu repositorio como privado si prefieres que nadie vea siquiera la existencia de tu automatización — el código funciona igual en público o en privado.

> ⏰ **Personalizar el horario**: si quieres que el resumen te llegue a otra hora, edita la línea `cron:` en `.github/workflows/cron.yml` (usa hora UTC). Por ejemplo, `'0 6 * * *'` lo ejecutaría a las 08:00 en horario de verano español.

## 🛡️ Privacidad y seguridad
El script procesa tus correos localmente (o en un runner seguro de GitHub Actions) y solo envía el texto a la API del LLM. **Nunca subas tu `.env` real ni tus contraseñas al repositorio** — el `.gitignore` incluido ya excluye `.env` por ti.

---
© Miriam García Sollo
