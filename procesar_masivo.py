import os
import io
import base64
import shutil
import glob
import xmltodict
from pathlib import Path
from jinja2 import Environment, FileSystemLoader
from weasyprint import HTML, CSS
from pdf417gen import encode, render_image
from num2words import num2words 
from dotenv import load_dotenv

load_dotenv()

# =========================================================
# CONFIGURACIÓN DE RUTAS Y EMPRESA
# =========================================================
RUT_NUESTRA_EMPRESA = os.getenv("RUT_EMPRESA", "")
NOMBRE_NUESTRA_EMPRESA = os.getenv("NOMBRE_EMPRESA", "MI EMPRESA")

# Ruta de donde el bot saca los XML
RUTA_BANDEJA_ENTRADA = os.getenv("BANDEJA_ENTRADA", "./Bandeja_Entrada_SII")
# Ruta raíz donde se armará el árbol de PDFs (Puede ser la misma u otra de Drive)
RUTA_RAIZ_PDFS = os.getenv("DRIVE_RUTA_BASE", "./FacturasSII-Respaldo")

# =========================================================
# ESCUDO ANTIBLOQUEOS Y OBJETOS (Intacto)
# =========================================================
class SafeMissing(str):
    def __round__(self, ndigits=None): return 0
    def __float__(self): return 0.0
    def __int__(self): return 0
    def __getattr__(self, name): 
        if name.startswith('__'): raise AttributeError(name)
        return self 
    def __bool__(self): return False

class DictObj:
    def __init__(self, in_dict:dict):
        for key, val in in_dict.items():
            key = key.replace('@', '').replace('#', '')
            if isinstance(val, (list, tuple)):
               setattr(self, key, [DictObj(x) if isinstance(x, dict) else x for x in val])
            elif isinstance(val, dict):
               setattr(self, key, DictObj(val))
            else:
               try:
                   if isinstance(val, str):
                       clean_val = val.replace(',', '.').strip()
                       if clean_val == '': val = 0
                       else:
                           val_num = float(clean_val)
                           val = int(val_num) if val_num.is_integer() else val_num
               except (ValueError, TypeError):
                   pass
               setattr(self, key, val)

    def __getattr__(self, name):
        if name.startswith('__'): raise AttributeError(name)
        return SafeMissing('')

def formato_clp(valor):
    try:
        if not valor or str(valor).strip() == '': return "$0"
        numero = int(float(str(valor).replace(',', '.')))
        return f"${numero:,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(valor)

