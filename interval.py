# interval.py - содержит логику дробления интервалов на N-минутки

from datetime import datetime, timedelta
import pandas as pd
from config import (
    INTERVAL_TO_MINUTES,
    REQUIRED_INPUT_COLUMNS,
    EMPTY_VALUES,
    validate_combination
)


class IntervalSplitter:
    """
    Класс для дробления временных интервалов
    """

    def __init__(self, input_interval, output_interval):
        """
        Инициализация сплиттера

        Args:
            input_interval (str): Входной интервал ("1 час", "30 минут", "15 минут", "10 минут")
            output_interval (str): Выходной интервал ("15 минут", "10 минут", "5 минут")
        """
        self.input_interval = input_interval
        self.output_interval = output_interval

        # получаем минуты из конфига
        self.input_minutes = INTERVAL_TO_MINUTES[input_interval]
        self.output_minutes = INTERVAL_TO_MINUTES[output_interval]
        self.ratio = self.input_minutes // self.output_minutes

        # делаем валидацию значений
        validate_combination(input_interval, output_interval, raise_error=True)

    def _parse_interval(self, interval_str):
        """
        Парсит строку интервала в формате 'ДД.ММ.ГГГГ ЧЧ:ММ:СС' или 'ДД.ММ.ГГГГ Ч:ММ'
        Args: interval_str (str or pd.Timestamp): Строка интервала или Timestamp
        Returns: datetime: Объект datetime
        """
        # проверяем формат даты
        if isinstance(interval_str, (pd.Timestamp, datetime)):
            return interval_str

        # преобразуем в строку
        interval_str = str(interval_str).strip()

        # пробуем разные форматы
        formats = [
            '%d.%m.%Y %H:%M:%S',  # 01.01.2026 00:00:00
            '%d.%m.%Y %H:%M',  # 01.01.2026 00:00
            '%d.%m.%Y %-H:%M',  # 01.01.2026 0:00 (Windows)
            '%d.%m.%Y %-H:%M:%S',  # 01.01.2026 0:00:00 (Windows)
            '%d.%m.%Y %#H:%M',  # 01.01.2026 0:00 (Linux)
            '%d.%m.%Y %#H:%M:%S',  # 01.01.2026 0:00:00 (Linux)
        ]

        for fmt in formats:
            try:
                return datetime.strptime(interval_str, fmt)
            except ValueError:
                continue

        # если ни один формат не подошел
        raise ValueError(
            f"Неверный формат интервала: {interval_str}. "
            f"Ожидается: ДД.ММ.ГГГГ ЧЧ:ММ:СС или ДД.ММ.ГГГГ Ч:ММ"
        )

    def _normalize_interval(self, interval_val):
        """
        Нормализует интервал до целых значений (математическое округление)
        Args: interval_val: Значение интервала (строка или Timestamp)
        Returns: str: Нормализованная строка интервала
        """
        dt = self._parse_interval(interval_val)
        # математическое округление до ближайшего кратного входному интервалу
        minutes = dt.minute
        remainder_minutes = minutes % self.input_minutes

        if remainder_minutes == 0:
            dt = dt.replace(second=0, microsecond=0)
        else:
            # если остаток меньше половины интервала - округляем вниз, иначе вверх
            if remainder_minutes < self.input_minutes / 2:
                # округляем вниз
                dt = dt.replace(minute=minutes - remainder_minutes, second=0, microsecond=0)
            else:
                # округляем вверх
                minutes_to_add = self.input_minutes - remainder_minutes
                dt = dt + timedelta(minutes=minutes_to_add)
                dt = dt.replace(second=0, microsecond=0)
        return dt.strftime('%d.%m.%Y %H:%M:%S')

    def _deduplicate_dataframe(self, df):
        """
        Удаляет дублирующиеся интервалы, оставляя первый из них
        Args: df (pd.DataFrame): DataFrame с колонкой 'Интервал'
        Returns: pd.DataFrame: DataFrame без дубликатов
        """
        # создаем копию DataFrame
        df_clean = df.copy()
        # нормализуем интервалы для сравнения
        df_clean['_normalized_interval'] = df_clean['Интервал'].apply(self._normalize_interval)

        # проверяем наличие дубликатов
        duplicates = df_clean['_normalized_interval'].duplicated()
        duplicate_count = duplicates.sum()

        if duplicate_count > 0:
            # оставляем только первые вхождения (keep='first')
            df_clean = df_clean.drop_duplicates(subset=['_normalized_interval'], keep='first')
            # удаляем временный столбец
            df_clean = df_clean.drop(columns=['_normalized_interval'])
            # возвращаем очищенный DataFrame
            return df_clean

        else:
            # если дубликатов нет, просто удаляем временный столбец
            df_clean = df_clean.drop(columns=['_normalized_interval'])
            return df_clean

    def _split_single_interval(self, interval_val, calls, aht):
        """
        Разбивает один интервал на N более мелких

        Args:
            interval_val: Значение интервала (строка или Timestamp)
            calls (int): Количество обращений
            aht (float): AHT

        Returns:
            list: Список словарей с разбитыми интервалами
        """
        # парсим начальное время
        start_time = self._parse_interval(interval_val)

        # математическое округление до ближайшего кратного входному интервалу
        minutes = start_time.minute
        remainder_minutes = minutes % self.input_minutes

        if remainder_minutes == 0:
            # если уже кратно, оставляем как есть
            start_time = start_time.replace(second=0, microsecond=0)
        else:
            # если остаток меньше половины интервала - округляем вниз, иначе вверх
            if remainder_minutes < self.input_minutes / 2:
                # округляем вниз
                start_time = start_time.replace(minute=minutes - remainder_minutes, second=0, microsecond=0)
            else:
                # округляем вверх
                minutes_to_add = self.input_minutes - remainder_minutes
                start_time = start_time + timedelta(minutes=minutes_to_add)
                start_time = start_time.replace(second=0, microsecond=0)

        # целочисленное деление и остаток
        base = calls // self.ratio
        remainder = calls % self.ratio
        results = []

        # создаем output_minutes-интервалы
        for i in range(self.ratio):
            current_start = start_time + timedelta(minutes=self.output_minutes * i)

            # количество обращений: remainder добавляем к первому интервалу
            if i == 0:
                calls_split = base + remainder
            else:
                calls_split = base

            # если обращений нет, то AHT = 0
            aht_split = aht if calls_split > 0 else 0
            # округляем AHT до целого по математическим правилам
            aht_split = round(aht_split)

            # формируем столбцы выходного файла
            results.append({
                'Начало временного интервала': current_start.strftime('%d.%m.%Y %H:%M:%S'),
                'Уникальные поступившие': EMPTY_VALUES['Уникальные поступившие'],
                'Уникальные обработанные': EMPTY_VALUES['Уникальные обработанные'],
                'Уникальные пропущенные': EMPTY_VALUES['Уникальные пропущенные'],
                'Неуникальные поступившие': calls_split,
                'Неуникальные обработанные': calls_split,
                'Неуникальные потерянные': EMPTY_VALUES['Неуникальные потерянные'],
                'Среднее время разговора': aht_split,
                'Средняя длительность постобработки': EMPTY_VALUES['Средняя длительность постобработки']
            })

        return results

    def split_dataframe(self, df):
        """
        Разбивает все интервалы в DataFrame
        Args: df (pd.DataFrame): DataFrame с колонками 'Интервал', 'Обращения', 'AHT'
        Returns: pd.DataFrame: DataFrame с разбитыми интервалами
        """
        # проверяем наличие необходимых колонок (используем REQUIRED_INPUT_COLUMNS из config)
        missing_cols = [col for col in REQUIRED_INPUT_COLUMNS if col not in df.columns]
        if missing_cols:
            raise ValueError(f"В файле отсутствуют столбцы: {', '.join(missing_cols)}")

        # удаляем дубликаты (оставляем первый)
        df_clean = self._deduplicate_dataframe(df)

        # проверяем, были ли удалены дубликаты
        if len(df_clean) < len(df):
            duplicate_count = len(df) - len(df_clean)
            # сохраняем информацию о дубликатах в атрибут для возможности логирования
            self._duplicates_removed = duplicate_count
        else:
            self._duplicates_removed = 0

        all_results = []

        for _, row in df_clean.iterrows():
            interval_val = row['Интервал']
            calls = row['Обращения']
            aht = row['AHT']

            # разбиваем интервал
            split_results = self._split_single_interval(interval_val, calls, aht)
            all_results.extend(split_results)

        return pd.DataFrame(all_results)


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def format_output_filename(original_name, input_interval, output_interval):
    """
    Форматирует имя выходного файла

    Args:
        original_name (str): Исходное имя файла
        input_interval (str): Входной интервал
        output_interval (str): Выходной интервал

    Returns:
        str: Имя выходного файла
    """
    if '.' in original_name:
        name_part, ext_part = original_name.rsplit('.', 1)
        return f"{name_part}_разбивка_{input_interval}_на_{output_interval}.{ext_part}"
    else:
        return f"{original_name}_разбивка_{input_interval}_на_{output_interval}.xlsx"