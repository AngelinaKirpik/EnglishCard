"""
EnglishCard - Приложение для изучения английского языка
Базовый файл-заготовка для курсовой работы
Студенту необходимо доработать этот файл в соответствии с заданием
"""

import streamlit as st
import psycopg2
import random

from settings import postgres_login, postgres_password

# ============================================================
# НАСТРОЙКА СТРАНИЦЫ
# ============================================================
st.set_page_config(
    page_title="EnglishCard - Изучение английского",
    page_icon="📚",
    layout="wide"
)


# ============================================================
# РАБОТА С БАЗОЙ ДАННЫХ (НЕОБХОДИМО РЕАЛИЗОВАТЬ)
# ============================================================

def get_db_connection():
    """
    TODO: Реализовать подключение к PostgreSQL
    Параметры подключения:
    - host: localhost
    - database: english_card
    - user: postgres
    - password: postgres
    """
    try:
        conn = psycopg2.connect(
            host='localhost',
            database='english_card',
            user=postgres_login,
            password=postgres_password
        )
        return conn
    except Exception as error:
        st.error(f"Ошибка подключения к базе данных: {error}")
        return None


def init_database():
    """
    TODO: Реализовать создание таблиц, если они не существуют
    Необходимые таблицы:
    1. users (id, username, created_at)
    2. common_words (id, russian_word, english_word, created_at)
    3. user_words (id, user_id, russian_word, english_word, created_at)
    4. learning_stats (id, user_id, word_id, word_type,
       correct_answers, total_attempts, last_reviewed)

    Также заполнить common_words начальными словами (минимум 10 слов)
    """
    conn = get_db_connection()
    if not conn:
        st.error("Нет подключения к базе данных")
        return
    try:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS users(
                    id SERIAL PRIMARY KEY,
                    username VARCHAR(50) UNIQUE NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL);
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS common_words(
                    id SERIAL PRIMARY KEY,
                    russian_word VARCHAR(50) NOT NULL,
                    english_word VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL);
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS user_words(
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    russian_word VARCHAR(50) NOT NULL,
                    english_word VARCHAR(50) NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL);
            """)

            cur.execute("""
                CREATE TABLE IF NOT EXISTS learning_stats(
                    id SERIAL PRIMARY KEY,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    word_id INTEGER NOT NULL,
                    word_type VARCHAR(20)  NOT NULL CHECK (word_type IN ('common', 'personal')),
                    correct_answers INTEGER DEFAULT 0,
                    total_attempts INTEGER DEFAULT 0,
                    last_reviewed TIMESTAMP DEFAULT CURRENT_TIMESTAMP NOT NULL);
            """)

            cur.execute("""
                SELECT COUNT(*) FROM common_words;
            """)
            if cur.fetchone()[0] == 0:
                cur.execute("""
                    INSERT INTO common_words(russian_word, english_word)
                    VALUES
                        ('Красный', 'Red'),
                        ('Синий', 'Blue'),
                        ('Зелёный', 'Green'),
                        ('Жёлтый', 'Yellow'),
                        ('Белый', 'White'),
                        ('Чёрный', 'Black'),
                        ('Розовый', 'Pink'),
                        ('Оранжевый', 'Orange'),
                        ('Фиолетовый', 'Purple'),
                        ('Коричневый', 'Brown'),
                        ('Я', 'I'),
                        ('Ты/Вы', 'You'),
                        ('Он', 'He'),
                        ('Она', 'She'),
                        ('Оно', 'It'),
                        ('Мы', 'We'),
                        ('Они', 'They')
                """)
            conn.commit()
    except Exception as error:
        conn.rollback()
        st.error(f"Ошибка инициализации БД: {error}")
    finally:
        conn.close()


def login_user(username):
    """
    TODO: Реализовать вход пользователя
    Если пользователь существует - вернуть его id
    Если нет - создать нового и вернуть его id
    """
    conn = get_db_connection()
    if not conn:
        return None
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id FROM users u
                WHERE u.username = %s;
            """, (username,))
            user = cur.fetchone()
            if user:
                return user[0]
            else:
                cur.execute("""
                    INSERT INTO users(username)
                    VALUES
                         (%s)
                    RETURNING id;
                """, (username,))
                conn.commit()
                return cur.fetchone()[0]
    finally:
        conn.close()


