# app.py - интерфейс для приложения

import streamlit as st
import pandas as pd
import io
import zipfile

# импорты из модулей
from config import (
    APP_TITLE,
    APP_LAYOUT,
    UI_TEXTS,
    AVAILABLE_INPUT_INTERVALS,
    PROCESSING_MESSAGES,
    EXPORT_SETTINGS,
    get_valid_outputs,
    format_error_message,
    format_success_message
)
from interval import IntervalSplitter, format_output_filename

# ==================== НАСТРОЙКА СТРАНИЦЫ ====================

st.set_page_config(
    page_title=APP_TITLE,
    layout=APP_LAYOUT
)

# ==================== ЗАГОЛОВОК ====================

st.title(APP_TITLE)
st.markdown("---")

# ==================== БОКОВАЯ ПАНЕЛЬ ====================

with st.sidebar:
    st.header(UI_TEXTS["settings_title"])

    # режим загрузки
    mode = st.radio(
        UI_TEXTS["mode_title"],
        [UI_TEXTS["mode_single"], UI_TEXTS["mode_zip"]],
        index=0
    )

    # выбор входного интервала
    input_interval = st.selectbox(
        UI_TEXTS["input_label"],
        AVAILABLE_INPUT_INTERVALS
    )

    # выбор выходного интервала
    output_options = get_valid_outputs(input_interval)
    output_interval = st.selectbox(
        UI_TEXTS["output_label"],
        output_options
    )

    st.markdown("---")
    st.caption(f"Входной: {input_interval} → Выходной: {output_interval}")

# ==================== ОСНОВНАЯ ОБЛАСТЬ ====================

# делим экран на две колонки
col_left, col_right = st.columns(2, gap="large")

# -------------------- ЛЕВАЯ КОЛОНКА --------------------

