#!/usr/bin/env python3
"""
Script para extraer tablas LOEWDIN POPULATION ANALYSIS y MAYER POPULATION ANALYSIS
de archivos .txt en subcarpetas y generar archivos CSV combinados.
"""

import os
import re
import csv
from pathlib import Path
from typing import List, Tuple, Dict, Optional


class TableExtractor:
    def __init__(self, base_directory: str, exclude_folders: List[str] = None):
        """
        Inicializa el extractor de tablas.
        
        Args:
            base_directory: Directorio base donde buscar las carpetas
            exclude_folders: Lista de carpetas a excluir
        """
        self.base_directory = Path(base_directory)
        self.exclude_folders = exclude_folders or []
        
    def find_txt_files(self, target_folder: str = None) -> Dict[str, Path]:
        """
        Encuentra archivos .txt en una carpeta específica o en todas las subcarpetas.
        
        Args:
            target_folder: Nombre de la carpeta específica a escanear (None para todas)
            
        Returns:
            Diccionario con nombre de carpeta como clave y ruta del archivo .txt como valor
        """
        txt_files = {}
        
        if target_folder:
            # Escanear solo la carpeta específica
            folder_path = self.base_directory / target_folder
            if folder_path.is_dir() and folder_path.name not in self.exclude_folders:
                # Buscar específicamente archivos que contienen "salida" en el nombre
                for txt_file in folder_path.glob("*salida*.txt"):
                    if txt_file.is_file():
                        txt_files[folder_path.name] = txt_file
                        break
        else:
            # Escanear todas las subcarpetas (comportamiento original)
            for folder_path in self.base_directory.iterdir():
                if folder_path.is_dir() and folder_path.name not in self.exclude_folders:
                    # Buscar específicamente archivos que contienen "salida" en el nombre
                    for txt_file in folder_path.glob("*salida*.txt"):
                        if txt_file.is_file():
                            txt_files[folder_path.name] = txt_file
                            break
        
        return txt_files
    
    def extract_table_data(self, file_path: Path, table_name: str) -> List[Tuple[int, str, float]]:
        """
        Extrae datos de una tabla específica de un archivo.
        
        Args:
            file_path: Ruta al archivo de texto
            table_name: Nombre de la tabla a buscar ('LOEWDIN' o 'MAYER')
            
        Returns:
            Lista de tuplas (indice, elemento, valor)
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Buscar todas las ocurrencias de la tabla
        if table_name == 'LOEWDIN':
            pattern = r'\* LOEWDIN POPULATION ANALYSIS \*.*?LOEWDIN ATOMIC CHARGES\s*\n(.*?)\n-------------------------------'
        else:  # MAYER
            pattern = r'\* MAYER POPULATION ANALYSIS \*.*?ATOM\s+NA\s+ZA\s+QA\s+VA\s+BVA\s+FA\s*\n(.*?)(?=\n\s*\n|\s*Mayer bond orders|$)'
        
        matches = re.findall(pattern, content, re.DOTALL)
        
        if not matches:
            return []
        
        # Tomar la última ocurrencia
        last_match = matches[-1].strip()
        
        # Extraer líneas de datos
        lines = [line.strip() for line in last_match.split('\n') if line.strip()]
        
        data = []
        for line in lines:
            if table_name == 'LOEWDIN':
                # Formato: "   0 H :    0.049941"
                match = re.match(r'\s*(\d+)\s+([A-Z][a-z]?)\s*:\s*([-\d\.]+)', line)
                if match:
                    index, element, charge = match.groups()
                    data.append((int(index), element, float(charge)))
            else:  # MAYER
                # Formato: "  0 H      0.9497     1.0000     0.0503     1.0037     1.0037    -0.0000"
                match = re.match(r'\s*(\d+)\s+([A-Z][a-z]?)\s+[-\d\.]+\s+[-\d\.]+\s+([-\d\.]+)', line)
                if match:
                    index, element, qa = match.groups()
                    data.append((int(index), element, float(qa)))
        
        return data
    
    def create_csv(self, folder_name: str, loewdin_data: List[Tuple[int, str, float]], 
                   mayer_data: List[Tuple[int, str, float]], output_path: Path):
        """
        Crea un archivo CSV con los datos de ambas tablas.
        
        Args:
            folder_name: Nombre de la carpeta para el título
            loewdin_data: Datos de la tabla LOEWDIN
            mayer_data: Datos de la tabla MAYER
            output_path: Ruta donde guardar el CSV
        """
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Escribir tabla LOEWDIN
            writer.writerow([f'LOEWDIN POPULATION ANALYSIS - {folder_name}'])
            writer.writerow(['Atom', 'Loewdin_Charge'])
            
            for index, element, charge in loewdin_data:
                # Sumar 1 al índice y concatenar con elemento
                atom_label = f"{index + 1} {element}"
                writer.writerow([atom_label, charge])
            
            writer.writerow([])  # Línea en blanco
            
            # Escribir tabla MAYER
            writer.writerow([f'MAYER POPULATION ANALYSIS - {folder_name}'])
            writer.writerow(['Atom', 'QA'])
            
            for index, element, qa in mayer_data:
                # Sumar 1 al índice y concatenar con elemento
                atom_label = f"{index + 1} {element}"
                writer.writerow([atom_label, qa])
    
    def process_folder(self, target_folder: str = None):
        """
        Procesa una carpeta específica o todas las carpetas y genera los archivos CSV.
        
        Args:
            target_folder: Nombre de la carpeta específica a procesar (None para todas)
        """
        txt_files = self.find_txt_files(target_folder)
        
        if not txt_files:
            if target_folder:
                print(f"No se encontraron archivos .txt en la carpeta '{target_folder}'.")
            else:
                print("No se encontraron archivos .txt para procesar.")
            return
        
        if target_folder:
            print(f"Procesando carpeta específica: {target_folder}")
        else:
            print(f"Procesando {len(txt_files)} carpetas...")
        
        for folder_name, txt_path in txt_files.items():
            print(f"\nProcesando: {folder_name}")
            
            # Extraer datos de ambas tablas
            loewdin_data = self.extract_table_data(txt_path, 'LOEWDIN')
            mayer_data = self.extract_table_data(txt_path, 'MAYER')
            
            if not loewdin_data:
                print(f"  ⚠️  No se encontró tabla LOEWDIN en {folder_name}")
                continue
            
            if not mayer_data:
                print(f"  ⚠️  No se encontró tabla MAYER en {folder_name}")
                continue
            
            print(f"  ✓ LOEWDIN: {len(loewdin_data)} átomos")
            print(f"  ✓ MAYER: {len(mayer_data)} átomos")
            
            # Crear archivo CSV
            output_path = self.base_directory / f"{folder_name}.csv"
            self.create_csv(folder_name, loewdin_data, mayer_data, output_path)
            
            print(f"  ✓ CSV creado: {output_path}")
        
        print(f"\n✅ Proceso completado. Se generaron {len(txt_files)} archivos CSV.")


def main():
    """
    Función principal para ejecutar el script.
    """
    print("=" * 60)
    print("Extractor de Tablas LOEWDIN y MAYER")
    print("=" * 60)
    
    # Configuración - obtener el directorio donde está el script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    print(f"Directorio del script: {script_dir}")
    
    # Pedir solo el nombre de la carpeta
    folder_name = input("Ingrese el nombre de la carpeta a procesar (ej: modelos5_pa): ").strip()
    
    if not folder_name:
        print("❌ Debe ingresar un nombre de carpeta.")
        return
    
    # Construir la ruta completa desde el directorio del script
    base_directory = os.path.join(script_dir, folder_name)
    
    if not os.path.exists(base_directory):
        print(f"❌ La carpeta '{folder_name}' no existe en el directorio del script.")
        print(f"   Ruta buscada: {base_directory}")
        
        # También buscar en el directorio padre
        parent_dir = os.path.dirname(script_dir)
        alt_path = os.path.join(parent_dir, folder_name)
        print(f"   Ruta alternativa: {alt_path}")
        
        if os.path.exists(alt_path):
            print(f"✅ Se encontró la carpeta en la ruta alternativa, usando esa ruta.")
            base_directory = alt_path
        else:
            return
    
    # Carpetas a excluir
    exclude_input = input("Ingrese carpetas a excluir (separadas por coma, ej: esp maps): ").strip()
    exclude_folders = [folder.strip() for folder in exclude_input.split(',')] if exclude_input else []
    
    # Opción de procesar carpeta específica
    specific_folder = input("Ingrese subcarpeta específica a procesar (deje vacío para procesar todas): ").strip()
    specific_folder = specific_folder if specific_folder else None
    
    print(f"\nDirectorio base: {base_directory}")
    print(f"Carpetas excluidas: {exclude_folders if exclude_folders else 'Ninguna'}")
    print(f"Subcarpeta específica: {specific_folder if specific_folder else 'Todas'}")
    print("-" * 60)
    
    # Crear extractor y procesar
    extractor = TableExtractor(base_directory, exclude_folders)
    extractor.process_folder(specific_folder)


if __name__ == "__main__":
    main()