def get_user_words(user_id):
    """
    TODO: Получить все слова пользователя (общие + персональные)
    Возвращает список словарей: [{'id': 1, 'russian_word': 'красный',
    'english_word': 'red', 'word_type': 'common'}, ...]
    """
    conn = get_db_connection()
    if not conn:
        return []
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, russian_word, english_word, 'common' AS word_type
                FROM common_words

                UNION

                SELECT id, russian_word, english_word, 'personal' AS word_type
                FROM user_words
                WHERE user_id = %s
                ORDER BY russian_word;
                """, (user_id,))
            rows = cur.fetchall()
            words = []
            for row in rows:
                words.append({
                    'id': row[0],
                    'russian_word': row[1],
                    'english_word': row[2],
                    'word_type': row[3]
                })
            return words
    except Exception as error:
        st.error(f"Ошибка получения слов: {error}")
        return []
    finally:
        conn.close()


def add_personal_word(user_id, russian_word, english_word):
    """
    TODO: Добавить персональное слово для пользователя
    Проверить, нет ли уже такого слова
    Возвращает True/False
    """
    if not russian_word.strip() or not english_word.strip():
        st.warning('⚠️ Слово не может быть пустым!')
        return False

    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*) FROM common_words
                WHERE russian_word = %s;
            """, (russian_word,))
            if cur.fetchone()[0] > 0:
                st.warning(f" Слово {russian_word} уже есть в общем словаре!")
                return False
            cur.execute("""
                SELECT COUNT(*) FROM user_words
                WHERE user_id = %s AND russian_word = %s;
            """, (user_id, russian_word))
            if cur.fetchone()[0] > 0:
                st.warning(f"Вы уже добавили слово {russian_word}!")
                return False
            cur.execute("""
                INSERT INTO user_words(user_id, russian_word, english_word)
                VALUES
                    (%s, %s, %s)
                RETURNING id;
            """, (user_id, russian_word, english_word))

            word_id = cur.fetchone()[0]
            st.success(f"Слово '{russian_word} - {english_word}' добавлено!")

            cur.execute("""
                    INSERT INTO learning_stats(user_id, word_id, word_type,
                                               correct_answers, total_attempts)
                    VALUES
                        (%s, %s, 'personal', 0, 0);
                """, (user_id, word_id))

            conn.commit()
            return True
    except Exception as error:
        st.error(f"Ошибка добавления слова: {error}")
        return False
    finally:
        conn.close()


def delete_personal_word(user_id, word_id):
    """
    TODO: Удалить персональное слово пользователя
    Возвращает True/False
    """
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id  FROM user_words
                WHERE user_id = %s AND id = %s;
            """, (user_id, word_id))
            user_word = cur.fetchone()
            if not user_word:
                st.warning(f"Слово с ID {word_id} не найдено у этого пользователя!")
                return False
            cur.execute("""
                DELETE FROM user_words
                WHERE user_id = %s AND id = %s
                RETURNING id;
            """, (user_id, word_id))
            delete = cur.fetchone()
            if delete:
                conn.commit()
                st.success(f"Слово успешно удалено!")
                return True
            else:
                st.success(f"Не удалось удалить слово!")
                return False
    except Exception as error:
        st.error(f"Ошибка удаления слова: {error}")
        return False
    finally:
        conn.close()


def update_stats(user_id, word_id, word_type, is_correct):
    """
    TODO: Обновить статистику изучения слова
    """
    conn = get_db_connection()
    if not conn:
        return False
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id  FROM learning_stats
                WHERE user_id = %s AND word_id = %s AND word_type = %s;
            """, (user_id, word_id, word_type))
            user_stat = cur.fetchone()
            if user_stat:
                if is_correct:
                    correct_increment = 1
                else:
                    correct_increment = 0
                cur.execute("""
                    UPDATE learning_stats
                    SET
                        correct_answers = correct_answers + %s,
                        total_attempts = total_attempts + 1,
                        last_reviewed = CURRENT_TIMESTAMP
                    WHERE id = %s;
                """, (correct_increment, user_stat[0]))
            else:
                cur.execute("""
                    INSERT INTO learning_stats(user_id, word_id, word_type,
                                               correct_answers, total_attempts)
                    VALUES
                        (%s, %s, %s, %s, %s);
                """, (user_id, word_id, word_type, 1 if is_correct else 0, 1))
            conn.commit()
            return True
    except Exception as error:
        conn.rollback()
        st.error(f"Ошибка обновления статистики: {error}")
        return False
    finally:
        conn.close()


