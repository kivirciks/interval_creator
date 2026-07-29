# config.py - содержит общие настройки, проверки и статические данные

# ==================== НАСТРОЙКИ ПРИЛОЖЕНИЯ ====================

# заголовок приложения
APP_TITLE = "📊 WFM CC - Дробление временных интервалов"
APP_LAYOUT = "wide"

# ==================== НАСТРОЙКИ ИНТЕРФЕЙСА ====================

# цвета и стили страницы
COLORS = {
    "primary": "#0066CC",  # синий
    "success": "#00A65A",  # зеленый
    "warning": "#F39C12",  # оранжевый
    "danger": "#DD4B39",  # красный
    "info": "#00C0EF"  # голубой
}

# тексты для интерфейса
UI_TEXTS = {
    "upload_title": "📁 Загрузка файла",
    "upload_help": "Файл должен содержать столбцы: 'Интервал', 'Обращения', 'AHT'",
    "original_data_title": "📋 Исходные данные",
    "result_title": "📊 Результат дробления",
    "run_button": "🚀 Запустить алгоритм",
    "download_button": "📥 Скачать результат (Excel)",
    "no_data_message": "👈 Загрузите файл и нажмите 'Запустить алгоритм'",
    "settings_title": "⚙️ Настройки",
    "mode_title": "Режим загрузки",
    "input_label": "Интервал входного файла",
    "output_label": "Интервал выходного файла",
    "mode_single": "Один файл",
    "mode_zip": "ZIP-архив (в разработке)"
}

# ==================== НАСТРОЙКИ ФАЙЛОВ ====================

# допустимые расширения файлов
ALLOWED_EXTENSIONS = [".xlsx", ".xls"]

# допустимые MIME-типы
ALLOWED_MIME_TYPES = [
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",  # .xlsx
    "application/vnd.ms-excel",  # .xls
]

# максимальный размер файла (в МБ)
MAX_FILE_SIZE_MB = 100

# ==================== НАСТРОЙКИ ИНТЕРВАЛОВ ====================

# доступные интервалы входного файла
AVAILABLE_INPUT_INTERVALS = ["1 час", "30 минут", "15 минут", "10 минут"]
# доступные интервалы выходного файла
AVAILABLE_OUTPUT_INTERVALS = ["15 минут", "10 минут", "5 минут"]

# маппинг интервалов в минуты
INTERVAL_TO_MINUTES = {
    "1 час": 60,
    "30 минут": 30,
    "15 минут": 15,
    "10 минут": 10,
    "5 минут": 5
}

# минуты в интервалы (обратный маппинг)
MINUTES_TO_INTERVAL = {v: k for k, v in INTERVAL_TO_MINUTES.items()}

# допустимые комбинации входных и выходных интервалов
VALID_COMBINATIONS = {
    "1 час": ["15 минут", "10 минут", "5 минут"],
    "30 минут": ["15 минут", "10 минут", "5 минут"],
    "15 минут": ["5 минут"],
    "10 минут": ["5 минут"]
}

# ==================== НАСТРОЙКИ КОЛОНОК ====================

# требуемые колонки во входном файле
REQUIRED_INPUT_COLUMNS = ['Интервал', 'Обращения', 'AHT']

# требуемые колонки в выходном файле
OUTPUT_COLUMNS = [
    'Начало временного интервала',
    'Уникальные поступившие',
    'Уникальные обработанные',
    'Уникальные пропущенные',
    'Неуникальные поступившие',
    'Неуникальные обработанные',
    'Неуникальные потерянные',
    'Среднее время разговора',
    'Средняя длительность постобработки'
]

# типы данных для выходных колонок
OUTPUT_COLUMN_TYPES = {
    'Начало временного интервала': 'datetime',
    'Уникальные поступившие': 'int',
    'Уникальные обработанные': 'int',
    'Уникальные пропущенные': 'int',
    'Неуникальные поступившие': 'int',
    'Неуникальные обработанные': 'int',
    'Неуникальные потерянные': 'int',
    'Среднее время разговора': 'int',
    'Средняя длительность постобработки': 'int'
}

# ==================== НАСТРОЙКИ ОБРАБОТКИ ====================

# пустые значения для колонок, которые не заполняются
EMPTY_VALUES = {
    'Уникальные поступившие': '',
    'Уникальные обработанные': '',
    'Уникальные пропущенные': '',
    'Неуникальные потерянные': 0,
    'Средняя длительность постобработки': 0
}

# ==================== ТЕКСТЫ ОШИБОК ====================

ERROR_MESSAGES = {
    "file_load_error": "❌ Ошибка загрузки файла: {error}",
    "missing_columns": "❌ В файле отсутствуют столбцы: {columns}",
    "invalid_combination": "❌ Недопустимая комбинация: {input} → {output}. Допустимые варианты: {valid}",
    "invalid_format": "❌ Неверный формат интервала: {value}. Ожидается: ДД.ММ.ГГГГ ЧЧ:ММ:СС",
    "processing_error": "❌ Ошибка обработки: {error}",
    "file_too_large": "❌ Файл слишком большой. Максимальный размер: {size} МБ",
    "invalid_extension": "❌ Недопустимое расширение файла. Разрешены: {extensions}",
    "not_multiple": "❌ {input} нельзя разбить на {output} ({input_min} мин не кратно {output_min} мин)"
}

