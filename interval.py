# interval.py - содержит логику дробления интервалов и группировки сырых данных

from datetime import datetime, timedelta
import pandas as pd
from config import (
    INTERVAL_TO_MINUTES,
    REQUIRED_INPUT_COLUMNS,
    EMPTY_VALUES,
    RAW_REQUIRED_COLUMNS,
    OUTPUT_COLUMNS,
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
        """
        if isinstance(interval_str, (pd.Timestamp, datetime)):
            return interval_str

        interval_str = str(interval_str).strip()

        formats = [
            '%d.%m.%Y %H:%M:%S',
            '%d.%m.%Y %H:%M',
            '%d.%m.%Y %-H:%M',
            '%d.%m.%Y %-H:%M:%S',
            '%d.%m.%Y %#H:%M',
            '%d.%m.%Y %#H:%M:%S',
        ]

        for fmt in formats:
            try:
                return datetime.strptime(interval_str, fmt)
            except ValueError:
                continue

        raise ValueError(
            f"Неверный формат интервала: {interval_str}. "
            f"Ожидается: ДД.ММ.ГГГГ ЧЧ:ММ:СС или ДД.ММ.ГГГГ Ч:ММ"
        )

    def _normalize_interval(self, interval_val):
        """
        Нормализует интервал до целых значений (математическое округление)
        """
        dt = self._parse_interval(interval_val)
        minutes = dt.minute
        remainder_minutes = minutes % self.input_minutes

        if remainder_minutes == 0:
            dt = dt.replace(second=0, microsecond=0)
        else:
            if remainder_minutes < self.input_minutes / 2:
                dt = dt.replace(minute=minutes - remainder_minutes, second=0, microsecond=0)
            else:
                minutes_to_add = self.input_minutes - remainder_minutes
                dt = dt + timedelta(minutes=minutes_to_add)
                dt = dt.replace(second=0, microsecond=0)
        return dt.strftime('%d.%m.%Y %H:%M:%S')

    def _deduplicate_dataframe(self, df):
        """
        Удаляет дублирующиеся интервалы, оставляя первый из них
        """
        df_clean = df.copy()
        df_clean['_normalized_interval'] = df_clean['Интервал'].apply(self._normalize_interval)

        duplicates = df_clean['_normalized_interval'].duplicated()
        duplicate_count = duplicates.sum()

        if duplicate_count > 0:
            df_clean = df_clean.drop_duplicates(subset=['_normalized_interval'], keep='first')
            df_clean = df_clean.drop(columns=['_normalized_interval'])
            return df_clean
        else:
            df_clean = df_clean.drop(columns=['_normalized_interval'])
            return df_clean

    def _split_single_interval(self, interval_val, calls, aht):
        """
        Разбивает один интервал на N более мелких
        """
        start_time = self._parse_interval(interval_val)

        minutes = start_time.minute
        remainder_minutes = minutes % self.input_minutes

        if remainder_minutes == 0:
            start_time = start_time.replace(second=0, microsecond=0)
        else:
            if remainder_minutes < self.input_minutes / 2:
                start_time = start_time.replace(minute=minutes - remainder_minutes, second=0, microsecond=0)
            else:
                minutes_to_add = self.input_minutes - remainder_minutes
                start_time = start_time + timedelta(minutes=minutes_to_add)
                start_time = start_time.replace(second=0, microsecond=0)

        base = calls // self.ratio
        remainder = calls % self.ratio
        results = []

        for i in range(self.ratio):
            current_start = start_time + timedelta(minutes=self.output_minutes * i)

            if i == 0:
                calls_split = base + remainder
            else:
                calls_split = base

            aht_split = aht if calls_split > 0 else 0
            aht_split = round(aht_split)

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
        """
        missing_cols = [col for col in REQUIRED_INPUT_COLUMNS if col not in df.columns]
        if missing_cols:
            raise ValueError(f"В файле отсутствуют столбцы: {', '.join(missing_cols)}")

        df_clean = self._deduplicate_dataframe(df)

        if len(df_clean) < len(df):
            duplicate_count = len(df) - len(df_clean)
            self._duplicates_removed = duplicate_count
        else:
            self._duplicates_removed = 0

        all_results = []

        for _, row in df_clean.iterrows():
            interval_val = row['Интервал']
            calls = row['Обращения']
            aht = row['AHT']

            split_results = self._split_single_interval(interval_val, calls, aht)
            all_results.extend(split_results)

        return pd.DataFrame(all_results)


# ==================== ГРУППИРОВКА СЫРЫХ ДАННЫХ ====================

class RawDataGrouper:
    """
    Класс для группировки 'сырых' данных по временным окнам (5, 10, 15 минут).

    Логика:
        - 'Интервал'   -> округляется ВНИЗ до ближайшего кратного N-минутного окна
        - 'Обращения'  -> суммируется в рамках окна
        - 'AHT'        -> усредняется и округляется по математическим правилам

    Выходной формат совпадает с форматом IntervalSplitter (те же 9 колонок).
    """

    def __init__(self, group_interval):
        """
        Args:
            group_interval (str): Интервал группировки ("5 минут", "10 минут", "15 минут")
        """
        if group_interval not in INTERVAL_TO_MINUTES:
            raise ValueError(f"Недопустимый интервал группировки: {group_interval}")

        self.group_interval = group_interval
        self.group_minutes = INTERVAL_TO_MINUTES[group_interval]

    def _parse_time(self, value):
        """
        Парсит время из строки или Timestamp.
        Поддерживает форматы: 'ДД.ММ.ГГГГ ЧЧ:ММ:СС', 'ДД.ММ.ГГГГ ЧЧ:ММ' и т.п.
        """
        if isinstance(value, (pd.Timestamp, datetime)):
            return value

        value = str(value).strip()
        formats = [
            '%d.%m.%Y %H:%M:%S',
            '%d.%m.%Y %H:%M',
            '%d.%m.%Y %-H:%M',
            '%d.%m.%Y %-H:%M:%S',
            '%d.%m.%Y %#H:%M',
            '%d.%m.%Y %#H:%M:%S',
        ]
        for fmt in formats:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue

        raise ValueError(
            f"Неверный формат интервала: {value}. "
            f"Ожидается: ДД.ММ.ГГГГ ЧЧ:ММ:СС или ДД.ММ.ГГГГ ЧЧ:ММ"
        )

    def _floor_to_interval(self, dt):
        """
        Округляет время ВНИЗ до ближайшего кратного group_minutes.
        Пример (N=5): 10:23 -> 10:20; 10:24 -> 10:20; 10:25 -> 10:25
        """
        total_minutes = dt.hour * 60 + dt.minute
        floored = (total_minutes // self.group_minutes) * self.group_minutes
        new_hour = floored // 60
        new_minute = floored % 60
        return dt.replace(hour=new_hour, minute=new_minute, second=0, microsecond=0)

    def group_dataframe(self, df):
        """
        Группирует сырые данные по N-минутным окнам.

        Args:
            df (pd.DataFrame): Сырые данные с колонками 'Интервал', 'Обращения', 'AHT'

        Returns:
            pd.DataFrame: Сгруппированные данные в формате выходного файла
                          (те же колонки, что и у IntervalSplitter)
        """
        missing_cols = [col for col in RAW_REQUIRED_COLUMNS if col not in df.columns]
        if missing_cols:
            raise ValueError(f"В файле отсутствуют столбцы: {', '.join(missing_cols)}")

        df_work = df.copy()

        # 1) Парсим время и вычисляем начало окна
        df_work['_parsed'] = df_work['Интервал'].apply(self._parse_time)
        df_work['_window_start'] = df_work['_parsed'].apply(self._floor_to_interval)

        # 2) Приводим числовые колонки к числам (на случай строк)
        df_work['Обращения'] = pd.to_numeric(df_work['Обращения'], errors='coerce').fillna(0)
        df_work['AHT'] = pd.to_numeric(df_work['AHT'], errors='coerce').fillna(0)

        # 3) Группируем: Обращения — сумма, AHT — среднее
        grouped = (
            df_work
            .groupby('_window_start', as_index=False)
            .agg({
                'Обращения': 'sum',
                'AHT': 'mean'
            })
        )

        # 4) Округляем AHT по математическим правилам (round half up)
        grouped['AHT'] = grouped['AHT'].apply(
            lambda x: int(x + 0.5) if x >= 0 else -int(-x + 0.5)
        )
        grouped['Обращения'] = grouped['Обращения'].astype(int)

        # 5) Сортируем по времени
        grouped = grouped.sort_values('_window_start').reset_index(drop=True)

        # 6) Формируем строки в формате выходного файла (те же 9 колонок)
        results = []
        for _, row in grouped.iterrows():
            window_start = row['_window_start']
            calls_split = row['Обращения']
            aht_split = row['AHT']

            results.append({
                'Начало временного интервала': window_start.strftime('%d.%m.%Y %H:%M:%S'),
                'Уникальные поступившие': EMPTY_VALUES['Уникальные поступившие'],
                'Уникальные обработанные': EMPTY_VALUES['Уникальные обработанные'],
                'Уникальные пропущенные': EMPTY_VALUES['Уникальные пропущенные'],
                'Неуникальные поступившие': calls_split,
                'Неуникальные обработанные': calls_split,
                'Неуникальные потерянные': EMPTY_VALUES['Неуникальные потерянные'],
                'Среднее время разговора': aht_split,
                'Средняя длительность постобработки': EMPTY_VALUES['Средняя длительность постобработки']
            })

        # 7) Возвращаем DataFrame с колонками в правильном порядке
        return pd.DataFrame(results, columns=OUTPUT_COLUMNS)


# ==================== ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ ====================

def format_output_filename(original_name, input_interval, output_interval):
    """
    Форматирует имя выходного файла для режима дробления
    """
    if '.' in original_name:
        name_part, ext_part = original_name.rsplit('.', 1)
        return f"{name_part}_разбивка_{input_interval}_на_{output_interval}.{ext_part}"
    else:
        return f"{original_name}_разбивка_{input_interval}_на_{output_interval}.xlsx"