def get_statistics(user_id):
    """
    TODO: Получить статистику пользователя
    Возвращает словарь со статистикой
    """
    conn = get_db_connection()
    if not conn:
        return None
    try:
        with conn.cursor() as cur:
            words = get_user_words(user_id)
            total_words = len(words)

            cur.execute("""
                SELECT SUM(total_attempts) AS total_attempts,
                SUM(correct_answers) AS correct_answers
                FROM learning_stats
                WHERE user_id = %s;
            """, (user_id,))
            result = cur.fetchone()
            if result[0] is not None:
                total_attempts = result[0]
            else:
                total_attempts = 0

            if result[1] is not None:
                correct_answers = result[1]
            else:
                correct_answers = 0

            if total_attempts > 0:
                accuracy = (correct_answers / total_attempts) * 100
            else:
                accuracy = 0

            return {
                'total_words': total_words,
                'total_attempts': total_attempts,
                'correct_answers': correct_answers,
                'accuracy': round(accuracy, 2)
            }

    except Exception as error:
        st.error(f"Ошибка получения статистики: {error}")
        return False
    finally:
        conn.close()


# ============================================================
# ВСПОМОГАТЕЛЬНЫЕ ФУНКЦИИ
# ============================================================

def generate_options(correct_word, all_words):
    """
    TODO: Сгенерировать 4 варианта ответа для викторины
    Один вариант - правильный перевод, остальные - случайные слова из словаря
    Если слов не хватает, можно добавить слова-заглушки
    """
    all_options = []

    # Добавляем правильный вариант
    all_options.append({
        'id': correct_word['id'],
        'english_word': correct_word['english_word'],
        'russian_word': correct_word['russian_word'],
        'word_type': correct_word['word_type']
    })

    # Добавляем неправильные варианты
    wrong_words = []
    for word in all_words:
        if word['id'] != correct_word['id']:
            wrong_words.append({
                'id': word['id'],
                'english_word': word['english_word'],
                'russian_word': word['russian_word'],
                'word_type': word['word_type']
            })

    random.shuffle(wrong_words)
    wrong_options = wrong_words[:3]

    # Добавляем заглушки
    while len(wrong_options) < 3:
        wrong_options.append({
            'id': f'dummy_{len(wrong_options)}',
            'english_word': '???',
            'russian_word': '???',
            'word_type': 'dummy'
        })

    # Объединяем все варианты
    all_options.extend(wrong_options)
    random.shuffle(all_options)

    return all_options


# ============================================================
# ИНТЕРФЕЙС ПРИЛОЖЕНИЯ (НЕОБХОДИМО ДОРАБОТАТЬ)
# ============================================================

def render_sidebar():
    """
    TODO: Реализовать боковую панель с авторизацией
    - Поле для ввода имени
    - Кнопка входа
    - Приветствие после входа
    - Кнопка выхода
    """
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    if 'username' not in st.session_state:
        st.session_state.username = None

    with st.sidebar:
        st.title("📚 EnglishCard")
        st.divider()

        if st.session_state.user_id:
            st.success('Привет 👋 Давай попрактикуемся в английском языке.')
            if st.button('🚪 Выйти'):
                st.session_state.user_id = None
                st.session_state.username = None
                st.rerun()
        else:
            st.write('Войдите в аккаунт:')
            username = st.text_input('Ваше имя',
                                     placeholder='Введите имя...')

            if st.button('Войти'):
                if username.strip():
                    user_id = login_user(username.strip())
                    if user_id:
                        st.session_state.user_id = user_id
                        st.session_state.username = username.strip()
                        st.success(f'Добро пожаловать, {username}!')
                        st.rerun()
                else:
                    st.warning('Пожалуйста, введите имя!')


