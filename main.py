# =============================================================================
# Gratlang — Traducteur de documents PDF
# Fichier principal : main.py
# Compatible : Windows, Linux, macOS
# Interface multilingue : FR, EN, ES, DE, ZH
#
# Copyright (C) 2026 Graig Junior Kihounghat
# Auteur : Graig Junior Kihounghat
# GitHub    : https://github.com/jrgraig
# LinkedIn  : https://www.linkedin.com/in/jrgraig
# Instagram : https://instagram.com/jr.graig
# Licence : GNU Affero General Public License v3.0 (AGPL-3.0) — voir LICENSE
# =============================================================================

# --- Imports pour l'interface graphique ---
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font as tkfont

# --- Imports utilitaires ---
from pathlib import Path
import threading
import os
import sys
import re
import time
import queue
import subprocess

# --- Import pour le chargement du logo (Pillow) ---
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# --- Import pour la manipulation des PDF (PyMuPDF / fitz) ---
try:
    import pymupdf as fitz  # PyMuPDF récent
    PYMUPDF_AVAILABLE = True
except ImportError:
    try:
        import fitz  # PyMuPDF ancien
        PYMUPDF_AVAILABLE = True
    except ImportError:
        PYMUPDF_AVAILABLE = False

# --- Import pour la traduction (deep-translator) ---
try:
    from deep_translator import GoogleTranslator
    TRANSLATOR_AVAILABLE = True
except ImportError:
    TRANSLATOR_AVAILABLE = False

try:
    from deep_translator import MyMemoryTranslator
    MYMEMORY_AVAILABLE = True
except ImportError:
    MYMEMORY_AVAILABLE = False

# --- Import pour l'API JSON de Google Translate (requêtes HTTP directes) ---
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

# --- Import pour la détection automatique de langue ---
try:
    from langdetect import detect as detect_language
    LANGDETECT_AVAILABLE = True
except ImportError:
    LANGDETECT_AVAILABLE = False


# --------------------------------------------------------------------------- #
# Palette de couleurs moderne
# --------------------------------------------------------------------------- #
COLORS = {
    "primary": "#4f46e5",
    "primary_hover": "#4338ca",
    "primary_light": "#eef2ff",
    "secondary": "#06b6d4",
    "background": "#f8fafc",
    "surface": "#ffffff",
    "text_primary": "#0f172a",
    "text_secondary": "#64748b",
    "border": "#e2e8f0",
    "success": "#10b981",
    "danger": "#ef4444",
    "warning": "#f59e0b",
}

# --------------------------------------------------------------------------- #
# Langues de l'INTERFACE (pas la traduction du PDF)
# --------------------------------------------------------------------------- #
UI_LANGUAGES = {
    "fr": {"name": "Français", "flag": "🇫🇷"},
    "en": {"name": "English", "flag": "🇺🇸"},
    "es": {"name": "Español", "flag": "🇪🇸"},
    "de": {"name": "Deutsch", "flag": "🇩🇪"},
    "zh": {"name": "中文 (简体)", "flag": "🇨🇳"},
}

# --------------------------------------------------------------------------- #
# Langues de TRADUCTION des documents PDF (avec drapeaux)
# --------------------------------------------------------------------------- #
PDF_LANGUAGES = {
    "auto": {"name": None, "name_key": "auto_detect", "flag": "🔍"},
    "fr": {"name": "Français", "flag": "🇫🇷"},
    "en": {"name": "English", "flag": "🇺🇸"},
    "es": {"name": "Español", "flag": "🇪🇸"},
    "de": {"name": "Deutsch", "flag": "🇩🇪"},
    "it": {"name": "Italiano", "flag": "🇮🇹"},
    "pt": {"name": "Português", "flag": "🇵🇹"},
    "nl": {"name": "Nederlands", "flag": "🇳🇱"},
    "pl": {"name": "Polski", "flag": "🇵🇱"},
    "ru": {"name": "Русский", "flag": "🇷🇺"},
    "zh": {"name": "中文", "flag": "🇨🇳"},
    "ja": {"name": "日本語", "flag": "🇯🇵"},
    "ar": {"name": "العربية", "flag": "🇸🇦"},
}

# Correspondance des codes vers les locales MyMemory (moteur de secours)
MYMEMORY_LOCALES = {
    "fr": "fr-FR",
    "en": "en-GB",
    "es": "es-ES",
    "de": "de-DE",
    "it": "it-IT",
    "pt": "pt-PT",
    "nl": "nl-NL",
    "pl": "pl-PL",
    "ru": "ru-RU",
    "zh": "zh-CN",
    "ja": "ja-JP",
    "ar": "ar-SA",
}

# --------------------------------------------------------------------------- #
# Client léger pour l'API JSON de Google Translate
# --------------------------------------------------------------------------- #
GOOGLE_API_URL = "https://translate.googleapis.com/translate_a/single"


class GoogleApiTranslator:
    """Traduit un texte via l'API libre translate.googleapis.com (réponse JSON).

    Plus fiable que l'endpoint HTML de deep-translator, qui renvoie souvent 429.
    """

    def __init__(self, source: str, target: str):
        self.source = source or "auto"
        self.target = target or "en"

    def translate(self, text: str) -> str:
        text = text.strip()
        if not text:
            return ""
        if not REQUESTS_AVAILABLE:
            raise RuntimeError("module requests indisponible")
        params = {
            "client": "gtx",
            "sl": self.source,
            "tl": self.target,
            "dt": "t",
            "q": text,
        }
        try:
            response = requests.get(GOOGLE_API_URL, params=params, timeout=20)
        except Exception as exc:
            raise RuntimeError(f"réseau: {exc}")
        if response.status_code == 429:
            raise RuntimeError("trop de requêtes (429)")
        if response.status_code >= 400:
            raise RuntimeError(f"HTTP {response.status_code}")
        try:
            data = response.json()
        except Exception:
            raise RuntimeError("réponse non JSON")
        parts = []
        if isinstance(data, list) and data and isinstance(data[0], list):
            for segment in data[0]:
                if isinstance(segment, list) and segment and isinstance(segment[0], str):
                    parts.append(segment[0])
        translated = "".join(parts).strip()
        if not translated:
            raise RuntimeError("réponse vide")
        return translated