# ==================== ТЕКСТЫ УСПЕШНЫХ СООБЩЕНИЙ ====================

SUCCESS_MESSAGES = {
    "file_loaded": "✅ Файл успешно загружен",
    "processing_done": "✅ Готово! Создано {rows} строк",
    "download_ready": "✅ Файл готов к скачиванию"
}

# ==================== ТЕКСТЫ ДЛЯ ПРОЦЕССА ВЫПОЛНЕНИЯ ====================

PROCESSING_MESSAGES = {
    "processing": "🔄 Дробление {input} на {output}...",
    "loading": "📂 Загрузка файла...",
    "saving": "💾 Сохранение результата..."
}

# ==================== НАСТРОЙКИ ЭКСПОРТА ====================

EXPORT_SETTINGS = {
    "default_engine": "openpyxl",
    "date_format": "%d.%m.%Y %H:%M:%S",
    "encoding": "utf-8"
}


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def get_valid_outputs(input_interval):
    """
    Возвращает допустимые выходные интервалы для заданного входного

    Args:
        input_interval (str): Входной интервал

    Returns:
        list: Список допустимых выходных интервалов
    """
    return VALID_COMBINATIONS.get(input_interval, [])


def is_valid_combination(input_interval, output_interval):
    """
    Проверяет, допустима ли комбинация входного и выходного интервалов

    Args:
        input_interval (str): Входной интервал
        output_interval (str): Выходной интервал

    Returns:
        bool: True если комбинация допустима
    """
    return output_interval in get_valid_outputs(input_interval)


def validate_combination(input_interval, output_interval, raise_error=True):
    """
    Проверяет комбинацию интервалов на допустимость и кратность

    Args:
        input_interval (str): Входной интервал
        output_interval (str): Выходной интервал
        raise_error (bool): Если True, выбрасывает исключение при ошибке

    Returns:
        tuple: (is_valid, error_message, valid_outputs)
            - is_valid (bool): True если комбинация допустима
            - error_message (str): Сообщение об ошибке или None
            - valid_outputs (list): Список допустимых выходных интервалов

    Raises:
        ValueError: Если raise_error=True и комбинация недопустима
    """
    valid_outputs = get_valid_outputs(input_interval)

    # Проверка: существует ли входной интервал
    if input_interval not in VALID_COMBINATIONS:
        error_msg = f"Недопустимый входной интервал: {input_interval}. Доступны: {', '.join(VALID_COMBINATIONS.keys())}"
        if raise_error:
            raise ValueError(error_msg)
        return False, error_msg, valid_outputs

    # Проверка: допустима ли комбинация
    if output_interval not in valid_outputs:
        error_msg = (
            f"Недопустимая комбинация: {input_interval} → {output_interval}. "
            f"Допустимые варианты: {', '.join(valid_outputs)}"
        )
        if raise_error:
            raise ValueError(error_msg)
        return False, error_msg, valid_outputs

    # Проверка кратности
    input_minutes = INTERVAL_TO_MINUTES[input_interval]
    output_minutes = INTERVAL_TO_MINUTES[output_interval]

    if input_minutes % output_minutes != 0:
        error_msg = (
            f"{input_interval} нельзя разбить на {output_interval} "
            f"({input_minutes} мин не кратно {output_minutes} мин)"
        )
        if raise_error:
            raise ValueError(error_msg)
        return False, error_msg, valid_outputs

    # Все проверки пройдены
    return True, None, valid_outputs


def get_interval_minutes(interval_str):
    """
    Возвращает количество минут для интервала

    Args:
        interval_str (str): Название интервала

    Returns:
        int: Количество минут
    """
    return INTERVAL_TO_MINUTES.get(interval_str, 0)


def get_minutes_interval(minutes):
    """
    Возвращает название интервала по количеству минут

    Args:
        minutes (int): Количество минут

    Returns:
        str: Название интервала
    """
    return MINUTES_TO_INTERVAL.get(minutes, "")


def validate_file_extension(filename):
    """
    Проверяет расширение файла

    Args:
        filename (str): Имя файла

    Returns:
        bool: True если расширение допустимо
    """
    import os
    ext = os.path.splitext(filename)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def validate_file_size(file_size_bytes):
    """
    Проверяет размер файла

    Args:
        file_size_bytes (int): Размер файла в байтах

    Returns:
        bool: True если размер допустим
    """
    max_size_bytes = MAX_FILE_SIZE_MB * 1024 * 1024
    return file_size_bytes <= max_size_bytes


def format_error_message(key, **kwargs):
    """
    Форматирует сообщение об ошибке

    Args:
        key (str): Ключ сообщения из ERROR_MESSAGES
        **kwargs: Параметры для форматирования

    Returns:
        str: Отформатированное сообщение
    """
    template = ERROR_MESSAGES.get(key, "")
    return template.format(**kwargs) if template else ""


def format_success_message(key, **kwargs):
    """
    Форматирует сообщение об успехе

    Args:
        key (str): Ключ сообщения из SUCCESS_MESSAGES
        **kwargs: Параметры для форматирования

    Returns:
        str: Отформатированное сообщение
    """
    template = SUCCESS_MESSAGES.get(key, "")
    return template.format(**kwargs) if template else ""