def render_study_tab(words):
    """
    TODO: Реализовать вкладку изучения слов
    - Отображение текущего слова на русском
    - 4 кнопки с вариантами перевода
    - Обработка правильных/неправильных ответов
    - Кнопка следующего слова
    """
    if not words:
        st.info('📚 У вас пока нет слов для изучения. '
                'Добавьте слова во вкладке "Добавить слово"!')
        return

        # Инициализация состояния
    if 'study_index' not in st.session_state:
        st.session_state.study_index = 0
    if 'study_answered' not in st.session_state:
        st.session_state.study_answered = False
    if 'current_word_id' not in st.session_state:
        st.session_state.current_word_id = None
    if 'show_result' not in st.session_state:
        st.session_state.show_result = False
    if 'result_message' not in st.session_state:
        st.session_state.result_message = ""
    if 'options_cache' not in st.session_state:
        st.session_state.options_cache = None

    if st.session_state.study_index >= len(words):
        st.success('🎉 Поздравляю! Вы изучили все слова!')
        if st.button('🔄 Начать заново'):
            st.session_state.study_index = 0
            st.session_state.study_answered = False
            st.session_state.current_word_id = None
            st.session_state.show_result = False
            st.session_state.result_message = ""
            st.session_state.options_cache = None
            st.rerun()
        return

    current_word = words[st.session_state.study_index]

    # Если слово изменилось - генерируем новые варианты и сбрасываем
    if st.session_state.current_word_id != current_word['id']:
        st.session_state.current_word_id = current_word['id']
        st.session_state.study_answered = False
        st.session_state.show_result = False
        st.session_state.result_message = ""
        # Генерируем и сохраняем варианты для этого слова
        st.session_state.options_cache = generate_options(current_word, words)

    st.progress((st.session_state.study_index + 1) / len(words))
    st.caption(f'Слово {st.session_state.study_index + 1} из {len(words)}')

    st.subheader(f'📝 Переведите слово: **{current_word["russian_word"]}**')

    # Используем закэшированные варианты
    options = st.session_state.options_cache

    col1, col2 = st.columns(2)

    for i, option in enumerate(options):
        if i < 2:
            col = col1
        else:
            col = col2

        with (col):
            if isinstance(option['id'], str) and option['id'].startswith('dummy_'):
                st.button('❓', key=f'dummy_{i}', disabled=True)
            else:
                if st.session_state.study_answered:
                    # Показываем кнопки с вариантами (без изменений)
                    st.button(
                        option['english_word'],
                        key=f'disabled_{i}',
                        disabled=True
                    )
                else:
                    if st.button(
                            option['english_word'],
                            key=f'btn_{i}_{current_word["id"]}'
                    ):
                        # Сравниваем по ID
                        is_correct = (option['id'] == current_word['id'])

                        update_stats(
                            st.session_state.user_id,
                            current_word['id'],
                            current_word['word_type'],
                            is_correct
                        )

                        st.session_state.study_answered = True
                        st.session_state.show_result = True

                        if is_correct:
                            st.session_state.result_message = "✅ Вы ответили верно!"
                        else:
                            st.session_state.result_message = (f"❌ Вы ответили неверно. "
                                                               f"Правильный ответ: **{current_word['english_word']}**")

                        st.rerun()

    if st.session_state.show_result:
        st.info(st.session_state.result_message)

        if st.button("➡️ Следующее слово"):
            st.session_state.study_index += 1
            st.session_state.study_answered = False
            st.session_state.current_word_id = None
            st.session_state.show_result = False
            st.session_state.result_message = ""
            st.session_state.options_cache = None
            st.rerun()


def render_add_word_tab():
    """
    TODO: Реализовать вкладку добавления слова
    - Поле для ввода слова на русском
    - Поле для ввода перевода
    - Кнопка добавления
    - Уведомление об успешном добавлении
    """
    st.subheader('➕ Добавить новое слово')

    russian_word = st.text_input(
        '🇷🇺 Русское слово',
        placeholder='Введите слово на русском...',
        key='add_russian'
    )
    english_word = st.text_input(
        '🇬🇧 Английский перевод',
        placeholder='Введите перевод на английском...',
        key='add_english'
    )

    if st.button('➕ Добавить слово', use_container_width=True):
        if not russian_word.strip() or not english_word.strip():
            st.warning('⚠️ Пожалуйста, заполните оба поля!')
        else:
            success = add_personal_word(
                st.session_state.user_id,
                russian_word.strip(),
                english_word.strip()
            )
            if success:
                st.rerun()

    words = get_user_words(st.session_state.user_id)
    st.divider()
    st.caption(f'📊 Всего слов в вашем словаре: **{len(words)}**')

    # Показываем список слов пользователя
    with st.expander('📖 Посмотреть все свои слова'):
        if words:
            for word in words:
                st.write(f'• {word["russian_word"]} — {word["english_word"]}'
                         f' ({word["word_type"]})')
        else:
            st.write('У вас пока нет слов')


def render_delete_word_tab():
    """
    TODO: Реализовать вкладку удаления слова
    - Выпадающий список с персональными словами пользователя
    - Кнопка удаления
    - Подтверждение удаления
    """
    st.subheader("🗑️ Удалить личное слово")

    words = get_user_words(st.session_state.user_id)

    personal_words = []
    for word in words:
        if word['word_type'] == 'personal':
            personal_words.append(word)

    if not personal_words:
        st.info('📭 У вас нет личных слов для удаления. '
                'Вы можете удалять только слова, которые добавили сами!')
        return

    word_display = []
    for word in personal_words:
        word_display.append(f'{word["russian_word"]} — {word["english_word"]}')
    selected_index = st.selectbox(
        'Выберите слово для удаления:',
        range(len(personal_words)),
        format_func=lambda i: word_display[i]
    )
    selected_word = personal_words[selected_index]

    if st.button('🗑️ Удалить слово', use_container_width=True):
        success = delete_personal_word(st.session_state.user_id,
                                       selected_word['id'])
        if success:
            st.rerun()


