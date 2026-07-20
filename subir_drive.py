import os
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# Permisos para leer y escribir en Drive
SCOPES = ['https://www.googleapis.com/auth/drive.file']

def autenticar_drive():
    """Autentica al bot en Google Drive usando el archivo credentials.json"""
    creds = None
    # Si ya se logueó antes, usa el token guardado
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', SCOPES)
    # Si no, abre el navegador para pedirle permisos al usuario
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('drive', 'v3', credentials=creds)

def obtener_o_crear_carpeta(servicio, nombre_carpeta, id_padre=None):
    """Lógica tipo FluxDocAI: Busca la carpeta. Si no existe, la crea."""
    query = f"name='{nombre_carpeta}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    if id_padre:
        query += f" and '{id_padre}' in parents"
    
    resultados = servicio.files().list(q=query, spaces='drive', fields='files(id, name)').execute()
    carpetas = resultados.get('files', [])

    if not carpetas: # Si no existe, la crea
        metadata = {
            'name': nombre_carpeta,
            'mimeType': 'application/vnd.google-apps.folder'
        }
        if id_padre:
            metadata['parents'] = [id_padre]
            
        carpeta = servicio.files().create(body=metadata, fields='id').execute()
        return carpeta.get('id')
    else:
        return carpetas[0].get('id')

def subir_pdf_ordenado(ruta_pdf, empresa, anio, mes, tipo_doc):
    """
    Sube un PDF organizándolo en: Empresa > Año > Mes > Compra/Venta
    Ej: 'Tech SpA' > '2024' > 'Enero' > 'Compras'
    """
    servicio = autenticar_drive()
    print(f"📦 Estructurando directorios para: {empresa} / {anio} / {mes} / {tipo_doc}...")

    # 1. Carpeta de la Empresa
    id_empresa = obtener_o_crear_carpeta(servicio, empresa)
    
    # 2. Carpeta del Año
    id_anio = obtener_o_crear_carpeta(servicio, str(anio), id_empresa)
    
    # 3. Carpeta del Mes
    id_mes = obtener_o_crear_carpeta(servicio, mes, id_anio)
    
    # 4. Carpeta Compra o Venta
    nombre_subcarpeta = "Compras" if tipo_doc.lower() == "compra" else "Ventas"
    id_destino_final = obtener_o_crear_carpeta(servicio, nombre_subcarpeta, id_mes)

    # 5. Subir el Archivo
    nombre_archivo = os.path.basename(ruta_pdf)
    print(f"🚀 Subiendo archivo: {nombre_archivo} a la carpeta '{nombre_subcarpeta}'...")
    
    metadata_archivo = {
        'name': nombre_archivo,
        'parents': [id_destino_final]
    }
    media = MediaFileUpload(ruta_pdf, mimetype='application/pdf', resumable=True)
    
    archivo = servicio.files().create(body=metadata_archivo, media_body=media, fields='id').execute()
    print(f"✅ ¡Archivo subido exitosamente! ID en Drive: {archivo.get('id')}\n")

if __name__ == "__main__":
    # EJEMPLO DE USO PARA LA DEMOSTRACIÓN:
    # Asegúrate de tener un PDF local de prueba y tu archivo credentials.json de Google Cloud
    try:
        subir_pdf_ordenado(
            ruta_pdf="Factura_Oficial_Convertida.pdf",
            empresa="Empresa_Ejemplo_SpA",
            anio="2024", 
            mes="01-Enero", 
            tipo_doc="compra" # o "venta"
        )
    except Exception as e:
        print("⚠️ Para que este script funcione, recuerda descargar tu 'credentials.json' desde Google Cloud Console.")
        print(f"Error técnico: {e}")