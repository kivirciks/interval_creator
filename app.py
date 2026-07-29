# app.py - интерфейс для приложения

import streamlit as st
import pandas as pd
import io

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

    uploaded_file = st.file_uploader(
        "Загрузите Excel-файл",
        type=["xlsx", "xls"],
        key="file_uploader",
        help=UI_TEXTS["upload_help"]
    )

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

                # читаем файл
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

                st.success(
                    format_success_message(
                        "processing_done",
                        rows=len(result_df)
                    )
                )
                st.rerun()

            except Exception as e:
                st.error(format_error_message("processing_error", error=str(e)))
                st.exception(e)

    # отображаем исходные данные
    if 'df_original' in st.session_state:
        st.subheader(UI_TEXTS["original_data_title"])
        st.dataframe(
            st.session_state.df_original,
            use_container_width=True,
            height=400
        )

# -------------------- ПРАВАЯ КОЛОНКА --------------------

with col_right:
    st.subheader(UI_TEXTS["result_title"])

    # отображаем результат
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


# ==================== ОБРАБОТКА ПЕРЕКЛЮЧЕНИЯ РЕЖИМОВ ====================

# если выбран режим ZIP, показываем заглушку
if mode == UI_TEXTS["mode_zip"]:
    with col_left:
        st.warning("⚠️ Режим работы с ZIP-архивом находится в разработке")
        st.info("Функциональность будет добавлена в следующих версиях")

# ==================== ДОПОЛНИТЕЛЬНАЯ ИНФОРМАЦИЯ ====================

# футер с информацией о версии
st.markdown("---")
st.caption("WFM CC - Интервал Креатор v1.0")