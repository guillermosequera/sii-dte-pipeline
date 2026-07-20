# Pipeline DTE SII → PDF → Drive

Pipeline tributario chileno que automatiza el ciclo completo de los Documentos
Tributarios Electrónicos (DTE) recibidos: descarga el respaldo XML masivo desde
el portal público del **Servicio de Impuestos Internos (SII)**, lo transforma en
PDFs con formato de factura (timbre electrónico incluido), los organiza en un
árbol de carpetas Compras/Ventas y los respalda en Google Drive.

Pensado como herramienta personal de respaldo contable, orquestado de punta a
punta por un único script: `demo_orquestador.py`.

## Stack

- **Python 3**
- **Playwright** (Chromium con perfil persistente) — automatización del portal SII
- **xmltodict** — parseo de los sobres `SetDTE` / `DTE`
- **Jinja2** — render de la plantilla HTML de factura
- **WeasyPrint** — conversión HTML → PDF
- **pdf417gen** — generación del timbre electrónico PDF417
- **num2words** — monto total expresado en palabras
- **Google Drive API v3** (`google-api-python-client` + OAuth `InstalledAppFlow`)
- **python-dotenv** — configuración por variables de entorno

## Arquitectura

El flujo se compone de 3 etapas coordinadas por el orquestador:

```
demo_orquestador.py
        │
        ├─▶ FASE 1  bot_sii_auto.py
        │     Bot Playwright que inicia sesión en https://misiir.sii.cl,
        │     navega al historial de DTE recibidos y descarga el XML masivo
        │     por rango de fechas hacia la Bandeja de Entrada.
        │
        ├─▶ FASE 2  procesar_masivo.py  (+ convertir_dte.py)
        │     Lee cada sobre XML (SetDTE/DTE) con xmltodict, renderiza cada
        │     documento con Jinja2 (templates/invoice.html), genera el PDF con
        │     WeasyPrint y el timbre PDF417 con pdf417gen, y enruta cada PDF
        │     en el árbol Compras/Ventas comparando el RUT receptor contra el
        │     RUT de la empresa.
        │
        └─▶ FASE 3  subir_drive.py
              Respalda los PDF en Google Drive (API v3 con OAuth), recreando
              la estructura Empresa > Año > Mes > Compras/Ventas.
```

- **`demo_orquestador.py`** — punto de entrada; ejecuta Fase 1 y Fase 2 en
  secuencia y abre el explorador de archivos para seguir el avance.
- **`convertir_dte.py`** — versión unitaria del conversor XML→PDF (procesa un
  único archivo), útil para pruebas.

## Requisitos previos

1. **Python 3.10+** y `pip`.
2. **Navegadores de Playwright.** Tras instalar las dependencias, descarga
   Chromium con:
   ```bash
   playwright install
   ```
3. **WeasyPrint** requiere librerías nativas (GTK / Pango / Cairo) en algunos
   sistemas. Consulta la [guía de instalación de WeasyPrint](https://doc.courtbouillon.org/weasyprint/stable/first_steps.html)
   para tu sistema operativo.
4. **Proyecto OAuth en Google Cloud** (solo para la Fase 3):
   - Crea un proyecto en [Google Cloud Console](https://console.cloud.google.com/).
   - Habilita la **Google Drive API**.
   - Crea credenciales de tipo **OAuth Client ID → Aplicación de escritorio**.
   - Descarga el archivo y guárdalo como `credentials.json` en la raíz del
     proyecto. En la primera ejecución se abrirá el navegador para autorizar y
     se generará un `token.json` local.
   - **Nunca** subas `credentials.json` ni `token.json` al repositorio (ya están
     en `.gitignore`).

## Instalación

```bash
git clone <URL-DE-TU-REPO>
cd sii-dte-pipeline

python -m venv .venv
# Windows:  .venv\Scripts\activate
# Linux/macOS:  source .venv/bin/activate

pip install -r requirements.txt
playwright install
```

## Configuración

Copia `.env.example` a `.env` y completa tus valores:

```bash
cp .env.example .env
```

| Variable          | Descripción                                                                 |
|-------------------|-----------------------------------------------------------------------------|
| `SII_RUT`         | RUT con el que inicias sesión en el portal SII (leído por el bot).          |
| `SII_CLAVE`       | Clave del portal SII (leída por el bot).                                     |
| `RUT_USUARIO`     | Alias descriptivo del RUT de acceso (opcional).                             |
| `PASSWORD_SII`    | Alias descriptivo de la clave (opcional).                                    |
| `RUT_EMPRESA`     | RUT de tu empresa (formato `12345678-9`); separa Compras vs Ventas.         |
| `NOMBRE_EMPRESA`  | Nombre de tu empresa; se usa como carpeta raíz del árbol de PDFs.           |
| `BANDEJA_ENTRADA` | Carpeta donde se deja/lee el XML masivo (por defecto `./Bandeja_Entrada_SII`).|
| `DRIVE_RUTA_BASE` | Carpeta raíz del árbol de PDFs generados (por defecto `./FacturasSII-Respaldo`).|

## Uso

Ejecuta el pipeline completo:

```bash
python demo_orquestador.py
```

También puedes ejecutar cada etapa por separado:

```bash
python bot_sii_auto.py       # Solo descarga el XML masivo desde el SII
python procesar_masivo.py    # Solo procesa la bandeja de entrada (XML → PDF)
python convertir_dte.py      # Convierte un único XML a PDF (prueba unitaria)
python subir_drive.py        # Sube un PDF de ejemplo a Google Drive
```

## Crédito y dependencia externa

La lógica de conversión XML → PDF (estructura de la plantilla de factura,
mapeo de campos del DTE y timbre PDF417) está inspirada en el excelente
proyecto de código abierto de **tonicanada**:

- **sii_chile_xml_to_pdf** — https://github.com/tonicanada/sii_chile_xml_to_pdf

Este repositorio **no** vendoriza ni importa directamente ese proyecto: la
funcionalidad fue reimplementada de forma independiente. Si deseas usar la
librería original, clónala o instálala por separado siguiendo las instrucciones
de su README. Todo el crédito de la idea y del enfoque de renderizado
corresponde a su autor.

## Descargo de responsabilidad

- Esta es una **herramienta personal de respaldo tributario**. No está afiliada
  ni respaldada por el Servicio de Impuestos Internos de Chile.
- El dominio `misiir.sii.cl` / `sii.cl` corresponde al **portal público** del
  gobierno de Chile; su uso está sujeto a los términos y condiciones del SII.
- Todas las **credenciales, RUTs e identidad de empresa han sido anonimizadas**;
  debes proporcionar los tuyos mediante el archivo `.env` (que nunca se sube al
  repositorio).
- El usuario es el **único responsable** del uso de esta herramienta y de que
  dicho uso sea conforme a los términos de servicio del SII y a la legislación
  vigente. Úsala con moderación y de forma responsable.