# --------------------------------------------------------------------------- #
# Dictionnaire de traductions de l'interface
# --------------------------------------------------------------------------- #
TRANSLATIONS = {
    "fr": {
        "app_title": "Gratlang - Traducteur PDF",
        "window_title": "Traducteur de Documents PDF",
        "header_title": "Gratlang",
        "header_subtitle": "Traducteur de Documents PDF  •  Open Source  •  Multiplateforme",
        "file_section": "📁  Document à traduire",
        "btn_choose_pdf": "Choisir un fichier PDF",
        "no_file": "Aucun fichier sélectionné",
        "lang_section": "🌍  Langues de traduction",
        "source_lang": "Langue source",
        "target_lang": "Langue cible",
        "btn_translate": "🚀  Lancer la traduction",
        "btn_quit": "Quitter l'application",
        "progress_ready": "Prêt à traduire",
        "log_title": "📋  Journal d'activité",
        "log_file_selected": "Fichier sélectionné : {}",
        "log_preparing": "Préparation de la traduction...",
        "log_implementing": "Module de traduction en cours d'implémentation...",
        "log_finished": "Traduction terminée avec succès.",
        "warning_no_file": "Veuillez sélectionner un fichier PDF avant de lancer la traduction.",
        "warning_no_file_title": "Aucun fichier",
        "info_busy": "Une traduction est déjà en cours. Veuillez patienter.",
        "info_busy_title": "En cours",
        "confirm_close": "Une traduction est en cours. Voulez-vous vraiment quitter ?",
        "confirm_close_title": "Fermer",
        "ui_language": "Langue de l'interface",
        "status_ready": "Prêt",
        "auto_detect": "Détection automatique",
        "progress_title": "Traduction en cours",
        "progress_title_done": "Traduction terminée",
        "progress_title_failed": "Traduction échouée",
        "progress_file": "Document : {}",
        "btn_back": "← Retour",
        "btn_open_folder": "📂 Ouvrir le dossier",
        "progress_saved_location": "Fichier enregistré dans :",
        "footer_text": "© 2026 Graig Junior Kihounghat — Gratlang • Logiciel libre sous licence AGPL-3.0 • github.com/jrgraig",
        "error_open_folder_title": "Ouverture impossible",
        "error_open_folder": "Impossible d'ouvrir le dossier : {}",
        "log_start": "Début de la traduction : {} page(s), {} → {}",
        "log_pdf_valid": "PDF valide : {} page(s) détectée(s)",
        "log_detecting_lang": "Détection de la langue source...",
        "log_lang_detected": "Langue source détectée : {}",
        "log_lang_detect_failed": "Détection impossible, utilisation de : {}",
        "log_page_start": "Page {}/{} : analyse du contenu...",
        "log_blocks_found": "{} bloc(s) de texte trouvé(s) sur la page {}",
        "log_sentence": "Page {} : « {} » → « {} »",
        "log_page_done": "Page {}/{} terminée.",
        "log_images_preserved": "{} image(s) conservée(s) telle(s) quelle(s) sur la page {}",
        "log_no_text": "Aucun texte détecté dans ce document (PDF image ?). Les images seront conservées telles quelles.",
        "log_saving": "Enregistrement du PDF traduit...",
        "log_saved": "PDF traduit enregistré : {}",
        "status_translating_page": "Traduction page {}/{}...",
        "error_invalid_pdf_title": "PDF invalide",
        "error_invalid_pdf": "Le fichier sélectionné n'est pas un PDF valide.",
        "error_missing_deps_title": "Dépendances manquantes",
        "error_missing_deps": "Bibliothèques requises manquantes : {}\n\nInstallez-les avec :\n{}",
        "error_translation": "Erreur du moteur de traduction : {}",
        "error_sentence_untranslated": "Phrase non traduite après plusieurs essais (conservée en l'original) : {}",
        "log_summary": "Bilan : {}/{} phrase(s) traduite(s), {} échec(s).",
        "log_insert_failed": "Avertissement : impossible d'insérer le texte traduit sur la page {} (zone insuffisante).",
        "translation_done_title": "Traduction terminée",
        "translation_done_msg": "Traduction terminée !\nFichier enregistré :\n{}",
        "translation_failed_title": "Échec de la traduction",
        "translation_failed_msg": "La traduction a échoué :\n{}",
    },
    "en": {
        "app_title": "Gratlang - PDF Translator",
        "window_title": "PDF Document Translator",
        "header_title": "Gratlang",
        "header_subtitle": "PDF Document Translator  •  Open Source  •  Multiplatform",
        "file_section": "📁  Document to translate",
        "btn_choose_pdf": "Choose a PDF file",
        "no_file": "No file selected",
        "lang_section": "🌍  Translation languages",
        "source_lang": "Source language",
        "target_lang": "Target language",
        "btn_translate": "🚀  Start translation",
        "btn_quit": "Quit application",
        "progress_ready": "Ready to translate",
        "log_title": "📋  Activity log",
        "log_file_selected": "File selected: {}",
        "log_preparing": "Preparing translation...",
        "log_implementing": "Translation module being implemented...",
        "log_finished": "Translation completed successfully.",
        "warning_no_file": "Please select a PDF file before starting translation.",
        "warning_no_file_title": "No file",
        "info_busy": "A translation is already in progress. Please wait.",
        "info_busy_title": "In progress",
        "confirm_close": "A translation is in progress. Do you really want to quit?",
        "confirm_close_title": "Close",
        "ui_language": "Interface language",
        "status_ready": "Ready",
        "auto_detect": "Auto-detect",
        "progress_title": "Translation in progress",
        "progress_title_done": "Translation complete",
        "progress_title_failed": "Translation failed",
        "progress_file": "Document: {}",
        "btn_back": "← Back",
        "btn_open_folder": "📂 Open folder",
        "progress_saved_location": "File saved to:",
        "footer_text": "© 2026 Graig Junior Kihounghat — Gratlang • Free software under the AGPL-3.0 license • github.com/jrgraig",
        "error_open_folder_title": "Cannot open folder",
        "error_open_folder": "Unable to open the folder: {}",
        "log_start": "Starting translation: {} page(s), {} → {}",
        "log_pdf_valid": "Valid PDF: {} page(s) detected",
        "log_detecting_lang": "Detecting source language...",
        "log_lang_detected": "Source language detected: {}",
        "log_lang_detect_failed": "Detection failed, using: {}",
        "log_page_start": "Page {}/{}: analyzing content...",
        "log_blocks_found": "{} text block(s) found on page {}",
        "log_sentence": "Page {}: \"{}\" → \"{}\"",
        "log_page_done": "Page {}/{} completed.",
        "log_images_preserved": "{} image(s) preserved as-is on page {}",
        "log_no_text": "No text detected in this document (image-based PDF?). Images will be preserved as-is.",
        "log_saving": "Saving translated PDF...",
        "log_saved": "Translated PDF saved: {}",
        "status_translating_page": "Translating page {}/{}...",
        "error_invalid_pdf_title": "Invalid PDF",
        "error_invalid_pdf": "The selected file is not a valid PDF.",
        "error_missing_deps_title": "Missing dependencies",
        "error_missing_deps": "Required libraries missing: {}\n\nInstall them with:\n{}",
        "error_translation": "Translation engine error: {}",
        "error_sentence_untranslated": "Sentence not translated after several attempts (kept in original): {}",
        "log_summary": "Summary: {}/{} sentence(s) translated, {} failure(s).",
        "log_insert_failed": "Warning: could not insert translated text on page {} (area too small).",
        "translation_done_title": "Translation complete",
        "translation_done_msg": "Translation complete!\nFile saved:\n{}",
        "translation_failed_title": "Translation failed",
        "translation_failed_msg": "Translation failed:\n{}",
    },
    "es": {
        "app_title": "Gratlang - Traductor PDF",
        "window_title": "Traductor de Documentos PDF",
        "header_title": "Gratlang",
        "header_subtitle": "Traductor de Documentos PDF  •  Código Abierto  •  Multiplataforma",
        "file_section": "📁  Documento a traducir",
        "btn_choose_pdf": "Elegir un archivo PDF",
        "no_file": "Ningún archivo seleccionado",
        "lang_section": "🌍  Idiomas de traducción",
        "source_lang": "Idioma de origen",
        "target_lang": "Idioma de destino",
        "btn_translate": "🚀  Iniciar traducción",
        "btn_quit": "Salir de la aplicación",
        "progress_ready": "Listo para traducir",
        "log_title": "📋  Registro de actividad",
        "log_file_selected": "Archivo seleccionado: {}",
        "log_preparing": "Preparando traducción...",
        "log_implementing": "Módulo de traducción en proceso de implementación...",
        "log_finished": "Traducción completada con éxito.",
        "warning_no_file": "Por favor, seleccione un archivo PDF antes de iniciar la traducción.",
        "warning_no_file_title": "Sin archivo",
        "info_busy": "Una traducción ya está en progreso. Por favor espere.",
        "info_busy_title": "En progreso",
        "confirm_close": "Una traducción está en progreso. ¿Desea realmente salir?",
        "confirm_close_title": "Cerrar",
        "ui_language": "Idioma de la interfaz",
        "status_ready": "Listo",
        "auto_detect": "Detección automática",
        "progress_title": "Traducción en curso",
        "progress_title_done": "Traducción completada",
        "progress_title_failed": "Traducción fallida",
        "progress_file": "Documento: {}",
        "btn_back": "← Volver",
        "btn_open_folder": "📂 Abrir carpeta",
        "progress_saved_location": "Archivo guardado en:",
        "footer_text": "© 2026 Graig Junior Kihounghat — Gratlang • Software libre bajo licencia AGPL-3.0 • github.com/jrgraig",
        "error_open_folder_title": "No se puede abrir la carpeta",
        "error_open_folder": "No se pudo abrir la carpeta: {}",
        "log_start": "Iniciando traducción: {} página(s), {} → {}",
        "log_pdf_valid": "PDF válido: {} página(s) detectada(s)",
        "log_detecting_lang": "Detectando el idioma de origen...",
        "log_lang_detected": "Idioma de origen detectado: {}",
        "log_lang_detect_failed": "Detección imposible, usando: {}",
        "log_page_start": "Página {}/{}: analizando contenido...",
        "log_blocks_found": "{} bloque(s) de texto encontrado(s) en la página {}",
        "log_sentence": "Página {}: «{}» → «{}»",
        "log_page_done": "Página {}/{} completada.",
        "log_images_preserved": "{} imagen(es) conservada(s) tal cual en la página {}",
        "log_no_text": "No se detectó texto en este documento (¿PDF de imágenes?). Las imágenes se conservarán tal cual.",
        "log_saving": "Guardando el PDF traducido...",
        "log_saved": "PDF traducido guardado: {}",
        "status_translating_page": "Traduciendo página {}/{}...",
        "error_invalid_pdf_title": "PDF inválido",
        "error_invalid_pdf": "El archivo seleccionado no es un PDF válido.",
        "error_missing_deps_title": "Dependencias faltantes",
        "error_missing_deps": "Bibliotecas requeridas faltantes: {}\n\nInstálelas con:\n{}",
        "error_translation": "Error del motor de traducción: {}",
        "error_sentence_untranslated": "Frase no traducida tras varios intentos (conservada en el original): {}",
        "log_summary": "Resumen: {}/{} frase(s) traducida(s), {} fallo(s).",
        "log_insert_failed": "Advertencia: no se pudo insertar el texto traducido en la página {} (área insuficiente).",
        "translation_done_title": "Traducción completada",
        "translation_done_msg": "¡Traducción completada!\nArchivo guardado:\n{}",
        "translation_failed_title": "Error de traducción",
        "translation_failed_msg": "La traducción falló:\n{}",
    },
    "de": {
        "app_title": "Gratlang - PDF Übersetzer",
        "window_title": "PDF-Dokument Übersetzer",
        "header_title": "Gratlang",
        "header_subtitle": "PDF-Dokument Übersetzer  •  Open Source  •  Plattformübergreifend",
        "file_section": "�1  Dokument zum Übersetzen",
        "btn_choose_pdf": "PDF-Datei auswählen",
        "no_file": "Keine Datei ausgewählt",
        "lang_section": "🌍  Übersetzungssprachen",
        "source_lang": "Quellsprache",
        "target_lang": "Zielsprache",
        "btn_translate": "🚀  Übersetzung starten",
        "btn_quit": "Anwendung beenden",
        "progress_ready": "Bereit zum Übersetzen",
        "log_title": "📋  Aktivitätsprotokoll",
        "log_file_selected": "Ausgewählte Datei: {}",
        "log_preparing": "Übersetzung wird vorbereitet...",
        "log_implementing": "Übersetzungsmodul wird implementiert...",
        "log_finished": "Übersetzung erfolgreich abgeschlossen.",
        "warning_no_file": "Bitte wählen Sie eine PDF-Datei aus, bevor Sie die Übersetzung starten.",
        "warning_no_file_title": "Keine Datei",
        "info_busy": "Eine Übersetzung läuft bereits. Bitte warten Sie.",
        "info_busy_title": "In Bearbeitung",
        "confirm_close": "Eine Übersetzung läuft. Möchten Sie wirklich beenden?",
        "confirm_close_title": "Schließen",
        "ui_language": "Sprache der Benutzeroberfläche",
        "status_ready": "Bereit",
        "auto_detect": "Automatische Erkennung",
        "progress_title": "Übersetzung läuft",
        "progress_title_done": "Übersetzung abgeschlossen",
        "progress_title_failed": "Übersetzung fehlgeschlagen",
        "progress_file": "Dokument: {}",
        "btn_back": "← Zurück",
        "btn_open_folder": "📂 Ordner öffnen",
        "progress_saved_location": "Datei gespeichert unter:",
        "footer_text": "© 2026 Graig Junior Kihounghat — Gratlang • Freie Software unter der AGPL-3.0-Lizenz • github.com/jrgraig",
        "error_open_folder_title": "Ordner kann nicht geöffnet werden",
        "error_open_folder": "Der Ordner konnte nicht geöffnet werden: {}",
        "log_start": "Übersetzung wird gestartet: {} Seite(n), {} → {}",
        "log_pdf_valid": "Gültiges PDF: {} Seite(n) erkannt",
        "log_detecting_lang": "Ausgangssprache wird erkannt...",
        "log_lang_detected": "Ausgangssprache erkannt: {}",
        "log_lang_detect_failed": "Erkennung nicht möglich, verwendet: {}",
        "log_page_start": "Seite {}/{}: Inhalt wird analysiert...",
        "log_blocks_found": "{} Textblock/Textblöcke auf Seite {} gefunden",
        "log_sentence": "Seite {}: „{}“ → „{}“",
        "log_page_done": "Seite {}/{} abgeschlossen.",
        "log_images_preserved": "{} Bild(er) unverändert auf Seite {} beibehalten",
        "log_no_text": "Kein Text in diesem Dokument erkannt (Bild-PDF?). Bilder werden unverändert beibehalten.",
        "log_saving": "Übersetztes PDF wird gespeichert...",
        "log_saved": "Übersetztes PDF gespeichert: {}",
        "status_translating_page": "Übersetze Seite {}/{}...",
        "error_invalid_pdf_title": "Ungültiges PDF",
        "error_invalid_pdf": "Die ausgewählte Datei ist kein gültiges PDF.",
        "error_missing_deps_title": "Fehlende Abhängigkeiten",
        "error_missing_deps": "Fehlende erforderliche Bibliotheken: {}\n\nInstallieren Sie sie mit:\n{}",
        "error_translation": "Fehler der Übersetzungsmaschine: {}",
        "error_sentence_untranslated": "Satz nach mehreren Versuchen nicht übersetzt (im Original belassen): {}",
        "log_summary": "Bilanz: {}/{} Satz/Sätze übersetzt, {} Fehler.",
        "log_insert_failed": "Warnung: Übersetzter Text konnte auf Seite {} nicht eingefügt werden (Bereich zu klein).",
        "translation_done_title": "Übersetzung abgeschlossen",
        "translation_done_msg": "Übersetzung abgeschlossen!\nGespeicherte Datei:\n{}",
        "translation_failed_title": "Übersetzung fehlgeschlagen",
        "translation_failed_msg": "Die Übersetzung ist fehlgeschlagen:\n{}",
    },
    "zh": {
        "app_title": "Gratlang - PDF 翻译器",
        "window_title": "PDF 文档翻译器",
        "header_title": "Gratlang",
        "header_subtitle": "PDF 文档翻译器  •  开源  •  跨平台",
        "file_section": "📁  要翻译的文档",
        "btn_choose_pdf": "选择 PDF 文件",
        "no_file": "未选择文件",
        "lang_section": "🌍  翻译语言",
        "source_lang": "源语言",
        "target_lang": "目标语言",
        "btn_translate": "🚀  开始翻译",
        "btn_quit": "退出应用程序",
        "progress_ready": "准备翻译",
        "log_title": "📋  活动日志",
        "log_file_selected": "已选择文件: {}",
        "log_preparing": "正在准备翻译...",
        "log_implementing": "翻译模块正在实现中...",
        "log_finished": "翻译已成功完成。",
        "warning_no_file": "请在开始翻译前选择一个 PDF 文件。",
        "warning_no_file_title": "没有文件",
        "info_busy": "翻译正在进行中，请稍候。",
        "info_busy_title": "进行中",
        "confirm_close": "翻译正在进行中。您真的要退出吗？",
        "confirm_close_title": "关闭",
        "ui_language": "界面语言",
        "status_ready": "就绪",
        "auto_detect": "自动检测",
        "progress_title": "翻译进行中",
        "progress_title_done": "翻译完成",
        "progress_title_failed": "翻译失败",
        "progress_file": "文档：{}",
        "btn_back": "← 返回",
        "btn_open_folder": "📂 打开文件夹",
        "progress_saved_location": "文件已保存至：",
        "footer_text": "© 2026 Graig Junior Kihounghat — Gratlang • 基于 AGPL-3.0 许可证的自由软件 • github.com/jrgraig",
        "error_open_folder_title": "无法打开文件夹",
        "error_open_folder": "无法打开文件夹：{}",
        "log_start": "开始翻译：{} 页，{} → {}",
        "log_pdf_valid": "有效的 PDF：检测到 {} 页",
        "log_detecting_lang": "正在检测源语言...",
        "log_lang_detected": "检测到的源语言：{}",
        "log_lang_detect_failed": "无法检测，使用：{}",
        "log_page_start": "第 {}/{} 页：正在分析内容...",
        "log_blocks_found": "在第 {} 页找到 {} 个文本块",
        "log_sentence": "第 {} 页：\"{}\" → \"{}\"",
        "log_page_done": "第 {}/{} 页完成。",
        "log_images_preserved": "第 {} 页的 {} 张图片保持不变",
        "log_no_text": "此文档中未检测到文本（图片 PDF？）。图片将保持不变。",
        "log_saving": "正在保存翻译后的 PDF...",
        "log_saved": "翻译后的 PDF 已保存：{}",
        "status_translating_page": "正在翻译第 {}/{} 页...",
        "error_invalid_pdf_title": "无效的 PDF",
        "error_invalid_pdf": "所选文件不是有效的 PDF。",
        "error_missing_deps_title": "缺少依赖项",
        "error_missing_deps": "缺少所需的库：{}\n\n请使用以下命令安装：\n{}",
        "error_translation": "翻译引擎错误：{}",
        "error_sentence_untranslated": "多次尝试后仍无法翻译该句（保留原文）：{}",
        "log_summary": "统计：已翻译 {}/{} 句，失败 {} 句。",
        "log_insert_failed": "警告：无法在第 {} 页插入译文（区域过小）。",
        "translation_done_title": "翻译完成",
        "translation_done_msg": "翻译完成！\n文件已保存：\n{}",
        "translation_failed_title": "翻译失败",
        "translation_failed_msg": "翻译失败：\n{}",
    },
}