with col_left:
    st.subheader(UI_TEXTS["upload_title"])

    # В зависимости от режима меняем тип загрузчика
    if mode == UI_TEXTS["mode_single"]:
        uploaded_file = st.file_uploader(
            "Загрузите Excel-файл",
            type=["xlsx", "xls"],
            key="file_uploader",
            help=UI_TEXTS["upload_help"]
        )
    else:  # режим ZIP
        uploaded_file = st.file_uploader(
            "Загрузите ZIP-архив с Excel-файлами",
            type=["zip"],
            key="file_uploader",
            help="Архив должен содержать файлы .xlsx или .xls"
        )

    # Проверяем, изменился ли режим
    if 'last_mode' in st.session_state and st.session_state.last_mode != mode:
        # Очищаем все данные при смене режима
        keys_to_clear = [
            'df_original', 'df_result', 'results_zip', 'errors',
            'processed_files', 'processing_complete', 'is_zip_mode',
            'original_filename', 'input_interval', 'output_interval',
            'error_files'
        ]
        for key in keys_to_clear:
            if key in st.session_state:
                del st.session_state[key]

    # Сохраняем текущий режим
    st.session_state.last_mode = mode

    # Если файл удален - очищаем данные
    if uploaded_file is None:
        keys_to_clear = [
            'df_original', 'df_result', 'results_zip', 'errors',
            'processed_files', 'processing_complete', 'is_zip_mode',
            'original_filename', 'input_interval', 'output_interval',
            'error_files'
        ]
        for key in keys_to_clear:
            if key in st.session_state:
                del st.session_state[key]

    # кнопка запуска
    if uploaded_file is not None:
        if st.button(
                UI_TEXTS["run_button"],
                type="primary",
                use_container_width=True,
                key="run_algorithm"
        ):
            try:
                # сохраняем имя файла
                st.session_state.original_filename = uploaded_file.name

                # Обработка в зависимости от режима
                if mode == UI_TEXTS["mode_single"]:
                    # -------------------- РЕЖИМ ОДНОГО ФАЙЛА --------------------
                    with st.spinner(PROCESSING_MESSAGES["loading"]):
                        df = pd.read_excel(uploaded_file)

                    # создаем сплиттер
                    splitter = IntervalSplitter(input_interval, output_interval)

                    # обработка файла
                    with st.spinner(
                            PROCESSING_MESSAGES["processing"].format(
                                input=input_interval,
                                output=output_interval
                            )
                    ):
                        result_df = splitter.split_dataframe(df)

                    # сохраняем в session_state
                    st.session_state.df_original = df
                    st.session_state.df_result = result_df
                    st.session_state.input_interval = input_interval
                    st.session_state.output_interval = output_interval
                    st.session_state.processing_complete = True
                    st.session_state.is_zip_mode = False
                    st.session_state.error_files = None

                    st.success(
                        format_success_message(
                            "processing_done",
                            rows=len(result_df)
                        )
                    )
                    st.rerun()

                else:  # РЕЖИМ ZIP-АРХИВА
                    # читаем zip-архив
                    with st.spinner("📂 Распаковка архива..."):
                        zip_bytes = io.BytesIO(uploaded_file.read())
                        errors = []
                        error_files = []
                        results = []
                        processed_files = []

                        with zipfile.ZipFile(zip_bytes, 'r') as zip_ref:
                            # получаем список файлов в архиве
                            file_list = [f for f in zip_ref.namelist()
                                         if f.endswith(('.xlsx', '.xls')) and not f.startswith('__MACOSX')]

                            if not file_list:
                                st.error("❌ В архиве не найдено Excel-файлов (.xlsx или .xls)")
                                st.stop()

                            # создаем прогресс-бар
                            progress_bar = st.progress(0)
                            status_text = st.empty()

                            # обрабатываем каждый файл
                            for idx, file_name in enumerate(file_list):
                                try:
                                    status_text.text(f"🔄 Обработка: {file_name}")

                                    # читаем Excel из архива
                                    with zip_ref.open(file_name) as f:
                                        df = pd.read_excel(f)

                                    # создаем сплиттер
                                    splitter = IntervalSplitter(input_interval, output_interval)

                                    # обрабатываем файл
                                    result_df = splitter.split_dataframe(df)

                                    # сохраняем результат
                                    results.append({
                                        'name': file_name,
                                        'df': result_df
                                    })
                                    processed_files.append(file_name)

                                except Exception as e:
                                    # запоминаем ошибку для этого файла
                                    error_msg = str(e)
                                    errors.append(f"❌ {file_name}: {error_msg}")
                                    error_files.append({
                                        'name': file_name,
                                        'error': error_msg
                                    })

                                # обновляем прогресс
                                progress_bar.progress((idx + 1) / len(file_list))

                            status_text.text("✅ Обработка завершена")

                    # Проверяем, были ли обработаны файлы
                    if not results:
                        st.error("❌ Не удалось обработать ни один файл в архиве")
                        # показываем ошибки
                        for err in errors:
                            st.error(err)
                        st.stop()

                    # Сохраняем результаты в session_state
                    st.session_state.df_original = None
                    st.session_state.results_zip = results
                    st.session_state.errors = errors
                    st.session_state.error_files = error_files
                    st.session_state.processed_files = processed_files
                    st.session_state.input_interval = input_interval
                    st.session_state.output_interval = output_interval
                    st.session_state.processing_complete = True
                    st.session_state.is_zip_mode = True
                    st.session_state.original_filename = uploaded_file.name

                    # Показываем успешное сообщение
                    success_msg = f"✅ Готово! Обработано {len(results)} файлов"
                    if error_files:
                        success_msg += f", {len(error_files)} с ошибками"
                    st.success(success_msg)

                    st.rerun()

            except Exception as e:
                error_msg = str(e)
                # если ошибка о отсутствующих колонках - показываем красивое сообщение
                if "отсутствуют столбцы" in error_msg:
                    st.error(error_msg)
                else:
                    st.error(format_error_message("processing_error", error=str(e)))
                    st.exception(e)

    # отображаем исходные данные (только для режима одного файла)
    if 'df_original' in st.session_state and st.session_state.df_original is not None:
        st.subheader(UI_TEXTS["original_data_title"])
        st.dataframe(
            st.session_state.df_original,
            use_container_width=True,
            height=400
        )