# =========================================================
# MOTOR GENERADOR DE PDF
# =========================================================
def generar_pdf_individual(nodo_dte, carpeta_salida, nombre_archivo):
    """Recibe un solo nodo DTE y lo convierte a PDF en la ruta indicada"""
    try:
        documento = nodo_dte.get('Documento', {})
        encabezado = documento.get('Encabezado', {})
        ted_string = documento.get('TED', '')
        
        tipo_dte = encabezado.get('IdDoc', {}).get('TipoDTE', '00')
        rut_emisor = encabezado.get('Emisor', {}).get('RUTEmisor', 'SRUT').replace('.', '')
        folio = encabezado.get('IdDoc', {}).get('Folio', '0')

        super_dict = {
            'tipo_dte_palabras': "Factura Electrónica" if str(tipo_dte) == "33" else f"Documento Tipo {tipo_dte}",
            'numero_factura': folio,
            'razon_social': encabezado.get('Emisor', {}).get('RznSoc', ''),
            'giro_proveedor': encabezado.get('Emisor', {}).get('GiroEmis', ''),
            'direccion_proveedor': encabezado.get('Emisor', {}).get('DirOrigen', ''),
            'comuna_proveedor': encabezado.get('Emisor', {}).get('CmnaOrigen', ''),
            'ciudad_proveedor': encabezado.get('Emisor', {}).get('CiudadOrigen', ''),
            'rut_proveedor': rut_emisor,
            'receptor_razon_social': encabezado.get('Receptor', {}).get('RznSocRecep', ''),
            'receptor_ciudad': encabezado.get('Receptor', {}).get('CiudadRecep', ''),
            'receptor_giro': encabezado.get('Receptor', {}).get('GiroRecep', ''),
            'receptor_comuna': encabezado.get('Receptor', {}).get('CmnaRecep', ''),
            'receptor_rut': encabezado.get('Receptor', {}).get('RUTRecep', ''),
            'receptor_direccion': encabezado.get('Receptor', {}).get('DirRecep', ''),
            'forma_pago_palabras': "Crédito" if str(encabezado.get('IdDoc', {}).get('FmaPago')) == "2" else "Contado",
            'fecha_vencimiento': encabezado.get('IdDoc', {}).get('FchVenc', ''),
            'monto_neto': encabezado.get('Totales', {}).get('MntNeto', 0),
            'monto_exento': encabezado.get('Totales', {}).get('MntExe', 0),
            'monto_iva': encabezado.get('Totales', {}).get('IVA', 0),
            'monto_total': encabezado.get('Totales', {}).get('MntTotal', 0)
        }
        
        detalle = documento.get('Detalle', [])
        lista_items = [detalle] if isinstance(detalle, dict) else detalle
        
        for item in lista_items:
            if isinstance(item, dict):
                item['codigo'] = item.get('CdgItem', {}).get('VlrCodigo', '') if isinstance(item.get('CdgItem'), dict) else ''
                item['descripcion'] = item.get('NmbItem', '')
                item['qty'] = float(str(item.get('QtyItem', 1)).replace(',', '.'))
                item['rate'] = float(str(item.get('PrcItem', item.get('MontoItem', 0))).replace(',', '.'))
                item['total'] = float(str(item.get('MontoItem', 0)).replace(',', '.'))
        
        super_dict['items'] = lista_items

        if ted_string:
            codigos = encode(str(ted_string), columns=15)
            imagen_barcode = render_image(codigos, scale=3)
            buffered = io.BytesIO()
            imagen_barcode.save(buffered, format="PNG")
            b64_str = "data:image/png;base64," + base64.b64encode(buffered.getvalue()).decode()
            fake_svg = f'<img src="{b64_str}" style="width: 100%; max-height: 3.0cm; object-fit: contain; margin-bottom: 5px;" />'
        else:
            fake_svg = ""

        d_obj = DictObj(super_dict)
        ruta_templates = os.path.join(os.getcwd(), 'templates')

        env = Environment(loader=FileSystemLoader(ruta_templates), autoescape=False)
        env.filters['clp'] = formato_clp
        template = env.get_template('invoice.html') 

        monto_total_numero = int(float(str(super_dict['monto_total']).replace(',', '.')))
        monto_palabras = num2words(monto_total_numero, lang="es").upper() + " PESOS"

        html_renderizado = template.render(
            d=d_obj, 
            fecha_emision_larga=encabezado.get('IdDoc', {}).get('FchEmis', ''),
            monto_total_palabras=monto_palabras,
            verificacion_url="http://www.sii.cl",
            monto_impuesto_y_retenciones=0,
            barcode_svg=fake_svg
        )

        base_url_uri = Path(ruta_templates).resolve().as_uri()
        ruta_css = os.path.join(ruta_templates, 'invoice.css')
        
        os.makedirs(carpeta_salida, exist_ok=True)
        ruta_pdf_salida = os.path.join(carpeta_salida, nombre_archivo)

        HTML(string=html_renderizado, base_url=base_url_uri).write_pdf(
            ruta_pdf_salida,
            stylesheets=[CSS(filename=ruta_css)] if os.path.exists(ruta_css) else None
        )

        print(f"    📄 Creado: {nombre_archivo} -> {carpeta_salida}")
        return True

    except Exception as e:
        print(f"    ❌ Error procesando documento: {e}")
        return False