def t(key: str, lang: str = "fr", *args) -> str:
    """Retourne la traduction d'une clé pour la langue donnée."""
    translations = TRANSLATIONS.get(lang, TRANSLATIONS["fr"])
    text = translations.get(key, translations.get(key, key))
    if args:
        try:
            text = text.format(*args)
        except Exception:
            pass
    return text


# --------------------------------------------------------------------------- #
# Correction pour l'allemand (erreur de saisie dans le dictionnaire ci-dessus)
# --------------------------------------------------------------------------- #
TRANSLATIONS["de"]["file_section"] = "📁  Dokument zum Übersetzen"


class PDFTranslatorApp:
    """Fenêtre principale de l'application de traduction de PDF."""

    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.geometry("1000x750")
        self.root.minsize(900, 650)
        self.root.configure(bg=COLORS["background"])

        # Détection du système d'exploitation
        self.os_name = sys.platform

        # Polices selon l'OS
        self._setup_fonts()

        # Langue actuelle de l'interface
        self.current_lang = tk.StringVar(value="fr")

        # Variables de l'application
        self.selected_pdf_path: Path | None = None
        self.output_pdf_path: Path | None = None
        self._last_output_path: Path | None = None
        self.source_lang = tk.StringVar(value="auto")
        self.target_lang = tk.StringVar(value="fr")
        self.is_translating = False
        self._progress_state = "idle"  # idle / running / done / failed

        # Références aux widgets pour mise à jour dynamique
        self._widgets = {}

        # File d'attente thread-safe pour les mises à jour de l'interface
        self._ui_queue = queue.Queue()

        self._build_interface()
        self._center_window()
        self._apply_language()
        self._poll_ui_queue()

    # --------------------------------------------------------------------- #
    # Polices adaptées à chaque OS
    # --------------------------------------------------------------------- #
    def _setup_fonts(self):
        if self.os_name == "win32":
            self.font_ui = ("Segoe UI", 10)
            self.font_ui_bold = ("Segoe UI", 10, "bold")
            self.font_title = ("Segoe UI", 20, "bold")
            self.font_subtitle = ("Segoe UI", 11)
            self.font_button = ("Segoe UI", 11, "bold")
            self.font_mono = ("Consolas", 9)
            self.font_emoji = ("Segoe UI Emoji", 12)
            self.font_percent = ("Segoe UI", 46, "bold")
        elif self.os_name == "darwin":
            self.font_ui = ("SF Pro Text", 11)
            self.font_ui_bold = ("SF Pro Text", 11, "bold")
            self.font_title = ("SF Pro Display", 20, "bold")
            self.font_subtitle = ("SF Pro Text", 12)
            self.font_button = ("SF Pro Text", 11, "bold")
            self.font_mono = ("Menlo", 10)
            self.font_emoji = ("Apple Color Emoji", 12)
            self.font_percent = ("SF Pro Display", 46, "bold")
        else:
            self.font_ui = ("DejaVu Sans", 10)
            self.font_ui_bold = ("DejaVu Sans", 10, "bold")
            self.font_title = ("DejaVu Sans", 18, "bold")
            self.font_subtitle = ("DejaVu Sans", 11)
            self.font_button = ("DejaVu Sans", 10, "bold")
            self.font_mono = ("DejaVu Sans Mono", 9)
            self.font_emoji = ("DejaVu Sans", 12)
            self.font_percent = ("DejaVu Sans", 42, "bold")

    # --------------------------------------------------------------------- #
    # Construction de l'interface
    # --------------------------------------------------------------------- #
    def _build_interface(self):
        # Page 1 : accueil (sélection du fichier et des langues)
        self.main_page = tk.Frame(self.root, bg=COLORS["background"])
        self.main_page.pack(fill=tk.BOTH, expand=True)

        # Pied de page : signature de l'auteur et licence
        self.footer_main = tk.Label(
            self.main_page,
            text="",
            font=self.font_ui,
            bg=COLORS["background"],
            fg=COLORS["text_secondary"],
        )
        self.footer_main.pack(side=tk.BOTTOM, pady=(0, 12))

        self.main_container = tk.Frame(
            self.main_page,
            bg=COLORS["background"],
        )
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)

        self._build_header()
        self._build_language_selector()
        self._build_content_card()

        # Page 2 : progression de la traduction (affichée au lancement)
        self._build_progress_page()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # --------------------------------------------------------------------- #
    # Sélecteur de langue de l'interface
    # --------------------------------------------------------------------- #
    def _build_language_selector(self):
        selector_frame = tk.Frame(self.main_container, bg=COLORS["background"])
        selector_frame.pack(fill=tk.X, pady=(0, 10))

        self.lbl_ui_lang = tk.Label(
            selector_frame,
            text=t("ui_language", self.current_lang.get()),
            font=self.font_ui_bold,
            bg=COLORS["background"],
            fg=COLORS["text_primary"],
        )
        self.lbl_ui_lang.pack(side=tk.LEFT, padx=(0, 10))

        values = [f"{UI_LANGUAGES[code]['flag']} {UI_LANGUAGES[code]['name']}" for code in UI_LANGUAGES]
        self.ui_lang_display = tk.StringVar()
        self.combo_ui_lang = ttk.Combobox(
            selector_frame,
            textvariable=self.ui_lang_display,
            values=values,
            state="readonly",
            width=25,
            font=self.font_ui,
        )
        lang_codes = list(UI_LANGUAGES.keys())
        current = self.current_lang.get()
        if current in lang_codes:
            self.combo_ui_lang.current(lang_codes.index(current))
        else:
            self.combo_ui_lang.current(0)
        self.combo_ui_lang.pack(side=tk.LEFT)
        self.combo_ui_lang.bind("<<ComboboxSelected>>", self._on_ui_language_change)

        self._widgets["combo_ui_lang"] = self.combo_ui_lang

    def _on_ui_language_change(self, event=None):
        selected = self.combo_ui_lang.get()
        idx = self.combo_ui_lang.current()
        if idx >= 0:
            lang_code = list(UI_LANGUAGES.keys())[idx]
            self.current_lang.set(lang_code)
            self._apply_language()

    # --------------------------------------------------------------------- #
    # Application de la langue à tous les widgets
    # --------------------------------------------------------------------- #
    def _apply_language(self):
        lang = self.current_lang.get()
        self.root.title(t("window_title", lang))

        # Mise à jour du sélecteur de langue UI
        if hasattr(self, "lbl_ui_lang"):
            self.lbl_ui_lang.configure(text=t("ui_language", lang))
        values = [f"{UI_LANGUAGES[code]['flag']} {UI_LANGUAGES[code]['name']}" for code in UI_LANGUAGES]
        self.combo_ui_lang.configure(values=values)
        lang_codes = list(UI_LANGUAGES.keys())
        if lang in lang_codes:
            self.combo_ui_lang.current(lang_codes.index(lang))

        # Mise à jour de l'en-tête
        if hasattr(self, "lbl_header_title"):
            self.lbl_header_title.configure(text=t("header_title", lang))
        if hasattr(self, "lbl_header_subtitle"):
            self.lbl_header_subtitle.configure(text=t("header_subtitle", lang))

        # Mise à jour des sections
        if hasattr(self, "lbl_file_section"):
            self.lbl_file_section.configure(text=t("file_section", lang))
        if hasattr(self, "btn_choose"):
            self.btn_choose.configure(text=t("btn_choose_pdf", lang))
        if hasattr(self, "lbl_no_file"):
            self.lbl_no_file.configure(text=t("no_file", lang))

        if hasattr(self, "lbl_lang_section"):
            self.lbl_lang_section.configure(text=t("lang_section", lang))
        if hasattr(self, "lbl_source_lang"):
            self.lbl_source_lang.configure(text=t("source_lang", lang))
        if hasattr(self, "lbl_target_lang"):
            self.lbl_target_lang.configure(text=t("target_lang", lang))

        if hasattr(self, "btn_translate"):
            self.btn_translate.configure(text=t("btn_translate", lang))
        if hasattr(self, "btn_quit"):
            self.btn_quit.configure(text=t("btn_quit", lang))

        if hasattr(self, "btn_back"):
            self.btn_back.configure(text=t("btn_back", lang))
        if hasattr(self, "btn_open_folder"):
            self.btn_open_folder.configure(text=t("btn_open_folder", lang))
        if hasattr(self, "lbl_saved_caption"):
            self.lbl_saved_caption.configure(text=t("progress_saved_location", lang))
        if hasattr(self, "footer_main"):
            self.footer_main.configure(text=t("footer_text", lang))
        if hasattr(self, "footer_progress"):
            self.footer_progress.configure(text=t("footer_text", lang))
        if hasattr(self, "lbl_log_title"):
            self.lbl_log_title.configure(text=t("log_title", lang))
        if hasattr(self, "lbl_progress_title"):
            state = getattr(self, "_progress_state", "idle")
            if state == "done":
                self.lbl_progress_title.configure(
                    text=t("progress_title_done", lang), fg=COLORS["success"]
                )
            elif state == "failed":
                self.lbl_progress_title.configure(
                    text=t("progress_title_failed", lang), fg=COLORS["danger"]
                )
            elif state == "running":
                self.lbl_progress_title.configure(
                    text=t("progress_title", lang), fg=COLORS["text_primary"]
                )
        if hasattr(self, "lbl_progress_file") and self.selected_pdf_path:
            self.lbl_progress_file.configure(
                text=t("progress_file", lang, self.selected_pdf_path.name)
            )

        # Mise à jour des combobox de langues de traduction (drapeaux + noms)
        self._refresh_lang_combos()

    def _pdf_lang_label(self, code: str, lang: str | None = None) -> str:
        """Retourne le libellé affiché (drapeau + nom) pour une langue de traduction."""
        if lang is None:
            lang = self.current_lang.get()
        info = PDF_LANGUAGES.get(code, PDF_LANGUAGES["fr"])
        name = info.get("name")
        if not name:
            name = t(info.get("name_key", "auto_detect"), lang)
        return f"{info['flag']} {name}"

    def _refresh_lang_combos(self):
        """Met à jour les valeurs des combobox de langues de traduction avec les drapeaux."""
        src_codes = list(PDF_LANGUAGES.keys())
        tgt_codes = [code for code in src_codes if code != "auto"]

        # Mise à jour source
        if hasattr(self, "combo_source"):
            self.combo_source.configure(values=[self._pdf_lang_label(c) for c in src_codes])
            src_code = self.source_lang.get()
            if src_code in src_codes:
                self.combo_source.current(src_codes.index(src_code))
            else:
                self.combo_source.current(0)

        # Mise à jour cible
        if hasattr(self, "combo_target"):
            self.combo_target.configure(values=[self._pdf_lang_label(c) for c in tgt_codes])
            tgt_code = self.target_lang.get()
            if tgt_code in tgt_codes:
                self.combo_target.current(tgt_codes.index(tgt_code))
            else:
                self.target_lang.set("fr")
                self.combo_target.current(tgt_codes.index("fr"))

    # --------------------------------------------------------------------- #
    # En-tête avec logo
    # --------------------------------------------------------------------- #
    def _build_header(self):
        header = tk.Frame(
            self.main_container,
            bg=COLORS["primary"],
            height=140,
        )
        header.pack(fill=tk.X, pady=(0, 10))
        header.pack_propagate(False)

        header_content = tk.Frame(header, bg=COLORS["primary"])
        header_content.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        self.logo_image = self._load_logo(size=80)
        if self.logo_image:
            logo_label = tk.Label(
                header_content,
                image=self.logo_image,
                bg=COLORS["primary"],
            )
            logo_label.pack(side=tk.LEFT, padx=(0, 15))
        else:
            tk.Label(
                header_content,
                text="📄",
                font=self.font_emoji,
                bg=COLORS["primary"],
                fg="white",
            ).pack(side=tk.LEFT, padx=(0, 15))

        text_column = tk.Frame(header_content, bg=COLORS["primary"])
        text_column.pack(side=tk.LEFT)

        self.lbl_header_title = tk.Label(
            text_column,
            text="",
            font=self.font_title,
            bg=COLORS["primary"],
            fg="white",
        )
        self.lbl_header_title.pack(anchor=tk.W)

        self.lbl_header_subtitle = tk.Label(
            text_column,
            text="",
            font=self.font_ui,
            bg=COLORS["primary"],
            fg="#c7d2fe",
        )
        self.lbl_header_subtitle.pack(anchor=tk.W, pady=(4, 0))

    # --------------------------------------------------------------------- #
    # Chargement du logo
    # --------------------------------------------------------------------- #
    def _load_logo(self, size: int = 80):
        logo_path = Path(__file__).parent / "logo_gratlang.jpeg"
        if not PIL_AVAILABLE or not logo_path.exists():
            return None
        try:
            image = Image.open(logo_path)
            image = image.convert("RGBA")
            image = image.resize((size, size), Image.Resampling.LANCZOS)
            return ImageTk.PhotoImage(image)
        except Exception:
            return None

    # --------------------------------------------------------------------- #
    # Carte de contenu principale
    # --------------------------------------------------------------------- #
    def _build_content_card(self):
        self.content_frame = tk.Frame(
            self.main_container,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )
        self.content_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 0))

        self.inner = tk.Frame(self.content_frame, bg=COLORS["surface"])
        self.inner.pack(fill=tk.BOTH, expand=True, padx=35, pady=30)

        self._build_file_section()
        self._build_language_section()
        self._build_action_section()

    # --------------------------------------------------------------------- #
    # Section fichier PDF
    # --------------------------------------------------------------------- #
    def _build_file_section(self):
        section = tk.Frame(self.inner, bg=COLORS["surface"])
        section.pack(fill=tk.X, pady=(0, 25))

        self.lbl_file_section = tk.Label(
            section,
            text="",
            font=self.font_ui_bold,
            bg=COLORS["surface"],
            fg=COLORS["text_primary"],
        )
        self.lbl_file_section.pack(anchor=tk.W, pady=(0, 12))

        self.file_zone = tk.Frame(
            section,
            bg=COLORS["primary_light"],
            highlightbackground=COLORS["primary"],
            highlightthickness=2,
            bd=0,
            height=75,
        )
        self.file_zone.pack(fill=tk.X)
        self.file_zone.pack_propagate(False)

        file_inner = tk.Frame(self.file_zone, bg=COLORS["primary_light"])
        file_inner.pack(fill=tk.BOTH, expand=True, padx=20, pady=15)

        self.btn_choose = tk.Button(
            file_inner,
            text="",
            font=self.font_button,
            bg=COLORS["primary"],
            fg="white",
            activebackground=COLORS["primary_hover"],
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=25,
            pady=8,
            command=self._choose_pdf,
        )
        self.btn_choose.pack(side=tk.LEFT)

        self.pdf_path_var = tk.StringVar(value="")
        self.lbl_no_file = tk.Label(
            file_inner,
            textvariable=self.pdf_path_var,
            font=self.font_ui,
            bg=COLORS["primary_light"],
            fg=COLORS["text_secondary"],
            wraplength=500,
            justify=tk.LEFT,
        )
        self.lbl_no_file.pack(side=tk.LEFT, padx=(25, 0), fill=tk.X, expand=True)

    # --------------------------------------------------------------------- #
    # Section langues de traduction
    # --------------------------------------------------------------------- #
    def _build_language_section(self):
        section = tk.Frame(self.inner, bg=COLORS["surface"])
        section.pack(fill=tk.X, pady=(0, 25))

        self.lbl_lang_section = tk.Label(
            section,
            text="",
            font=self.font_ui_bold,
            bg=COLORS["surface"],
            fg=COLORS["text_primary"],
        )
        self.lbl_lang_section.pack(anchor=tk.W, pady=(0, 15))

        langs_container = tk.Frame(section, bg=COLORS["surface"])
        langs_container.pack(fill=tk.X)

        source_card = self._build_language_card(
            langs_container,
            key_source="source_lang",
            var=self.source_lang,
            default="auto",
            include_auto=True,
        )
        source_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 12))

        tk.Label(
            langs_container,
            text="➔",
            font=("Arial", 16, "bold"),
            bg=COLORS["surface"],
            fg=COLORS["secondary"],
        ).pack(side=tk.LEFT, padx=12)

        target_card = self._build_language_card(
            langs_container,
            key_source="target_lang",
            var=self.target_lang,
            default="fr",
            include_auto=False,
        )
        target_card.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(12, 0))

    def _build_language_card(self, parent, key_source, var, default, include_auto=True):
        card = tk.Frame(
            parent,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )

        lbl = tk.Label(
            card,
            text="",
            font=self.font_ui,
            bg=COLORS["surface"],
            fg=COLORS["text_secondary"],
        )
        lbl.pack(anchor=tk.W, pady=(0, 8))

        codes = [c for c in PDF_LANGUAGES.keys() if include_auto or c != "auto"]
        if default not in codes:
            default = codes[0]

        var.set(default)

        display_var = tk.StringVar()
        combo = ttk.Combobox(
            card,
            textvariable=display_var,
            values=[self._pdf_lang_label(c) for c in codes],
            state="readonly",
            font=self.font_ui,
            height=12,
        )
        combo.current(codes.index(default))
        combo.pack(fill=tk.X, pady=(0, 5))

        def on_select(event, v=var, c=combo, lang_codes=codes):
            idx = c.current()
            if 0 <= idx < len(lang_codes):
                v.set(lang_codes[idx])

        combo.bind("<<ComboboxSelected>>", on_select)

        # Stocker les références pour mise à jour ultérieure
        setattr(self, f"lbl_{key_source}", lbl)
        combo_attr = "combo_source" if key_source == "source_lang" else "combo_target"
        setattr(self, combo_attr, combo)
        setattr(self, f"var_{key_source}", var)
        setattr(self, f"display_{key_source}", display_var)

        return card

    # --------------------------------------------------------------------- #
    # Section boutons d'action
    # --------------------------------------------------------------------- #
    def _build_action_section(self):
        section = tk.Frame(self.inner, bg=COLORS["surface"])
        section.pack(fill=tk.X, pady=(20, 0))

        self.btn_translate = tk.Button(
            section,
            text="",
            font=self.font_button,
            bg=COLORS["primary"],
            fg="white",
            activebackground=COLORS["primary_hover"],
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=30,
            pady=14,
            command=self._start_translation,
        )
        self.btn_translate.pack(fill=tk.X)

        self.btn_quit = tk.Button(
            section,
            text="",
            font=self.font_ui,
            bg=COLORS["surface"],
            fg=COLORS["text_secondary"],
            activebackground="#f1f5f9",
            activeforeground=COLORS["text_primary"],
            relief="flat",
            cursor="hand2",
            padx=0,
            pady=10,
            command=self.root.quit,
        )
        self.btn_quit.pack(pady=(10, 0))

    # --------------------------------------------------------------------- #
    # Page 2 : progression de la traduction
    # --------------------------------------------------------------------- #
    def _build_progress_page(self):
        self.progress_page = tk.Frame(self.root, bg=COLORS["background"])

        # Pied de page : signature de l'auteur et licence
        self.footer_progress = tk.Label(
            self.progress_page,
            text="",
            font=self.font_ui,
            bg=COLORS["background"],
            fg=COLORS["text_secondary"],
        )
        self.footer_progress.pack(side=tk.BOTTOM, pady=(0, 12))

        # En-tête compact
        header = tk.Frame(self.progress_page, bg=COLORS["primary"], height=90)
        header.pack(fill=tk.X)
        header.pack_propagate(False)

        header_content = tk.Frame(header, bg=COLORS["primary"])
        header_content.place(relx=0.5, rely=0.5, anchor=tk.CENTER)

        if self.logo_image:
            tk.Label(
                header_content,
                image=self.logo_image,
                bg=COLORS["primary"],
            ).pack(side=tk.LEFT, padx=(0, 12))
        tk.Label(
            header_content,
            text="Gratlang",
            font=self.font_title,
            bg=COLORS["primary"],
            fg="white",
        ).pack(side=tk.LEFT)

        body = tk.Frame(self.progress_page, bg=COLORS["background"])
        body.pack(fill=tk.BOTH, expand=True, padx=30, pady=25)

        card = tk.Frame(
            body,
            bg=COLORS["surface"],
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )
        card.pack(fill=tk.BOTH, expand=True)

        inner = tk.Frame(card, bg=COLORS["surface"])
        inner.pack(fill=tk.BOTH, expand=True, padx=35, pady=30)

        # Titre de l'état
        self.lbl_progress_title = tk.Label(
            inner,
            text="",
            font=self.font_title,
            bg=COLORS["surface"],
            fg=COLORS["text_primary"],
        )
        self.lbl_progress_title.pack(anchor=tk.W)

        self.lbl_progress_file = tk.Label(
            inner,
            text="",
            font=self.font_ui,
            bg=COLORS["surface"],
            fg=COLORS["text_secondary"],
        )
        self.lbl_progress_file.pack(anchor=tk.W, pady=(5, 25))

        # Grand pourcentage + étape en cours
        percent_row = tk.Frame(inner, bg=COLORS["surface"])
        percent_row.pack(fill=tk.X, pady=(0, 10))

        self.lbl_progress_percent = tk.Label(
            percent_row,
            text="0 %",
            font=self.font_percent,
            bg=COLORS["surface"],
            fg=COLORS["primary"],
        )
        self.lbl_progress_percent.pack(side=tk.LEFT)

        self.lbl_progress_status = tk.Label(
            percent_row,
            text="",
            font=self.font_subtitle,
            bg=COLORS["surface"],
            fg=COLORS["text_secondary"],
            justify=tk.LEFT,
            wraplength=560,
        )
        self.lbl_progress_status.pack(side=tk.LEFT, padx=(25, 0), anchor=tk.S)

        # Barre de progression
        self.progress_var = tk.DoubleVar(value=0)
        self.progress_bar = tk.Canvas(
            inner,
            height=14,
            bg="#e2e8f0",
            highlightthickness=0,
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 25))
        self.progress_fill = self.progress_bar.create_rectangle(
            0, 0, 0, 14, fill=COLORS["primary"], outline=""
        )

        # Encadré de confirmation avec le chemin du fichier (affiché à la fin)
        self.saved_frame = tk.Frame(
            inner,
            bg="#ecfdf5",
            highlightbackground=COLORS["success"],
            highlightthickness=1,
            bd=0,
        )
        self.lbl_saved_caption = tk.Label(
            self.saved_frame,
            text="",
            font=self.font_ui_bold,
            bg="#ecfdf5",
            fg=COLORS["success"],
        )
        self.lbl_saved_caption.pack(anchor=tk.W, padx=15, pady=(12, 2))
        self.lbl_saved_path = tk.Label(
            self.saved_frame,
            text="",
            font=self.font_ui,
            bg="#ecfdf5",
            fg=COLORS["text_primary"],
            wraplength=780,
            justify=tk.LEFT,
        )
        self.lbl_saved_path.pack(anchor=tk.W, padx=15, pady=(0, 12))

        # Barre du bas pour les boutons (visibles seulement à la fin)
        self.progress_bottom = tk.Frame(inner, bg=COLORS["surface"])
        self.progress_bottom.pack(side=tk.BOTTOM, fill=tk.X, pady=(20, 0))

        self.btn_back = tk.Button(
            self.progress_bottom,
            text="",
            font=self.font_button,
            bg=COLORS["primary"],
            fg="white",
            activebackground=COLORS["primary_hover"],
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=25,
            pady=12,
            command=self._back_to_main,
        )

        self.btn_open_folder = tk.Button(
            self.progress_bottom,
            text="",
            font=self.font_button,
            bg=COLORS["success"],
            fg="white",
            activebackground="#059669",
            activeforeground="white",
            relief="flat",
            cursor="hand2",
            padx=25,
            pady=12,
            command=self._open_output_folder,
        )

        # Journal détaillé en temps réel
        self.lbl_log_title = tk.Label(
            inner,
            text="",
            font=self.font_ui_bold,
            bg=COLORS["surface"],
            fg=COLORS["text_primary"],
        )
        self.lbl_log_title.pack(anchor=tk.W, pady=(0, 10))

        log_frame = tk.Frame(
            inner,
            bg="#f8fafc",
            highlightbackground=COLORS["border"],
            highlightthickness=1,
            bd=0,
        )
        log_frame.pack(fill=tk.BOTH, expand=True)

        self.txt_log = tk.Text(
            log_frame,
            height=12,
            font=self.font_mono,
            bg="#f8fafc",
            fg=COLORS["text_primary"],
            relief="flat",
            padx=12,
            pady=12,
            wrap=tk.WORD,
        )
        self.txt_log.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(log_frame, orient=tk.VERTICAL, command=self.txt_log.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.txt_log.configure(yscrollcommand=scrollbar.set)

    # --------------------------------------------------------------------- #
    # Utilitaires
    # --------------------------------------------------------------------- #
    def _center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (width // 2)
        y = (self.root.winfo_screenheight() // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def _log(self, message: str):
        self.txt_log.insert(tk.END, f"• {message}\n")
        self.txt_log.see(tk.END)
        self.root.update_idletasks()

    def _set_progress_bar(self, value: float):
        value = max(0.0, min(100.0, float(value)))
        self.progress_var.set(value)
        canvas_width = self.progress_bar.winfo_width()
        if canvas_width > 1:
            fill_width = int(canvas_width * (value / 100.0))
            self.progress_bar.coords(self.progress_fill, 0, 0, fill_width, 14)

    def _show_progress_page(self, title_key: str = "progress_title"):
        """Bascule vers la page 2 (progression) et la réinitialise."""
        lang = self.current_lang.get()
        self._progress_state = "running"
        self.main_page.pack_forget()
        self.progress_page.pack(fill=tk.BOTH, expand=True)

        self.lbl_progress_title.configure(text=t(title_key, lang), fg=COLORS["text_primary"])
        file_name = self.selected_pdf_path.name if self.selected_pdf_path else ""
        self.lbl_progress_file.configure(text=t("progress_file", lang, file_name))
        self.lbl_progress_percent.configure(text="0 %", fg=COLORS["primary"])
        self.lbl_progress_status.configure(text=t("log_preparing", lang))
        self.lbl_log_title.configure(text=t("log_title", lang))
        self.btn_back.pack_forget()
        self.btn_open_folder.pack_forget()
        self.saved_frame.pack_forget()
        self._last_output_path = None
        self.lbl_saved_path.configure(text="")
        self.txt_log.delete("1.0", tk.END)

        self.root.update_idletasks()
        self._set_progress_bar(0)
        self.root.update_idletasks()

    def _back_to_main(self):
        """Revient à la page d'accueil."""
        self._progress_state = "idle"
        self.progress_page.pack_forget()
        self.main_page.pack(fill=tk.BOTH, expand=True)
        self.root.update_idletasks()

    def _update_progress(self, value: float, text: str = ""):
        value = max(0.0, min(100.0, float(value)))
        self._set_progress_bar(value)
        self.lbl_progress_percent.configure(text=f"{int(round(value))} %")
        if text:
            self.lbl_progress_status.configure(text=text)
        self.root.update_idletasks()

    # --------------------------------------------------------------------- #
    # Validation et sélection du PDF
    # --------------------------------------------------------------------- #
    def _is_valid_pdf(self, path: Path) -> bool:
        """Vérifie que le fichier est réellement un PDF valide."""
        try:
            if not path.is_file():
                return False
            with open(path, "rb") as f:
                header = f.read(1024)
            if b"%PDF-" not in header:
                return False
            if PYMUPDF_AVAILABLE:
                doc = fitz.open(str(path))
                try:
                    if not getattr(doc, "is_pdf", True) or doc.page_count < 1:
                        return False
                finally:
                    doc.close()
            return True
        except Exception:
            return False

    def _detect_language_from_doc(self, doc):
        """Détecte la langue dominante du document (langdetect)."""
        if not LANGDETECT_AVAILABLE:
            return None
        sample_parts = []
        total_len = 0
        for pno in range(min(doc.page_count, 3)):
            try:
                text = doc[pno].get_text("text") or ""
            except Exception:
                text = ""
            if text.strip():
                sample_parts.append(text)
                total_len += len(text)
                if total_len >= 3000:
                    break
        sample = " ".join(sample_parts).strip()
        if not sample:
            return None
        try:
            code = detect_language(sample)
        except Exception:
            return None
        if not code:
            return None
        if code.startswith("zh"):
            return "zh"
        code = code.split("-")[0]
        if code in PDF_LANGUAGES and code != "auto":
            return code
        return None

    def _set_source_language_ui(self, code: str):
        """Met à jour la langue source sélectionnée dans l'interface."""
        self.source_lang.set(code)
        if hasattr(self, "combo_source"):
            src_codes = list(PDF_LANGUAGES.keys())
            if code in src_codes:
                self.combo_source.current(src_codes.index(code))

    def _choose_pdf(self):
        lang = self.current_lang.get()
        file_path = filedialog.askopenfilename(
            title=t("btn_choose_pdf", lang),
            filetypes=[("Fichiers PDF", "*.pdf"), ("Tous les fichiers", "*.*")],
        )
        if not file_path:
            return
        path = Path(file_path)
        if not self._is_valid_pdf(path):
            messagebox.showerror(
                t("error_invalid_pdf_title", lang),
                t("error_invalid_pdf", lang),
            )
            return

        self.selected_pdf_path = path
        self.pdf_path_var.set(path.name)
        self._log(t("log_file_selected", lang, path.name))

        output_name = f"{path.stem}_traduit{path.suffix}"
        self.output_pdf_path = path.parent / output_name

        # Détection automatique de la langue source si "auto"
        if self.source_lang.get() == "auto" and PYMUPDF_AVAILABLE and LANGDETECT_AVAILABLE:
            detected = None
            try:
                doc = fitz.open(str(path))
                try:
                    detected = self._detect_language_from_doc(doc)
                finally:
                    doc.close()
            except Exception:
                detected = None
            if detected:
                self._set_source_language_ui(detected)
                self._log(t("log_lang_detected", lang, self._pdf_lang_label(detected, lang)))

    # --------------------------------------------------------------------- #
    # Lancement de la traduction
    # --------------------------------------------------------------------- #
    def _start_translation(self):
        lang = self.current_lang.get()
        if not self.selected_pdf_path or not self.selected_pdf_path.exists():
            messagebox.showwarning(
                t("warning_no_file_title", lang),
                t("warning_no_file", lang),
            )
            return

        if self.is_translating:
            messagebox.showinfo(
                t("info_busy_title", lang),
                t("info_busy", lang),
            )
            return

        # Vérification des dépendances
        missing = []
        install_cmds = []
        if not PYMUPDF_AVAILABLE:
            missing.append("PyMuPDF")
            install_cmds.append("pip install PyMuPDF")
        if not TRANSLATOR_AVAILABLE:
            missing.append("deep-translator")
            install_cmds.append("pip install deep-translator")
        if missing:
            messagebox.showerror(
                t("error_missing_deps_title", lang),
                t("error_missing_deps", lang, ", ".join(missing), "\n".join(install_cmds)),
            )
            return

        self.is_translating = True
        self.btn_translate.configure(state=tk.DISABLED, bg="#94a3b8")
        self._show_progress_page("progress_title")
        self._update_progress(0, t("log_preparing", lang))

        thread = threading.Thread(
            target=self._run_translation,
            args=(lang, self.source_lang.get(), self.target_lang.get()),
            daemon=True,
        )
        thread.start()

    # --------------------------------------------------------------------- #
    # Utilitaires de traduction (thread de travail)
    # --------------------------------------------------------------------- #
    def _poll_ui_queue(self):
        """Exécute sur le thread principal les mises à jour demandées par le worker."""
        try:
            while True:
                callback = self._ui_queue.get_nowait()
                try:
                    callback()
                except Exception:
                    pass
        except queue.Empty:
            pass
        try:
            self.root.after(50, self._poll_ui_queue)
        except Exception:
            pass

    def _log_async(self, message: str):
        self._ui_queue.put(lambda m=message: self._log(m))

    def _progress_async(self, value: float, text: str = ""):
        self._ui_queue.put(lambda v=value, tx=text: self._update_progress(v, tx))

    @staticmethod
    def _shorten(text: str, limit: int = 60) -> str:
        text = " ".join(str(text).split())
        if len(text) <= limit:
            return text
        return text[: max(0, limit - 1)] + "…"

    @staticmethod
    def _int_to_rgb(color_int) -> tuple[float, float, float]:
        try:
            color_int = int(color_int)
        except Exception:
            return (0.0, 0.0, 0.0)
        return (
            ((color_int >> 16) & 255) / 255.0,
            ((color_int >> 8) & 255) / 255.0,
            (color_int & 255) / 255.0,
        )

    @staticmethod
    def _split_sentences(text: str) -> list[str]:
        text = " ".join(text.split())
        if not text:
            return []
        parts = re.split(r"(?<=[.!?])\s+|(?<=[。！？])", text)
        parts = [p.strip() for p in parts if p and p.strip()]
        return parts or [text]

    def _extract_text_blocks(self, page):
        """Extrait les blocs de texte d'une page : (rect, texte, taille police, couleur)."""
        result = []
        try:
            data = page.get_text("dict")
        except Exception:
            return result

        for block in data.get("blocks", []):
            if block.get("type") != 0:
                continue
            lines_text = []
            fontsize = None
            color_int = 0
            for line in block.get("lines", []):
                parts = []
                for span in line.get("spans", []):
                    span_text = span.get("text", "")
                    if span_text:
                        parts.append(span_text)
                        if fontsize is None:
                            fontsize = span.get("size", 11)
                            color_int = span.get("color", 0)
                line_text = "".join(parts).strip()
                if line_text:
                    lines_text.append(line_text)

            if not lines_text:
                continue

            text = ""
            for line_text in lines_text:
                if not text:
                    text = line_text
                elif text.endswith("-") and line_text[:1].islower():
                    text = text[:-1] + line_text
                else:
                    text += " " + line_text
            text = " ".join(text.split())
            if not text:
                continue

            try:
                rect = fitz.Rect(block.get("bbox"))
            except Exception:
                continue
            if rect.width <= 1 or rect.height <= 1:
                continue

            result.append(
                (rect, text, float(fontsize or 11), self._int_to_rgb(color_int))
            )
        return result

    @staticmethod
    def _google_code(code: str) -> str:
        if code == "auto":
            return "auto"
        return {"zh": "zh-CN"}.get(code, code)

    def _make_providers(self, src: str, tgt: str):
        """Retourne la liste ordonnée des moteurs de traduction disponibles."""
        providers = []

        # 1) Google Translate : API JSON directe en priorité
        src_code = self._google_code(src)
        tgt_code = self._google_code(tgt)
        if REQUESTS_AVAILABLE:
            providers.append(("Google", GoogleApiTranslator(src_code, tgt_code)))
        elif TRANSLATOR_AVAILABLE:
            try:
                try:
                    prov = GoogleTranslator(source=src_code, target=tgt_code)
                except Exception:
                    if tgt == "zh":
                        prov = GoogleTranslator(source=src_code, target="zh-cn")
                    else:
                        raise
                providers.append(("Google", prov))
            except Exception:
                pass

        # 2) MyMemory (moteur de secours)
        if MYMEMORY_AVAILABLE and src != "auto":
            try:
                src_loc = MYMEMORY_LOCALES.get(src, src)
                tgt_loc = MYMEMORY_LOCALES.get(tgt, tgt)
                providers.append(
                    ("MyMemory", MyMemoryTranslator(source=src_loc, target=tgt_loc))
                )
            except Exception:
                pass

        return providers

    @staticmethod
    def _split_for_limit(text: str, limit: int = 450) -> list[str]:
        """Découpe un texte trop long en morceaux (limite MyMemory : 500 caractères)."""
        text = text.strip()
        if len(text) <= limit:
            return [text] if text else []
        chunks = []
        remaining = text
        while len(remaining) > limit:
            cut = remaining.rfind(" ", 0, limit)
            if cut < limit // 3:
                cut = limit
            chunk = remaining[:cut].strip()
            if chunk:
                chunks.append(chunk)
            remaining = remaining[cut:].strip()
        if remaining:
            chunks.append(remaining)
        return chunks

    def _provider_translate(self, name: str, provider, text: str) -> str:
        """Traduit un texte avec un moteur donné et vérifie que la réponse est valide."""
        if name == "MyMemory":
            parts = []
            for chunk in self._split_for_limit(text):
                part = provider.translate(chunk)
                if part is None or not str(part).strip():
                    raise RuntimeError("réponse vide")
                part = str(part).strip()
                if "MYMEMORY WARNING" in part.upper():
                    raise RuntimeError(part[:120])
                parts.append(part)
            if not parts:
                raise RuntimeError("réponse vide")
            return " ".join(parts)

        result = provider.translate(text)
        if result is None or not str(result).strip():
            raise RuntimeError("réponse vide")
        return str(result).strip()

    def _translate_sentence_robust(self, sentence: str, providers, state: dict):
        """Traduit une phrase en essayant tous les moteurs, avec nouvelles tentatives.

        Aucun moteur n'est abandonné définitivement : après un délai de repos
        (cooldown), il est réessayé pour les phrases suivantes. Retourne
        (traduction ou None, nom du moteur ou None).
        """
        max_rounds = 3
        for round_idx in range(max_rounds):
            for name, provider in providers:
                now = time.time()
                if state["cooldown"].get(name, 0.0) > now:
                    continue
                # Limitation du débit (~3 requêtes/seconde maximum)
                wait = 0.33 - (now - state["last_request"])
                if wait > 0:
                    time.sleep(wait)
                state["last_request"] = time.time()
                try:
                    candidate = self._provider_translate(name, provider, sentence)
                    state["cooldown"].pop(name, None)
                    state["last_error"].pop(name, None)
                    return candidate, name
                except Exception as exc:
                    state["last_error"][name] = self._shorten(str(exc), 120)
                    base = 4.0 if name == "Google" else 3.0
                    state["cooldown"][name] = time.time() + base * (round_idx + 1)

            if round_idx < max_rounds - 1:
                upcoming = [t for t in state["cooldown"].values() if t > time.time()]
                if upcoming:
                    pause = max(0.8, min(max(upcoming) - time.time() + 0.15, 8.2))
                else:
                    pause = 1.0
                time.sleep(pause)
        return None, None

    def _get_font_config(self, target_lang: str):
        """Retourne (nom de police, fichier de police ou None)."""
        if target_lang == "zh":
            return ("china-s", None)
        if target_lang == "ja":
            return ("japan", None)

        candidates = []
        if self.os_name == "win32":
            candidates = [
                r"C:\Windows\Fonts\arial.ttf",
                r"C:\Windows\Fonts\segoeui.ttf",
                r"C:\Windows\Fonts\calibri.ttf",
            ]
        elif self.os_name == "darwin":
            candidates = [
                "/System/Library/Fonts/Supplemental/Arial.ttf",
                "/Library/Fonts/Arial.ttf",
            ]
        else:
            candidates = [
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf",
            ]
        for candidate in candidates:
            if os.path.exists(candidate):
                return ("F0", candidate)
        return ("helv", None)

    def _insert_text_fitted(self, page, rect, text, fontsize, color, font_name):
        """Insère le texte traduit dans la zone d'origine en ajustant la taille.

        Retourne True si le texte a été inséré (la phrase n'est jamais perdue).
        """
        try:
            current = float(fontsize or 11)
        except Exception:
            current = 11.0
        current = max(5.0, min(current, 36.0))

        fonts = [font_name]
        if font_name != "helv":
            fonts.append("helv")

        def try_insert(target_rect, size, fname):
            try:
                rc = page.insert_textbox(
                    target_rect,
                    text,
                    fontsize=size,
                    fontname=fname,
                    color=color,
                    align=0,
                )
                return rc is not None and rc >= 0
            except Exception:
                return False

        # 1) Taille d'origine puis réduction progressive dans la zone d'origine
        size = current
        while size >= 4.0:
            for fname in fonts:
                if try_insert(rect, size, fname):
                    return True
            size -= 0.5

        # 2) Agrandir la zone vers le bas (dans les limites de la page)
        page_limit = page.rect.y1 - 8.0
        max_y1 = max(rect.y1, page_limit)
        factor = 1.25
        while factor <= 6.0:
            new_y1 = min(max_y1, rect.y1 + rect.height * (factor - 1.0) + 12.0)
            expanded = fitz.Rect(rect.x0, rect.y0, rect.x1, new_y1)
            for size_try in (6.0, 5.0, 4.0):
                for fname in fonts:
                    if try_insert(expanded, size_try, fname):
                        return True
            if new_y1 >= max_y1:
                break
            factor += 0.5

        # 3) Dernier recours : écriture directe pour ne jamais perdre la phrase
        for fname in fonts:
            try:
                page.insert_text(
                    (rect.x0, rect.y0 + 4.0),
                    text,
                    fontsize=4.0,
                    fontname=fname,
                    color=color,
                )
                return True
            except Exception:
                continue
        return False

    # --------------------------------------------------------------------- #
    # Traduction complète (exécutée dans un thread séparé)
    # --------------------------------------------------------------------- #
    def _run_translation(self, lang: str, src: str, tgt: str):
        doc = None
        try:
            doc = fitz.open(str(self.selected_pdf_path))
            if doc.needs_pass:
                raise RuntimeError("PDF protégé par mot de passe / password protected PDF")
            page_count = doc.page_count
            if page_count < 1:
                raise RuntimeError("PDF vide / empty PDF")

            self._log_async(t("log_pdf_valid", lang, page_count))

            # Détection de la langue source si nécessaire
            if src == "auto":
                self._log_async(t("log_detecting_lang", lang))
                detected = self._detect_language_from_doc(doc)
                if detected:
                    src = detected
                    self._ui_queue.put(lambda d=detected: self._set_source_language_ui(d))
                    self._log_async(t("log_lang_detected", lang, self._pdf_lang_label(detected, lang)))
                else:
                    self._log_async(t("log_lang_detect_failed", lang, t("auto_detect", lang)))

            self._log_async(t(
                "log_start", lang, page_count,
                self._pdf_lang_label(src, lang),
                self._pdf_lang_label(tgt, lang),
            ))

            providers = self._make_providers(src, tgt)
            if not providers:
                raise RuntimeError("Aucun moteur de traduction disponible / No translation engine available")
            provider_state = {"last_request": 0.0, "cooldown": {}, "last_error": {}}
            font_name, font_file = self._get_font_config(tgt)

            # Comptage des blocs de texte pour la barre de progression
            total_blocks = 0
            for pno in range(page_count):
                total_blocks += len(self._extract_text_blocks(doc[pno]))
            processed_blocks = 0
            cache = {}
            sentences_total = 0
            sentences_failed = 0

            for pno in range(page_count):
                page = doc[pno]
                self._log_async(t("log_page_start", lang, pno + 1, page_count))

                image_count = len(page.get_images(full=True))
                if image_count:
                    self._log_async(t("log_images_preserved", lang, image_count, pno + 1))

                blocks = self._extract_text_blocks(page)
                if not blocks:
                    progress = (
                        ((pno + 1) / page_count * 100)
                        if total_blocks == 0
                        else (processed_blocks / total_blocks * 100)
                    )
                    self._progress_async(progress, t("status_translating_page", lang, pno + 1, page_count))
                    continue

                self._log_async(t("log_blocks_found", lang, len(blocks), pno + 1))
                translation_items = []

                for rect, text, fontsize, color in blocks:
                    sentences = self._split_sentences(text)
                    translated_parts = []
                    for sentence in sentences:
                        sentences_total += 1
                        if sentence in cache:
                            translated = cache[sentence]
                        else:
                            translated, _engine = self._translate_sentence_robust(
                                sentence, providers, provider_state
                            )
                            if translated:
                                cache[sentence] = translated
                            else:
                                sentences_failed += 1
                                self._log_async(t(
                                    "error_sentence_untranslated", lang,
                                    self._shorten(sentence, 80),
                                ))
                                details = "; ".join(
                                    f"{name}: {err}"
                                    for name, err in provider_state["last_error"].items()
                                )
                                if details:
                                    self._log_async(t(
                                        "error_translation", lang,
                                        self._shorten(details, 140),
                                    ))

                        if not translated:
                            translated = sentence
                        translated_parts.append(translated)
                        self._log_async(t(
                            "log_sentence", lang,
                            pno + 1,
                            self._shorten(sentence),
                            self._shorten(translated),
                        ))

                    translated_text = " ".join(translated_parts).strip() or text
                    translation_items.append((rect, translated_text, fontsize, color))
                    processed_blocks += 1
                    if total_blocks:
                        progress = processed_blocks / total_blocks * 100
                    else:
                        progress = (pno + 1) / page_count * 100
                    self._progress_async(progress, t("status_translating_page", lang, pno + 1, page_count))

                # Supprimer le texte original en préservant les images et graphiques
                for rect, _, _, _ in translation_items:
                    try:
                        page.add_redact_annot(rect, fill=None)
                    except Exception:
                        pass
                redact_images = getattr(fitz, "PDF_REDACT_IMAGE_NONE", 0)
                redact_graphics = getattr(fitz, "PDF_REDACT_LINE_ART_NONE", 0)
                try:
                    page.apply_redactions(images=redact_images, graphics=redact_graphics)
                except TypeError:
                    try:
                        page.apply_redactions(images=redact_images)
                    except Exception:
                        pass

                used_font = font_name
                if font_file:
                    try:
                        page.insert_font(fontname=font_name, fontfile=font_file)
                    except Exception:
                        used_font = "helv"

                for rect, translated_text, fontsize, color in translation_items:
                    if not self._insert_text_fitted(
                        page, rect, translated_text, fontsize, color, used_font
                    ):
                        self._log_async(t("log_insert_failed", lang, pno + 1))

                self._log_async(t("log_page_done", lang, pno + 1, page_count))

            if sentences_total:
                self._log_async(t(
                    "log_summary", lang,
                    sentences_total - sentences_failed,
                    sentences_total,
                    sentences_failed,
                ))
            self._log_async(t("log_saving", lang))
            out_path = self.output_pdf_path or self.selected_pdf_path.with_name(
                f"{self.selected_pdf_path.stem}_traduit{self.selected_pdf_path.suffix}"
            )
            if out_path.exists():
                try:
                    out_path.unlink()
                except Exception:
                    pass
            doc.save(str(out_path), garbage=4, deflate=True)
            doc.close()
            doc = None
            out_str = str(out_path)
            self._ui_queue.put(lambda p=out_str: self._translation_finished(p))
        except Exception as exc:
            if doc is not None:
                try:
                    doc.close()
                except Exception:
                    pass
            err_str = str(exc)
            self._ui_queue.put(lambda m=err_str: self._translation_failed(m))

    def _translation_finished(self, out_path: str | None = None):
        lang = self.current_lang.get()
        self.is_translating = False
        self._progress_state = "done"
        self.btn_translate.configure(state=tk.NORMAL, bg=COLORS["primary"])
        self.lbl_progress_title.configure(
            text=t("progress_title_done", lang), fg=COLORS["success"]
        )
        self._update_progress(100, t("log_finished", lang))
        self._log(t("log_finished", lang))
        if out_path:
            self._last_output_path = Path(out_path)
            self._log(t("log_saved", lang, out_path))
            self.lbl_saved_caption.configure(text=t("progress_saved_location", lang))
            self.lbl_saved_path.configure(text=str(out_path))
            self.saved_frame.pack(fill=tk.X, pady=(0, 18), before=self.lbl_log_title)
        self.btn_back.configure(text=t("btn_back", lang))
        self.btn_back.pack(side=tk.LEFT, fill=tk.X, expand=True)
        if out_path:
            self.btn_open_folder.configure(text=t("btn_open_folder", lang))
            self.btn_open_folder.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(12, 0))

    def _translation_failed(self, error_msg: str):
        lang = self.current_lang.get()
        self.is_translating = False
        self._progress_state = "failed"
        self.btn_translate.configure(state=tk.NORMAL, bg=COLORS["primary"])
        self.lbl_progress_title.configure(
            text=t("progress_title_failed", lang), fg=COLORS["danger"]
        )
        self._update_progress(0, t("translation_failed_title", lang))
        self._log(t("translation_failed_msg", lang, error_msg))
        self.btn_back.configure(text=t("btn_back", lang))
        self.btn_back.pack(fill=tk.X)

    def _open_output_folder(self):
        """Ouvre le dossier contenant le PDF traduit, avec sélection du fichier si possible."""
        lang = self.current_lang.get()
        path = self._last_output_path or self.output_pdf_path
        if path is None:
            return
        path = Path(path)
        folder = path.parent
        try:
            if not folder.exists():
                raise FileNotFoundError(str(folder))
            if self.os_name == "win32":
                if path.exists():
                    subprocess.Popen(["explorer", f"/select,{path}"])
                else:
                    subprocess.Popen(["explorer", str(folder)])
            elif self.os_name == "darwin":
                if path.exists():
                    subprocess.Popen(["open", "-R", str(path)])
                else:
                    subprocess.Popen(["open", str(folder)])
            else:
                subprocess.Popen(["xdg-open", str(folder)])
        except Exception as exc:
            messagebox.showerror(
                t("error_open_folder_title", lang),
                t("error_open_folder", lang, str(exc)),
            )

    def _on_close(self):
        if self.is_translating:
            if not messagebox.askokcancel(
                t("confirm_close_title", self.current_lang.get()),
                t("confirm_close", self.current_lang.get()),
            ):
                return
        self.root.destroy()


# =============================================================================
# Point d'entrée
# =============================================================================
if __name__ == "__main__":
    root = tk.Tk()
    app = PDFTranslatorApp(root)
    root.mainloop()