def render_statistics_tab():
    """
    TODO: Реализовать вкладку статистики (дополнительное требование)
    - Количество изученных слов
    - Количество попыток
    - Процент правильных ответов
    - История последних попыток
    """
    st.subheader('📊 Ваша статистика изучения')

    stats = get_statistics(st.session_state.user_id)

    if stats is None:
        st.warning('⚠️ Не удалось загрузить статистику')
        return

    if stats['total_attempts'] == 0:
        st.info('📖 Начните изучение слов, чтобы увидеть прогресс!')
        return

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric('📚 Всего слов', stats["total_words"])

    with col2:
        st.metric('📝 Всего попыток', stats["total_attempts"])

    with col3:
        st.metric('✅ Правильных ответов', stats["correct_answers"])

    with col4:
        st.metric('🎯 Точность', f'{stats["accuracy"]}%')

    st.subheader('📈 Прогресс обучения')
    st.progress(stats['accuracy'] / 100)
    st.caption(f'Точность: {stats["accuracy"]}%')

    st.divider()
    st.info(f'📊 Вы ответили правильно на {stats["correct_answers"]} из '
            f'{stats["total_attempts"]} попыток')


def render_schema():
    """
    TODO: Реализовать отображение схемы базы данных (дополнительное требование)
    """
    st.subheader('🗄️ Схема базы данных EnglishCard')

    conn = get_db_connection()
    if not conn:
        st.error('❌ Не удалось подключиться к базе данных')
        return

    try:
        with conn.cursor() as cur:
            cur.execute("""
                    SELECT table_name
                    FROM information_schema.tables
                    WHERE table_schema = 'public'
                    ORDER BY table_name;
                """)
            tables = cur.fetchall()

            if not tables:
                st.info('В базе данных пока нет таблиц')
                return

            for table in tables:
                table_name = table[0]
                st.markdown(f'### 📋 Таблица: `{table_name}`')

                cur.execute("""
                        SELECT
                            column_name,
                            data_type,
                            is_nullable,
                            column_default
                        FROM information_schema.columns
                        WHERE table_name = %s
                        ORDER BY ordinal_position;
                    """, (table_name,))
                columns = cur.fetchall()

                data = []
                for col in columns:
                    data.append({
                        'Поле': col[0],
                        'Тип': col[1],
                        'NULL': '✅' if col[2] == 'YES' else '❌',
                        'По умолчанию': col[3] or "-"
                    })

                st.dataframe(data, use_container_width=True)
                st.divider()

    except Exception as error:
        st.error(f'Ошибка получения схемы: {error}')
    finally:
        conn.close()


# ============================================================
# ГЛАВНАЯ ФУНКЦИЯ
# ============================================================

def main():
    """
    Главная функция приложения
    TODO: Реализовать основную логику:
    1. Инициализация БД
    2. Авторизация пользователя
    3. Отображение вкладок с функционалом
    4. Приветственное сообщение для неавторизованных пользователей
    """

    st.title("📚 EnglishCard - Изучай английский с удовольствием!")

    # TODO: Инициализация состояния сессии
    if 'user_id' not in st.session_state:
        st.session_state.user_id = None
    if 'username' not in st.session_state:
        st.session_state.username = None

    # TODO: Инициализация БД
    init_database()

    # TODO: Боковая панель с авторизацией
    render_sidebar()

    if st.session_state.user_id:
        words = get_user_words(st.session_state.user_id)
        # Создание вкладок
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            '📖 Изучение',
            '➕ Добавить слово',
            '🗑️ Удалить слово',
            '📊 Статистика',
            '🗄️ Схема БД'
        ])
        with tab1:
            render_study_tab(words)
        with tab2:
            render_add_word_tab()
        with tab3:
            render_delete_word_tab()
        with tab4:
            render_statistics_tab()
        with tab5:
            render_schema()
    else:
        # Приветственное сообщение
        st.info("👈 Войдите в аккаунт, чтобы начать изучение!")

        st.success("""
            ### 👋 Привет! Давай попрактикуемся в английском языке!

            Тренировки можешь проходить в удобном для себя темпе.
            У тебя есть возможность использовать тренажёр как конструктор
            и собирать свою собственную базу для обучения.

            ---

            **🛠️ Для этого воспользуйся инструментами:**

            ➕ **Добавить слово** — пополни свой словарь
            🗑️ **Удалить слово** — убери лишнее
        """)

        st.divider()
        st.caption("💡 Выбери вкладку выше, чтобы начать обучение!")


if __name__ == "__main__":
    main()