# =========================================================
# MOTOR DESGARRADOR (PROCESA UN SOBRE Y ENRUTA)
# =========================================================
def procesar_sobre_masivo(ruta_xml_entrada):
    print(f"\n📦 Abriendo sobre masivo: {os.path.basename(ruta_xml_entrada)}")
    
    try:
        with open(ruta_xml_entrada, 'r', encoding='ISO-8859-1') as file:
            xml_data = file.read()
            if xml_data.find('<') > 0:
                xml_data = xml_data[xml_data.find('<'):]
                
            xml_dict = xmltodict.parse(xml_data)

        if 'SetDTE' in xml_dict:
            nodos_dte = xml_dict['SetDTE'].get('DTE', [])
        elif 'DTE' in xml_dict:
            nodos_dte = xml_dict['DTE']
        else:
            print("❌ El archivo no parece ser un DTE o SetDTE válido del SII.")
            return False

        if isinstance(nodos_dte, dict):
            nodos_dte = [nodos_dte]

        print(f"🔍 Se encontraron {len(nodos_dte)} documentos en el sobre. Iniciando enrutamiento...")

        for nodo in nodos_dte:
            encabezado = nodo.get('Documento', {}).get('Encabezado', {})
            
            fecha_emision = encabezado.get('IdDoc', {}).get('FchEmis', '1900-01-01')
            rut_emisor = encabezado.get('Emisor', {}).get('RUTEmisor', '').upper()
            rut_receptor = encabezado.get('Receptor', {}).get('RUTRecep', '').upper()
            
            anio = fecha_emision.split('-')[0]
            mes = fecha_emision.split('-')[1]
            anio_mes = f"{anio}{mes}"
            
            if rut_receptor == RUT_NUESTRA_EMPRESA.upper():
                carpeta_tipo = "Documentos de Compra"
            else:
                carpeta_tipo = "Documentos de Venta"
                
            # Nomenclatura de carpetas de la empresa
            ruta_destino = os.path.join(RUTA_RAIZ_PDFS, NOMBRE_NUESTRA_EMPRESA, anio, anio_mes, carpeta_tipo)
            
            # Nomenclatura del archivo
            tipo_dte = encabezado.get('IdDoc', {}).get('TipoDTE', '00')
            folio = encabezado.get('IdDoc', {}).get('Folio', '0')
            nombre_archivo_pdf = f"{tipo_dte}_{rut_emisor.replace('.', '')}_{folio}.pdf"

            generar_pdf_individual(nodo, ruta_destino, nombre_archivo_pdf)

        return True

    except Exception as e:
        print(f"❌ Error crítico al abrir o procesar el archivo masivo: {e}")
        return False

# =========================================================
# ADMINISTRADOR DE BANDEJA (NUEVO)
# =========================================================
def escanear_bandeja_entrada():
    print("=========================================================")
    print(" 🏭 INICIANDO MOTOR DE PROCESAMIENTO Y ENRUTAMIENTO 🏭")
    print("=========================================================\n")

    if not os.path.exists(RUTA_BANDEJA_ENTRADA):
        print(f"⚠️ La bandeja de entrada no existe: {RUTA_BANDEJA_ENTRADA}")
        return

    carpeta_reciclaje = os.path.join(RUTA_BANDEJA_ENTRADA, "Procesados_XML")
    os.makedirs(carpeta_reciclaje, exist_ok=True)

    archivos_xml = glob.glob(os.path.join(RUTA_BANDEJA_ENTRADA, "*.xml"))
    
    if not archivos_xml:
        print(f"🤷‍♂️ No hay archivos XML nuevos esperando en: {RUTA_BANDEJA_ENTRADA}")
        return

    for archivo in archivos_xml:
        exito = procesar_sobre_masivo(archivo)
        
        # Si se procesó sin reventar, lo movemos a la papelera/procesados
        if exito:
            ruta_final_reciclaje = os.path.join(carpeta_reciclaje, os.path.basename(archivo))
            shutil.move(archivo, ruta_final_reciclaje)
            print(f"♻️ Archivo original archivado en: {ruta_final_reciclaje}\n")
        else:
            print(f"⚠️ El archivo {os.path.basename(archivo)} se mantendrá en la bandeja por errores.\n")

    print("🏁 Todos los lotes han sido procesados y organizados.")

if __name__ == "__main__":
    escanear_bandeja_entrada()