# -------------------- ПРАВАЯ КОЛОНКА --------------------

with col_right:
    st.subheader("📈 Результат дробления")

    # отображаем результат только если он есть и обработка завершена
    if 'processing_complete' in st.session_state:

        # Режим одного файла
        if not st.session_state.get('is_zip_mode', False):
            if 'df_result' in st.session_state:
                st.dataframe(
                    st.session_state.df_result,
                    use_container_width=True,
                    height=400
                )

                # формируем имя файла для скачивания
                if 'original_filename' in st.session_state:
                    new_filename = format_output_filename(
                        st.session_state.original_filename,
                        st.session_state.input_interval,
                        st.session_state.output_interval
                    )
                else:
                    new_filename = f"разбивка_{st.session_state.input_interval}_на_{st.session_state.output_interval}.xlsx"

                # подготавливаем файл для скачивания
                output = io.BytesIO()
                with pd.ExcelWriter(
                        output,
                        engine=EXPORT_SETTINGS["default_engine"]
                ) as writer:
                    st.session_state.df_result.to_excel(
                        writer,
                        index=False
                    )
                output.seek(0)

                # кнопка скачивания
                st.download_button(
                    label=UI_TEXTS["download_button"],
                    data=output,
                    file_name=new_filename,
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                    key="download_button",
                    type="primary"
                )
            else:
                st.info(UI_TEXTS["no_data_message"])

        # Режим ZIP-архива
        else:
            if 'results_zip' in st.session_state and st.session_state.results_zip:
                # Создаем ZIP-архив с результатами
                zip_output = io.BytesIO()
                with zipfile.ZipFile(zip_output, 'w', zipfile.ZIP_DEFLATED) as zip_result:
                    for result in st.session_state.results_zip:
                        # создаем временный BytesIO для Excel
                        excel_output = io.BytesIO()
                        with pd.ExcelWriter(
                                excel_output,
                                engine=EXPORT_SETTINGS["default_engine"]
                        ) as writer:
                            result['df'].to_excel(writer, index=False)
                        excel_output.seek(0)

                        # добавляем файл в архив (сохраняем исходное имя)
                        zip_result.writestr(result['name'], excel_output.getvalue())

                zip_output.seek(0)

                # формируем имя для скачивания
                if 'original_filename' in st.session_state:
                    base_name = st.session_state.original_filename.replace('.zip', '')
                    zip_filename = f"{base_name}_разбивка_{st.session_state.input_interval}_на_{st.session_state.output_interval}.zip"
                else:
                    zip_filename = f"разбивка_{st.session_state.input_interval}_на_{st.session_state.output_interval}.zip"

                # кнопка скачивания архива
                st.download_button(
                    label="📥 Скачать все результаты (ZIP)",
                    data=zip_output,
                    file_name=zip_filename,
                    mime="application/zip",
                    use_container_width=True,
                    key="download_button_zip",
                    type="primary"
                )

                # Показываем список обработанных файлов
                if 'processed_files' in st.session_state and st.session_state.processed_files:
                    with st.expander("📋 Обработанные файлы", expanded=True):
                        for file in st.session_state.processed_files:
                            st.write(f"✅ {file}")

                # Показываем файлы с ошибками, если есть
                if 'error_files' in st.session_state and st.session_state.error_files:
                    with st.expander("⚠️ Файлы с ошибками", expanded=True):
                        for error_file in st.session_state.error_files:
                            st.error(f"❌ {error_file['name']}: {error_file['error']}")
            else:
                st.info(UI_TEXTS["no_data_message"])

# ==================== ДОПОЛНИТЕЛЬНАЯ ИНФОРМАЦИЯ ====================

# футер с информацией о версии
st.markdown("---")
st.caption("WFM CC - Интервал Креатор v1.1")