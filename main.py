# -*- coding: utf-8 -*-
"""Стройка и ремонт — калькуляторы (Kivy, APK).
Версия 10 (чёрный ящик): ранний лог ступеней запуска + показ лога прошлого падения. Если приложение
падает даже до главного экрана (сбой импорта или до окна), ошибка показывается
на отдельном экране; если и это невозможно — отправляется через системное меню
«Поделиться» или сохраняется в Download/repaircalc_crash.txt.
Пришли текст ошибки Алисе.
Версия 11 (подготовка к RuStore): всё то же, плюс экран «Политика»
с политикой конфиденциальности внутри приложения и номер версии
на главном экране.
Версия 11.1 (диагностика): тосты-маячки на каждом этапе запуска —
по последнему тосту видно, на каком этапе остановился запуск.
Версия 11.2 (фикс высоты результата): автоподбор высоты результата
расчёта исправлен — в высоту передаётся только число.
Версия 11.3 (читаемость): цвет текста меню-выбора следует теме —
никакого белого на светлом; фон полей ввода тоже берётся из темы;
карточки на главном выше — пояснения больше не обрезаются;
политика дополнена разделом о рекламе (редакция 2).
Версия 14 (v1.4.0): результат расчёта — построчными карточками (тап копирует
строку), сопутствующие материалы с конкретными числами, советы под результатом,
крупная кнопка «Рассчитать» и ровный ряд «Сбросить / Отправить», место под
рекламный баннер сверху, диагностика отправки. Перенос длинных строк исправлен.
Версия 13 (v1.3.0): нижняя навигация «Калькуляторы / Недавние / Политика»,
экран «Недавние» с последними калькуляторами, блок «Как считалось?»
с формулой, сопутствующими материалами и рекомендованным запасом;
объёмное нажатие кнопок, каскад карточек, плавные переходы экранов,
пульсация результата; экран о прошлом запуске — только при настоящем краше."""

import os
import sys
import time
import traceback

APP_VERSION = "1.4.0"

DEBUG_TB = None

# ===== ЧЁРНЫЙ ЯЩИК: ранний лог каждой ступени запуска =====
RUNLOG_PATH = None
OLD_RUNLOG = None


def _pick_log_path():
    global RUNLOG_PATH
    p = os.environ.get("ANDROID_PRIVATE") or os.environ.get("ANDROID_APP_PATH")
    if not p:
        p = os.environ.get("HOME") or "/data/data/org.ded190.repaircalc/files"
    RUNLOG_PATH = os.path.join(p, "repaircalc_runlog.txt")


def _runlog(msg):
    try:
        global RUNLOG_PATH
        if RUNLOG_PATH is None:
            _pick_log_path()
        try:
            if os.path.exists(RUNLOG_PATH) and os.path.getsize(RUNLOG_PATH) > 200000:
                os.remove(RUNLOG_PATH)
        except Exception:
            pass
        with open(RUNLOG_PATH, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


def _read_runlog():
    try:
        with open(RUNLOG_PATH, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return "(лог недоступен)"


_pick_log_path()
try:
    with open(RUNLOG_PATH, "r", encoding="utf-8") as f:
        prev = f.read()
    OLD_RUNLOG = prev[-8000:] if prev.strip() and "КРАШ" in prev and "RUN OK" not in prev else None

except Exception:
    OLD_RUNLOG = None
try:
    with open(RUNLOG_PATH, "w", encoding="utf-8") as f:
        f.write("=== НОВЫЙ ЗАПУСК " + time.strftime("%d.%m.%Y %H:%M:%S") + " ===\n")
except Exception:
    pass


def _crash_toast(msg):
    try:
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Toast = autoclass("android.widget.Toast")
        Toast.makeText(PythonActivity.mActivity, msg, Toast.LENGTH_LONG).show()
        return True
    except Exception:
        return False


def _crash_share(tb):
    try:
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        intent = Intent()
        intent.setAction(Intent.ACTION_SEND)
        intent.setType("text/plain")
        intent.putExtra(Intent.EXTRA_TEXT, "ОШИБКА ЗАПУСКА «СТРОЙКА И РЕМОНТ»:\n\n" + tb)
        PythonActivity.mActivity.startActivity(
            Intent.createChooser(intent, "Отправить ошибку Алисе"))
        return True
    except Exception:
        return False


def _crash_screen(tb):
    try:
        from kivy.app import App
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.scrollview import ScrollView
        from kivy.uix.label import Label
        from kivy.metrics import dp

        class CrashApp(App):
            title = "Ошибка запуска (диагностика)"

            def build(self):
                root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
                head = Label(text="Ошибка запуска — сделай скриншот и пришли Алисе",
                             font_size="14sp", bold=True,
                             color=(0.78, 0.27, 0.21, 1),
                             size_hint_y=None, height=dp(44),
                             halign="center", valign="middle")
                head.bind(size=lambda inst, s: setattr(inst, "text_size", s))
                root.add_widget(head)
                scroll = ScrollView(do_scroll_x=False)
                lbl = Label(text=tb, font_size="11sp", color=(0.1, 0.1, 0.1, 1),
                            halign="left", valign="top", size_hint_y=None)
                lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
                lbl.bind(texture_size=lbl.setter("size"))
                scroll.add_widget(lbl)
                root.add_widget(scroll)
                return root

        CrashApp().run()
        return True
    except Exception:
        return False


def _crash_file(tb):
    try:
        with open("/sdcard/Download/repaircalc_crash.txt", "w", encoding="utf-8") as f:
            f.write(tb)
        return True
    except Exception:
        return False


# ===== ДИАГНОСТИКА (v11.1): тосты-маячки =====
_DIAG = {"stage": "СТАРТ", "done": False}


def _diag(msg):
    """Пишет в журнал и показывает тост: последний тост = текущий этап запуска."""
    _DIAG["stage"] = msg
    _runlog(msg)
    try:
        from jnius import autoclass
        Toast = autoclass("android.widget.Toast")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Toast.makeText(PythonActivity.mActivity, "СиР: " + msg, Toast.LENGTH_SHORT).show()
    except Exception:
        pass


def _diag_watchdog():
    """Каждые 4 секунды напоминает, на каком этапе запуск. Гаснет после СТАДИИ 6."""
    try:
        from jnius import autoclass
        Looper = autoclass("android.os.Looper")
        Handler = autoclass("android.os.Handler")
        Toast = autoclass("android.widget.Toast")
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Looper.prepare()
        handler = Handler(Looper.myLooper())

        def tick():
            if _DIAG["done"]:
                return
            try:
                Toast.makeText(PythonActivity.mActivity,
                               "СиР ждёт: " + _DIAG["stage"], Toast.LENGTH_SHORT).show()
            except Exception:
                pass
            handler.postDelayed(tick, 4000)

        handler.postDelayed(tick, 6000)
        Looper.loop()
    except Exception:
        pass


try:
    import threading as _threading
    _threading.Thread(target=_diag_watchdog, daemon=True).start()
except Exception:
    pass

_diag("СТАРТ: модуль загружен")

try:
    # -*- coding: utf-8 -*-
    if OLD_RUNLOG:
        _diag("СТАДИЯ 0: есть лог прошлого падения")
        tb_old = ("Прошлый запуск упал до главного экрана. Вот его лог ступеней:\n"
                  "=== ЛОГ ПРОШЛОГО ЗАПУСКА ===\n" + OLD_RUNLOG
                  + "\n(Следующий запуск приложения будет обычным.)")
        if not _crash_screen(tb_old):
            _crash_share(tb_old)
        _runlog("RUN OK (лог прошлого запуска показан)")
        sys.exit(0)
    """Стройка и ремонт — калькуляторы (Kivy, APK).
    Версия 8: 13 калькуляторов + эргономика + починенная отправка + выбор темы
    (Синяя, Оранжевая, Зелёная, Фиолетовая, Тёмная) на главном экране; выбор запоминается.
    числовая клавиатура, кнопки закреплены внизу, результат в общей прокрутке,
    кнопка «Сбросить», системная «Назад» возвращает на главный экран,
    клавиатура закрывается тапом мимо поля."""

    import json
    import os

    from kivy.app import App
    from kivy.uix.screenmanager import ScreenManager, Screen, SlideTransition
    from kivy.animation import Animation
    from kivy.clock import Clock
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.gridlayout import GridLayout
    from kivy.uix.scrollview import ScrollView
    from kivy.uix.label import Label
    from kivy.uix.textinput import TextInput
    from kivy.uix.spinner import Spinner
    from kivy.uix.button import Button
    from kivy.metrics import dp
    from kivy.graphics import Color, RoundedRectangle

    _diag("СТАДИЯ 1: импорты kivy пройдены")

    GOOD = (0.16, 0.55, 0.32, 1)
    DANGER = (0.78, 0.27, 0.21, 1)

    # --- темы оформления ---
    THEMES = {
        "Синяя": dict(
            accent=(0.10, 0.46, 0.82, 1), accent_dark=(0.05, 0.33, 0.62, 1),
            accent_soft=(0.89, 0.94, 0.99, 1),
            soft=[(0.90, 0.94, 0.99, 1), (0.90, 0.97, 0.92, 1), (0.93, 0.92, 0.99, 1),
                  (0.99, 0.96, 0.88, 1), (0.88, 0.96, 0.97, 1), (0.93, 0.95, 0.97, 1)],
            text=(0.11, 0.14, 0.19, 1), muted=(0.42, 0.45, 0.5, 1),
            card=(1, 1, 1, 1), grey=(0.90, 0.91, 0.93, 1), bg=(0.96, 0.95, 0.94, 1),
        ),
        "Оранжевая": dict(
            accent=(0.88, 0.48, 0.22, 1), accent_dark=(0.72, 0.38, 0.16, 1),
            accent_soft=(0.99, 0.93, 0.89, 1),
            soft=[(0.99, 0.93, 0.89, 1), (0.93, 0.97, 0.94, 1), (0.93, 0.95, 0.99, 1),
                  (0.99, 0.96, 0.93, 1), (0.96, 0.94, 0.99, 1), (0.98, 0.97, 0.91, 1)],
            text=(0.11, 0.14, 0.19, 1), muted=(0.42, 0.45, 0.5, 1),
            card=(1, 1, 1, 1), grey=(0.90, 0.91, 0.93, 1), bg=(0.97, 0.95, 0.93, 1),
        ),
        "Зелёная": dict(
            accent=(0.18, 0.49, 0.20, 1), accent_dark=(0.10, 0.35, 0.13, 1),
            accent_soft=(0.91, 0.96, 0.91, 1),
            soft=[(0.91, 0.96, 0.91, 1), (0.90, 0.94, 0.99, 1), (0.93, 0.92, 0.99, 1),
                  (0.99, 0.96, 0.88, 1), (0.88, 0.96, 0.97, 1), (0.93, 0.97, 0.93, 1)],
            text=(0.11, 0.14, 0.19, 1), muted=(0.42, 0.45, 0.5, 1),
            card=(1, 1, 1, 1), grey=(0.90, 0.91, 0.93, 1), bg=(0.95, 0.97, 0.94, 1),
        ),
        "Фиолетовая": dict(
            accent=(0.42, 0.11, 0.60, 1), accent_dark=(0.29, 0.08, 0.55, 1),
            accent_soft=(0.95, 0.90, 0.96, 1),
            soft=[(0.95, 0.90, 0.96, 1), (0.93, 0.92, 0.99, 1), (0.90, 0.94, 0.99, 1),
                  (0.99, 0.93, 0.89, 1), (0.88, 0.96, 0.97, 1), (0.96, 0.94, 0.99, 1)],
            text=(0.11, 0.14, 0.19, 1), muted=(0.42, 0.45, 0.5, 1),
            card=(1, 1, 1, 1), grey=(0.90, 0.91, 0.93, 1), bg=(0.96, 0.95, 0.97, 1),
        ),
        "Тёмная": dict(
            accent=(0.39, 0.71, 0.96, 1), accent_dark=(0.55, 0.78, 0.97, 1),
            accent_soft=(0.17, 0.21, 0.27, 1),
            soft=[(0.17, 0.21, 0.28, 1), (0.16, 0.23, 0.24, 1), (0.20, 0.18, 0.26, 1),
                  (0.24, 0.22, 0.18, 1), (0.16, 0.22, 0.26, 1), (0.20, 0.22, 0.25, 1)],
            text=(0.92, 0.93, 0.95, 1), muted=(0.66, 0.70, 0.75, 1),
            card=(0.14, 0.17, 0.22, 1), grey=(0.26, 0.29, 0.34, 1), bg=(0.09, 0.11, 0.14, 1),
        ),
    }
    DEFAULT_THEME = "Синяя"
    THEME = dict(THEMES[DEFAULT_THEME])

    PRIVACY_TEXT = "Политика конфиденциальности\nприложения «Стройка и ремонт»\n(org.ded190.repaircalc)\n\nРедакция 2 от 6 декабря 2026 года\n\n1. Кто обрабатывает данные\nПриложение разработано частным разработчиком (страница: github.com/Ded190). Разработчик не является оператором персональных данных и не обрабатывает персональные данные пользователей.\n\n2. Какие данные собирает приложение\nПриложение не требует регистрации и не собирает персональные данные: имя, телефон, адрес электронной почты и другие сведения о вас не запрашиваются.\n\nПриложение не запрашивает доступ к камере, микрофону, контактам, геолокации и другим личным данным устройства.\n\nПриложение не содержит систем аналитики и трекеров и не отправляет данные на какие-либо серверы разработчика.\n\n3. Реклама\nПриложение показывает рекламу через рекламную сеть Яндекса (РСЯ). Для показа рекламы рекламная сеть может обрабатывать рекламный идентификатор устройства и сведения о показах и взаимодействии с рекламой. Порядок обработки описан в Политике конфиденциальности Яндекса (yandex.ru/legal/confidential, сервис «Яндекс Реклама»); данные направляются ООО «ЯНДЕКС» и его рекламным партнёрам. Персонализированную рекламу можно ограничить в настройках Android (Настройки → Google → Реклама) — реклама при этом не исчезнет, а станет менее релевантной.\n\n4. Что хранится на вашем устройстве\n— настройки (выбранная тема) и введённые числа калькуляторов: сохраняются только в памяти вашего устройства, в файле repaircalc.json;\n— технический журнал запуска (repaircalc_runlog.txt) и, если приложение завершилось с ошибкой, файл с текстом ошибки (repaircalc_crash.txt в папке «Загрузки»). Эти файлы нужны только для поиска ошибок и никуда не передаются автоматически. Вы можете удалить их в любой момент.\n\n5. Кнопка «Отправить»\nОткрывает системное меню отправки результата расчёта — почта, мессенджер и другие приложения по вашему выбору. Данные передаются только тем сервисам, которые вы выбрали сами.\n\n6. Магазин приложений\nЕсли приложение установлено из RuStore, установку и обновление обрабатывает сам магазин; приложение не получает от него данных о вас.\n\n7. Изменения политики\nАктуальная редакция доступна в приложении (кнопка «Политика») и на странице: https://ded190.github.io/repair-apk/privacy.html\n\n8. Связь с разработчиком\nСтраница разработчика: github.com/Ded190. Вопросы и замечания можно оставить отзывом в RuStore — разработчик их увидит.\n"


    _diag("СТАДИЯ 2: текст политики готов")

    def apply_theme(name):
        """Переключает активную палитру (всё пересобирается сразу)."""
        THEME.clear()
        THEME.update(THEMES.get(name, THEMES[DEFAULT_THEME]))

    SECTIONS = [
        ("📐 Сначала измерьте", [
            ("areas", "📐", "Площади", "пол, стены, объём"),
        ]),
        ("📌 Стены", [
            ("plaster", "🖌", "Штукатурка", "стены и мешки"),
            ("wallpaper", "🖼", "Обои", "полосы и рулоны"),
            ("paint", "🎨", "Краска", "литры и банки"),
            ("gkl", "🔲", "Гипсокартон", "листы и профиль"),
            ("bricks", "🧱", "Кирпич и блоки", "штуки и раствор"),
        ]),
        ("▦ Полы", [
            ("screed", "🔨", "Стяжка", "смесь и мешки"),
            ("laminate", "🌲", "Ламинат", "доски и упаковки"),
            ("tile", "🔷", "Плитка", "коробки, клей, затирка"),
            ("plinth", "📏", "Плинтус", "планки и углы"),
        ]),
        ("⚙ Дом и комфорт", [
            ("concrete", "🏗", "Бетон", "цемент, песок, щебень"),
            ("insulation", "❄", "Утеплитель", "плиты и упаковки"),
            ("heat", "🔥", "Отопление", "кВт и секции"),
        ]),
    ]

    ALL_TILES = [t for _title, items in SECTIONS for t in items]
    N_CALCS = len(ALL_TILES)

    _diag("СТАДИЯ 3: 13 калькуляторов готовы")


    def fmt(x, d=2):
        return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


    def ceil_up(x):
        n = int(x)
        return n if abs(x - n) < 1e-9 else n + 1


    def parse_float(s):
        s = (s or "").strip().replace(",", ".").replace(" ", "")
        if not s:
            return None
        try:
            r = float(s)
        except ValueError:
            raise ValueError("Проверьте числа: где-то пусто или не число.")
        if r != r or r in (float("inf"), float("-inf")):
            raise ValueError("Проверьте числа: одно из чисел слишком большое.")
        return r


    def num(v, default=None):
        """Число с запасным значением: если поле пусто — default."""
        return default if v is None else v
    def float_filter(text, from_clipboard):
        """Пропускает цифры, точку, запятую и минус; вставку из буфера чистит."""
        return "".join(ch for ch in text if ch in "0123456789.,-+")

    
    # ---------- расчёты ----------

    def c_areas(v):
        w, l, h = v["w"], v["l"], v["h"]
        floor = w * l
        perim = 2 * (w + l)
        walls = perim * h
        opening = 0
        if v.get("doors"):
            opening += v["doors"] * (v["door_w"] or 0) * (v["door_h"] or 0)
        if v.get("wins"):
            opening += v["wins"] * (v["win_w"] or 0) * (v["win_h"] or 0)
        walls_net = max(0, walls - opening)
        items = [
            ("Пол", fmt(floor) + " м²"),
            ("Потолок", fmt(floor) + " м²"),
            ("Периметр", fmt(perim) + " м"),
            ("Стены целиком", fmt(walls) + " м²"),
            ("Стены без проёмов", fmt(walls_net) + " м²"),
            ("Объём комнаты", fmt(floor * h) + " м³"),
        ]
        notes = ("Стены без проёмов — под обои и краску.\n"
                 "Для пола и стен дальше есть свои калькуляторы.")
        return items, notes


    def c_screed(v):
        rates = {"ЦПС (цементно-песчаная)": 1.8, "Наливной пол": 1.5, "Керамзитобетон": 1.2}
        kind = v["type"]
        rate = v["custom"] if kind == "Своя цифра" else rates[kind]
        if not rate:
            raise ValueError("Выберите смесь или впишите свой расход.")
        kg = v["area"] * v["thick"] * rate
        bag = num(v["bag"], 40)
        if bag <= 0:
            raise ValueError("Вес мешка должен быть больше нуля.")
        items = [
            ("Смесь", fmt(kg, 0) + " кг"),
            ("Мешки по " + fmt(bag, 0) + " кг", str(ceil_up(kg / bag)) + " шт"),
            ("Объём слоя", fmt(v["area"] * v["thick"] / 1000) + " м³"),
            ("Грунтовка под стяжку", fmt(v["area"] * 0.15, 1) + " л"),
        ]
        notes = ("Мин. слой: ЦПС от 30 мм; наливной пол — по инструкции на мешке.\n"
                 "Демпферная лента — по периметру комнаты.")
        return items, notes


    def c_plaster(v):
        rates = {"Гипсовая (Ротбанд и т.п.)": 0.9, "Цементная": 1.7, "Шпаклёвка финишная": 1.2}
        kind = v["type"]
        rate = v["custom"] if kind == "Своя цифра" else rates[kind]
        if not rate:
            raise ValueError("Выберите смесь или впишите свой расход.")
        kg = v["area"] * v["thick"] * rate
        bag = num(v["bag"], 30)
        if bag <= 0:
            raise ValueError("Вес мешка должен быть больше нуля.")
        items = [
            ("Смесь", fmt(kg, 0) + " кг"),
            ("Мешки по " + fmt(bag, 0) + " кг", str(ceil_up(kg / bag)) + " шт"),
            ("Грунтовка", fmt(v["area"] * 0.15, 1) + " л"),
            ("Ещё на +1 мм слоя", fmt(v["area"] * rate, 0) + " кг"),
        ]
        notes = ("Кривые стены: добавьте ещё 10–15% сверху.\n"
                 "Маяки — примерно 1 шт на каждые 3 м² стены.")
        return items, notes


    def c_paint(v):
        rate = num(v["rate"], 0.12)
        coats = num(v["coats"], 2)
        liters = v["area"] * coats * rate
        can = num(v["can"], 2.5)
        if can <= 0:
            raise ValueError("Объём банки должен быть больше нуля.")
        items = [
            ("Краска", fmt(liters) + " л"),
            ("Банки по " + fmt(can, 1) + " л", str(ceil_up(liters / can)) + " шт"),
            ("На один слой", fmt(v["area"] * rate) + " л"),
            ("Грунтовка", fmt(v["area"] * 0.1, 1) + " л"),
        ]
        notes = ("Обычный расход водоэмульсионки — 0,1–0,15 л/м² на слой.\n"
                 "Совет: валик 18–25 см, кисть для углов, малярный скотч.")
        return items, notes


    def c_wallpaper(v):
        perim = v["perim"]
        h = num(v["height"], 2.7)
        rw = num(v["rw"], 0.53)
        rl = num(v["rl"], 10.05)
        margin = num(v["margin"], 10) / 100
        strip_len = h + margin
        strips = ceil_up(perim / rw)
        per_roll = int(rl // strip_len)
        if per_roll <= 0:
            raise ValueError("Рулон короче одной полосы — нужен более длинный рулон.")
        rolls = ceil_up(strips / per_roll)
        items = [
            ("Рулонов", str(rolls) + " шт"),
            ("Полос на комнату", str(strips) + " шт по " + fmt(strip_len, 1) + " м"),
            ("Полос из рулона", str(per_roll) + " шт"),
            ("Всего полотна", fmt(strips * strip_len) + " м"),
            ("Клей для обоев", str(ceil_up(rolls / 5)) + " пачк. (250 г на 5 рулонов)"),
        ]
        notes = ("Проёмы не вычитаем: остаток уходит на откосы и подгонку.\n"
                 "Совет: обойный нож, валик для швов, уровень.")
        return items, notes


    def c_heat(v):
        area = v["area"]
        h = num(v["height"], 2.7)
        coef = {"Хорошее": 0.85, "Среднее": 1.0, "Слабое": 1.25}[v["insul"]]
        watts = area * 100 * (h / 2.7) * coef
        section = num(v["section"], 170)
        if section <= 0:
            raise ValueError("Мощность секции должна быть больше нуля.")
        items = [
            ("Мощность", fmt(watts, 0) + " Вт (" + fmt(watts / 1000, 1) + " кВт)"),
            ("Секции по " + fmt(section, 0) + " Вт", str(ceil_up(watts / section)) + " шт"),
            ("Вт на каждый м²", fmt(watts / area, 0) + " Вт"),
        ]
        notes = ("База — 100 Вт/м² при потолке 2,7 м.\n"
                 "Угловые комнаты — берите ближе к максимуму.\n"
                 "Краны Маевского, терморегуляторы и фитинги — по числу радиаторов.")
        return items, notes


    def c_concrete(v):
        grades = {
            "М200 (дорожки, отмостка)": (265, 860, 1050, 180, "1 : 2,8 : 4,8"),
            "М250 (фундамент, столбы)": (320, 800, 1050, 175, "1 : 2,5 : 4,3"),
            "М300 (плита, перекрытие)": (380, 730, 1080, 170, "1 : 1,9 : 2,8"),
        }
        cem_r, sand_r, grav_r, water_r, prop = grades[v["grade"]]
        bag = num(v["bag"], 50)
        if bag <= 0:
            raise ValueError("Вес мешка должен быть больше нуля.")
        vol = v["w"] * v["l"] * v["thick"] / 100
        vol_res = vol * 1.1
        cem = vol_res * cem_r
        items = [
            ("Цемент", fmt(cem, 0) + " кг — " + str(ceil_up(cem / bag)) + " мешк. по "
             + fmt(bag, 0) + " кг"),
            ("Песок", fmt(vol_res * sand_r, 0) + " кг (" + fmt(vol_res * sand_r / 1500, 2) + " м³)"),
            ("Щебень", fmt(vol_res * grav_r, 0) + " кг"),
            ("Вода", fmt(vol_res * water_r, 0) + " л"),
            ("Бетона с запасом 10%", fmt(vol_res, 2) + " м³"),
            ("Армосетка", fmt(v["w"] * v["l"], 1) + " м²"),
        ]
        notes = ("Пропорция по массе цемент : песок : щебень ≈ " + prop + ".\n"
                 "Совет: опалубка из досок, плёнка на дно.")
        return items, notes


    def c_tile(v):
        area = v["area"]
        tw, th = v["tw"], v["th"]
        piece = tw * th / 10000
        if piece <= 0:
            raise ValueError("Размер плитки должен быть больше нуля.")
        reserve = num(v["reserve"], 10)
        box = num(v["box"], 11)
        if box <= 0:
            raise ValueError("Плиток в коробке должно быть больше нуля.")
        area_r = area * (1 + reserve / 100)
        pieces = ceil_up(area_r / piece)
        boxes = ceil_up(pieces / box)
        glue_kg = area_r * num(v["glue"], 5)
        bag = num(v["bag"], 25)
        if bag <= 0:
            raise ValueError("Вес мешка клея должен быть больше нуля.")
        bags = ceil_up(glue_kg / bag)
        w_m, h_m = tw / 100.0, th / 100.0
        joint = num(v["joint"], 3) / 1000.0
        depth = num(v["depth"], 8) / 1000.0
        grout_m2 = (w_m + h_m) / (w_m * h_m) * joint * depth * 1600
        grout_kg = area_r * grout_m2
        items = [
            ("Плитка", fmt(area_r) + " м² (с запасом)"),
            ("Штук по " + fmt(tw, 0) + "×" + fmt(th, 0) + " см", str(pieces) + " шт"),
            ("Коробки по " + fmt(box, 0) + " шт", str(boxes) + " шт"),
            ("Клей", fmt(glue_kg, 0) + " кг — " + str(bags) + " мешк. по " + fmt(bag, 0) + " кг"),
            ("Затирка", fmt(grout_kg, 1) + " кг"),
            ("Крестики для швов", "≈" + str(ceil_up(area_r * 50)) + " шт (50 на м²)"),
        ]
        notes = ("Запас 10% при обычной укладке, до 15% по диагонали.\n"
                 "Совет: грунтовка под плитку, герметик для углов.")
        return items, notes


    def c_laminate(v):
        w, l = v["w"], v["l"]
        area = w * l
        pw, pl = num(v["pw"], 128), num(v["pl"], 19)
        piece = pw * pl / 10000.0
        if piece <= 0:
            raise ValueError("Размер доски должен быть больше нуля.")
        reserve = num(v["reserve"], 7)
        pack = num(v["pack"], 8)
        if pack <= 0:
            raise ValueError("Досок в упаковке должно быть больше нуля.")
        area_r = area * (1 + reserve / 100)
        pieces = ceil_up(area_r / piece)
        packs = ceil_up(pieces / pack)
        pod = num(v["pod"], 15)
        if pod <= 0:
            raise ValueError("Площадь подложки в рулоне должна быть больше нуля.")
        items = [
            ("Площадь", fmt(area) + " м² (с запасом " + fmt(area_r) + " м²)"),
            ("Досок", str(pieces) + " шт"),
            ("Упаковок по " + fmt(pack, 0) + " шт", str(packs) + " шт"),
            ("Подложка", str(ceil_up(area_r / pod)) + " рулон(ов)"),
            ("Плинтус по периметру", fmt(2 * (w + l), 1) + " м"),
        ]
        notes = ("Кладите вдоль света из окна.\n"
                 "Запас 7% вдоль, до 10–15% по диагонали; клинья для зазора у стен.\n"
                 "Плинтус и подложка — есть свои калькуляторы.")
        return items, notes


    def c_gkl(v):
        area = v["area"]
        sh_l = num(v["sh_l"], 250)
        sh_w = num(v["sh_w"], 120)
        piece = sh_l * sh_w / 10000.0
        if piece <= 0:
            raise ValueError("Размер листа должен быть больше нуля.")
        reserve = num(v["reserve"], 10)
        covered = area * (1 + reserve / 100)
        sheets = ceil_up(covered / piece)
        cd = ceil_up(covered * 1.7 / 3)
        hangers = ceil_up(covered * 4)
        screws = ceil_up(covered * 30)
        items = [
            ("Листы " + fmt(sh_l / 100, 2) + "×" + fmt(sh_w / 100, 2) + " м",
             str(sheets) + " шт"),
            ("Профиль CD/ПС", str(cd) + " шт по 3 м"),
            ("Подвесы", str(hangers) + " шт"),
            ("Саморезы для ГКЛ", "≈" + str(screws) + " шт"),
            ("Шпаклёвка для стыков", fmt(covered * 0.35, 1) + " кг"),
        ]
        perim = v["perim"]
        if perim:
            items.insert(2, ("Направляющие UD/ПН", str(ceil_up(perim / 3)) + " шт по 3 м"))
        notes = ("Профиль шагом 60 см, подвесы по 4 на м².\n"
                 "Серпянка на все стыки, дюбели для направляющих.")
        return items, notes


    def c_insulation(v):
        area = v["area"]
        thick = num(v["thick"], 50)
        sw, sh = num(v["sw"], 100), num(v["sh"], 60)
        piece = sw * sh / 10000.0
        if piece <= 0:
            raise ValueError("Размер плиты должен быть больше нуля.")
        reserve = num(v["reserve"], 10)
        pack = num(v["pack"], 6)
        if pack <= 0:
            raise ValueError("Плит в упаковке должно быть больше нуля.")
        area_r = area * (1 + reserve / 100)
        plates = ceil_up(area_r / piece)
        packs = ceil_up(plates / pack)
        items = [
            ("Плит " + fmt(sw / 100, 2) + "×" + fmt(sh / 100, 2) + " м", str(plates) + " шт"),
            ("Упаковок по " + fmt(pack, 0) + " шт", str(packs) + " шт"),
            ("Объём утеплителя", fmt(area_r * thick / 1000, 2) + " м³ при " + fmt(thick, 0) + " мм"),
            ("Дюбели-грибки", "≈" + str(ceil_up(area_r * 6)) + " шт (6 на м²)"),
        ]
        notes = ("Плотность и состав упаковки у брендов различаются — сверьте с этикеткой.\n"
                 "Пароизоляция и скотч для стыков; клей-пена вместо грибков на фасаде.")
        return items, notes


    def c_plinth(v):
        perim = v["perim"]
        doors = num(v["doors"], 0.9)
        need = max(0, perim - doors)
        pl_len = num(v["pl_len"], 2.5)
        if pl_len <= 0:
            raise ValueError("Длина планки должна быть больше нуля.")
        reserve = num(v["reserve"], 5)
        planks = ceil_up(need * (1 + reserve / 100) / pl_len)
        items = [
            ("Погонных метров", fmt(need) + " м"),
            ("Планок по " + fmt(pl_len, 1) + " м", str(planks) + " шт"),
            ("С запасом на углы", fmt(need * (1 + reserve / 100)) + " м"),
            ("Уголки и заглушки", "по 4 шт"),
        ]
        notes = "Соединители и крепёж берите по цвету планки."
        return items, notes


    def c_bricks(v):
        per = {
            "Одинарный кирпич 250×120×65": [51, 102, 153, 204],
            "Полуторный кирпич 250×120×88": [39, 78, 117, 156],
        }
        thicks = {
            "В полкирпича (12 см)": (0, 0.12),
            "В кирпич (25 см)": (1, 0.25),
            "В полтора кирпича (38 см)": (2, 0.38),
            "В два кирпича (51 см)": (3, 0.51),
        }
        blocks = {"Газоблок 600×250×200": 0.2, "Газоблок 600×250×300": 0.3,
                  "Газоблок 600×250×400": 0.4}
        block_perm2 = 6.6
        area = max(0, v["w"] * v["h"] - (v["open"] or 0))
        reserve = num(v["reserve"], 5)
        if v["type"] in per:
            idx, t = thicks[v["th"]]
            perm2 = per[v["type"]][idx]
            vol = area * t
            bag = num(v["bag"], 50)
            if bag <= 0:
                raise ValueError("Вес мешка цемента должен быть больше нуля.")
            sol = vol * 0.22
            extra = [
                ("Раствор", fmt(sol, 2) + " м³"),
                ("Цемент для раствора", str(ceil_up(sol * 300 / bag)) + " мешк. по "
                 + fmt(bag, 0) + " кг"),
                ("Песок для раствора", fmt(sol * 1200, 0) + " кг"),
            ]
            name = v["type"].split(" ")[0]
            notes = (name + " — берите палитрами, продавцы округлят сами.\n"
                     "Сетка для армирования: примерно 1 м² на каждый м³ кладки.")
        else:
            t = blocks[v["type"]]
            perm2 = block_perm2
            vol = area * t
            glue = ceil_up(vol * 30 / 25)
            extra = [
                ("Клей для газобетона", str(glue) + " мешк. по 25 кг (≈30 кг на м³)"),
            ]
            notes = ("Кладите на клей-пену или клей-раствор.\n"
                     "Армирование — каждый 3–4 ряд блока.")
        plain = ceil_up(area * perm2)
        pieces = ceil_up(area * perm2 * (1 + reserve / 100))
        items = [
            ("На каждый м²", fmt(perm2, 1) + " шт"),
            ("Штук без запаса", str(plain) + " шт"),
            ("Штук с запасом", str(pieces) + " шт"),
            ("Кладки без проёмов", fmt(area) + " м² (" + fmt(vol, 2) + " м³)"),
        ] + extra
        return items, notes

    SCREENS = [
        {
            "id": "areas", "title": "Площади комнаты",
            "req": ["w", "l", "h"],
            "fields": [
                ("w", "Ширина, м", "num", "4"),
                ("l", "Длина, м", "num", "5"),
                ("h", "Высота, м", "num", "2.7"),
                ("doors", "Дверей, шт", "num", "1"),
                ("door_w", "Ширина двери, м", "num", "0.9"),
                ("door_h", "Высота двери, м", "num", "2"),
                ("wins", "Окон, шт", "num", "1"),
                ("win_w", "Ширина окна, м", "num", "1.5"),
                ("win_h", "Высота окна, м", "num", "1.5"),
            ],
            "compute": c_areas,
        },
        {
            "id": "plaster", "title": "Штукатурка",
            "req": ["area"],
            "fields": [
                ("area", "Площадь стен, м²", "num", ""),
                ("thick", "Толщина слоя, мм", "num", "10"),
                ("type", "Смесь", "spin", "Гипсовая (Ротбанд и т.п.)",
                 ["Гипсовая (Ротбанд и т.п.)", "Цементная", "Шпаклёвка финишная", "Своя цифра"]),
                ("custom", "Свой расход, кг/м²/мм", "num", ""),
                ("bag", "Вес мешка, кг", "num", "30"),
            ],
            "compute": c_plaster,
        },
        {
            "id": "wallpaper", "title": "Обои",
            "req": ["perim"],
            "fields": [
                ("perim", "Периметр комнаты, м", "num", ""),
                ("height", "Высота стены, м", "num", "2.7"),
                ("rw", "Ширина рулона, м", "num", "0.53"),
                ("rl", "Длина рулона, м", "num", "10.05"),
                ("margin", "Запас на подрезку, см", "num", "10"),
            ],
            "compute": c_wallpaper,
        },
        {
            "id": "paint", "title": "Краска",
            "req": ["area"],
            "fields": [
                ("area", "Площадь, м²", "num", ""),
                ("coats", "Слоёв", "num", "2"),
                ("rate", "Расход, л/м² на слой", "num", "0.12"),
                ("can", "Объём банки, л", "num", "2.5"),
            ],
            "compute": c_paint,
        },
        {
            "id": "gkl", "title": "Гипсокартон",
            "req": ["area"],
            "fields": [
                ("area", "Площадь обшивки, м²", "num", ""),
                ("sh_l", "Длина листа, см", "num", "250"),
                ("sh_w", "Ширина листа, см", "num", "120"),
                ("perim", "Периметр (для направляющих), м", "num", ""),
                ("reserve", "Запас, %", "num", "10"),
            ],
            "compute": c_gkl,
        },
        {
            "id": "bricks", "title": "Кирпич и блоки",
            "req": ["w", "h"],
            "fields": [
                ("w", "Длина стены, м", "num", ""),
                ("h", "Высота стены, м", "num", ""),
                ("open", "Проёмы (двери, окна), м²", "num", ""),
                ("type", "Материал", "spin", "Одинарный кирпич 250×120×65",
                 ["Одинарный кирпич 250×120×65", "Полуторный кирпич 250×120×88",
                  "Газоблок 600×250×200", "Газоблок 600×250×300", "Газоблок 600×250×400"]),
                ("th", "Толщина кладки (для кирпича)", "spin", "В полкирпича (12 см)",
                 ["В полкирпича (12 см)", "В кирпич (25 см)", "В полтора кирпича (38 см)", "В два кирпича (51 см)"]),
                ("reserve", "Запас, %", "num", "5"),
                ("bag", "Вес мешка цемента, кг", "num", "50"),
            ],
            "compute": c_bricks,
        },
        {
            "id": "screed", "title": "Стяжка пола",
            "req": ["area", "thick"],
            "fields": [
                ("area", "Площадь пола, м²", "num", ""),
                ("thick", "Толщина слоя, мм", "num", ""),
                ("type", "Смесь", "spin", "ЦПС (цементно-песчаная)",
                 ["ЦПС (цементно-песчаная)", "Наливной пол", "Керамзитобетон", "Своя цифра"]),
                ("custom", "Свой расход, кг/м²/мм", "num", ""),
                ("bag", "Вес мешка, кг", "num", "40"),
            ],
            "compute": c_screed,
        },
        {
            "id": "laminate", "title": "Ламинат",
            "req": ["w", "l"],
            "fields": [
                ("w", "Длина комнаты, м", "num", ""),
                ("l", "Ширина комнаты, м", "num", ""),
                ("pw", "Длина доски, см", "num", "128"),
                ("pl", "Ширина доски, см", "num", "19"),
                ("pack", "Досок в упаковке", "num", "8"),
                ("reserve", "Запас, %", "num", "7"),
                ("pod", "Площадь подложки в рулоне, м²", "num", "15"),
            ],
            "compute": c_laminate,
        },
        {
            "id": "tile", "title": "Плитка",
            "req": ["area", "tw", "th"],
            "fields": [
                ("area", "Площадь облицовки, м²", "num", ""),
                ("tw", "Ширина плитки, см", "num", "30"),
                ("th", "Высота плитки, см", "num", "30"),
                ("box", "Плиток в коробке", "num", "11"),
                ("reserve", "Запас, %", "num", "10"),
                ("glue", "Расход клея, кг/м²", "num", "5"),
                ("bag", "Вес мешка клея, кг", "num", "25"),
                ("joint", "Ширина шва, мм", "num", "3"),
                ("depth", "Глубина шва, мм", "num", "8"),
            ],
            "compute": c_tile,
        },
        {
            "id": "plinth", "title": "Плинтус",
            "req": ["perim"],
            "fields": [
                ("perim", "Периметр комнаты, м", "num", ""),
                ("doors", "Дверных проёмов всего, м", "num", "0.9"),
                ("pl_len", "Длина планки, м", "num", "2.5"),
                ("reserve", "Запас, %", "num", "5"),
            ],
            "compute": c_plinth,
        },
        {
            "id": "concrete", "title": "Бетон и раствор",
            "req": ["w", "l", "thick"],
            "fields": [
                ("w", "Длина, м", "num", ""),
                ("l", "Ширина, м", "num", ""),
                ("thick", "Толщина слоя, см", "num", ""),
                ("grade", "Марка бетона", "spin", "М200 (дорожки, отмостка)",
                 ["М200 (дорожки, отмостка)", "М250 (фундамент, столбы)", "М300 (плита, перекрытие)"]),
                ("bag", "Вес мешка цемента, кг", "num", "50"),
            ],
            "compute": c_concrete,
        },
        {
            "id": "insulation", "title": "Утеплитель",
            "req": ["area"],
            "fields": [
                ("area", "Площадь утепления, м²", "num", ""),
                ("thick", "Толщина, мм", "num", "50"),
                ("sw", "Длина плиты, см", "num", "100"),
                ("sh", "Ширина плиты, см", "num", "60"),
                ("pack", "Плит в упаковке", "num", "6"),
                ("reserve", "Запас, %", "num", "10"),
            ],
            "compute": c_insulation,
        },
        {
            "id": "heat", "title": "Отопление",
            "req": ["area"],
            "fields": [
                ("area", "Площадь, м²", "num", ""),
                ("height", "Высота потолка, м", "num", "2.7"),
                ("insul", "Утепление", "spin", "Среднее", ["Хорошее", "Среднее", "Слабое"]),
                ("section", "Мощность секции, Вт", "num", "170"),
            ],
            "compute": c_heat,
        },
    ]

    HOW_TEXT = {
        "areas": (
            "Как считалось:\n"
            "• пол = ширина × длина; периметр = 2 × (ширина + длина);\n"
            "• стены = периметр × высота минус проёмы дверей и окон;\n"
            "• объём комнаты = площадь пола × высота.\n"
            "Запас: у обоев и краски свой калькулятор уже считает запас.\n"
            "Сопутствующее: для пола — подложка и плинтус, для стен — грунтовка."),
        "plaster": (
            "Как считалось:\n"
            "• смесь = площадь × толщина слоя (мм) × расход, кг на м² на 1 мм;\n"
            "• гипсовая ≈ 0,9 кг, цементная ≈ 1,7, шпаклёвка ≈ 1,2.\n"
            "МИН/РЕК/МАКС: кривые стены — добавляйте 10–15% сверху.\n"
            "Сопутствующее: грунтовка (~0,1–0,2 л/м²), маяки, шпатели."),
        "wallpaper": (
            "Как считалось:\n"
            "• полос = периметр ÷ ширина рулона (всегда вверх);\n"
            "• из рулона: длина рулона ÷ (высота + запас на подрезку).\n"
            "МИН/РЕК/МАКС: запас по умолчанию 10% на подгонку рисунка.\n"
            "Сопутствующее: клей для обоев (~250 г на 5–6 рулонов), обойный нож."),
        "paint": (
            "Как считалось:\n"
            "• краска = площадь × слои × расход (л/м²);\n"
            "• стандартный расход 0,1–0,15 л/м² на слой, обычно 2 слоя.\n"
            "МИН/РЕК/МАКС: гладкая поверхность — минимум, фактурная — максимум.\n"
            "Сопутствующее: грунтовка, валик 18–25 см, кисть для углов, скотч."),
        "gkl": (
            "Как считалось:\n"
            "• листы = площадь с запасом ÷ площадь листа;\n"
            "• профиль CD: ~1,7 м на каждый м² (шаг 60 см); UD — по периметру.\n"
            "МИН/РЕК/МАКС: подвесы 4 шт/м², саморезы ~30 шт/м².\n"
            "Сопутствующее: серпянка, шпаклёвка для стыков, дюбели."),
        "bricks": (
            "Как считалось:\n"
            "• одинарный кирпич на 1 м² кладки: 51 шт в полкирпича, 102 — в кирпич,\n"
            "  153 — в полтора, 204 — в два; газоблок — ~6,6 шт на м²;\n"
            "• раствор: ~0,22 м³ на 1 м³ кладки; клей для газобетона ~30 кг/м³.\n"
            "МИН/РЕК/МАКС: запас 5% по умолчанию.\n"
            "Сопутствующее: сетка для армирования, рубероид под первый ряд."),
        "screed": (
            "Как считалось:\n"
            "• смесь = площадь × толщина (мм) × расход: ЦПС ≈ 1,8 кг/м²·мм,\n"
            "  наливной пол ≈ 1,5, керамзитобетон ≈ 1,2.\n"
            "МИН/РЕК/МАКС: минимальный слой ЦПС — 30 мм, наливной — по инструкции.\n"
            "Сопутствующее: демпферная лента, маяки, грунтовка, правило."),
        "laminate": (
            "Как считалось:\n"
            "• доски = площадь с запасом ÷ площадь одной доски;\n"
            "• упаковки = доски ÷ досок в упаковке; подложка — по площади с запасом.\n"
            "МИН/РЕК/МАКС: запас 7% при укладке вдоль, до 10–15% по диагонали.\n"
            "Сопутствующее: клинья для зазора, плинтус с крепежом, порог."),
        "tile": (
            "Как считалось:\n"
            "• плитки = площадь с запасом ÷ площадь одной плитки;\n"
            "• клей ≈ 5 кг/м²; затирка считается по ширине шва и глубине.\n"
            "МИН/РЕК/МАКС: запас 10% обычная укладка, до 15% — по диагонали.\n"
            "Сопутствующее: крестики 1,5–3 мм, грунтовка, герметик для швов."),
        "plinth": (
            "Как считалось:\n"
            "• погонаж = периметр комнаты минус ширина дверных проёмов;\n"
            "• планок = погонаж с запасом 5% ÷ длина планки.\n"
            "МИН/РЕК/МАКС: углов и заглушек обычно по 4.\n"
            "Сопутствующее: уголки внутренние и внешние, соединители, крепёж."),
        "concrete": (
            "Как считалось:\n"
            "• состав на 1 м³ берётся по марке (у М250: цемент 320 кг, песок 800,\n"
            "  щебень 1050, вода 175 л); объём считается с запасом 10%.\n"
            "МИН/РЕК/МАКС: пропорция цемент : песок : щебень ≈ 1 : 2,5 : 4,3.\n"
            "Сопутствующее: арматурная сетка, доски для опалубки, плёнка."),
        "insulation": (
            "Как считалось:\n"
            "• плит = площадь с запасом ÷ площадь одной плиты;\n"
            "• упаковок = плиты ÷ плит в упаковке; объём = площадь × толщина.\n"
            "МИН/РЕК/МАКС: балкон — 50 мм, наружные стены — 100–150 мм.\n"
            "Сопутствующее: пароизоляция, дюбели-грибки, клей-пена, скотч для стыков."),
        "heat": (
            "Как считалось:\n"
            "• мощность = площадь × 100 Вт × (высота/2,7) × коэффициент утепления\n"
            "  (хорошее 0,85; среднее 1,0; слабое 1,25);\n"
            "• секции = мощность ÷ мощность одной секции (обычно 170 Вт).\n"
            "МИН/РЕК/МАКС: угловые комнаты — ближе к максимуму.\n"
            "Сопутствующее: краны Маевского, терморегуляторы, трубы и фитинги."),
    }
    ICON_BY_ID = {t[0]: t[1] for _title, items in SECTIONS for t in items}
    for _cfg in SCREENS:
        _cfg["how"] = HOW_TEXT.get(_cfg["id"], "")

    SCREEN_BY_ID = {cfg["id"]: cfg for cfg in SCREENS}


    class Panel(BoxLayout):
        """Карточка со скруглёнными углами."""

        def __init__(self, bg=None, radius=16, **kw):
            if bg is None:
                bg = THEME["card"]
            super().__init__(**kw)
            with self.canvas.before:
                Color(*bg)
                self._rect = RoundedRectangle(radius=[dp(radius)])
            self.bind(pos=self._sync, size=self._sync)

        def _sync(self, *_args):
            self._rect.pos = self.pos
            self._rect.size = self.size


    class Tile(Button):
        """Плоская цветная кнопка без стандартной текстуры."""

        def __init__(self, bg=None, radius=12, **kw):
            if bg is None:
                bg = THEME["accent"]
            super().__init__(background_normal="", background_down="", **kw)
            with self.canvas.before:
                Color(*bg)
                self._rect = RoundedRectangle(radius=[dp(radius)])
            self.bind(pos=self._sync, size=self._sync)
            self.bind(on_touch_down=self._press_down, on_touch_up=self._press_up)

        def _press_down(self, inst, touch):
            """Объёмное нажатие: кнопка заметно «вжимается»."""
            if inst.collide_point(*touch.pos):
                Animation(opacity=0.78, d=0.06).start(inst)

        def _press_up(self, inst, touch):
            Animation(opacity=1.0, d=0.1).start(inst)

        def _sync(self, *_args):
            self._rect.pos = self.pos
            self._rect.size = self.size


    DEBUG_TB = None


    def make_error_screen(tb):
        """Отладочный экран: показывает traceback прямо в приложении."""
        root = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        head = Label(text="Ошибка запуска (отладка)", font_size="16sp", bold=True,
                     color=DANGER, size_hint_y=None, height=dp(30),
                     halign="center", valign="middle")
        head.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        root.add_widget(head)
        hint = Label(text="Сделайте скриншот этого текста и пришлите Алисе",
                     font_size="13sp", color=THEME["muted"], size_hint_y=None, height=dp(24),
                     halign="center", valign="middle")
        hint.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        root.add_widget(hint)
        scroll = ScrollView(do_scroll_x=False)
        lbl = Label(text=tb, font_size="11sp", color=THEME["text"],
                    halign="left", valign="top", size_hint_y=None)
        lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
        lbl.bind(texture_size=lbl.setter("size"))
        scroll.add_widget(lbl)
        root.add_widget(scroll)
        return root


    class DebugApp(App):
        title = "Ошибка запуска"

        def build(self):
            return make_error_screen(DEBUG_TB)


    def make_row(label_text, kind, default, options=None):
        box = Panel(radius=12, orientation="vertical", size_hint_y=None,
                    height=dp(66), padding=[dp(10), dp(6), dp(10), dp(6)])
        lbl = Label(text=label_text, font_size="13sp", color=THEME["muted"],
                    size_hint_y=None, height=dp(20), halign="left", valign="middle")
        lbl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
        box.add_widget(lbl)
        if kind == "spin":
            widget = Spinner(text=default, values=options, font_size="15sp",
                             size_hint_y=None, height=dp(34), color=THEME["text"],
                             background_normal="", background_down="",
                             background_color=THEME["grey"])
        else:
            widget = TextInput(multiline=False, text=default, font_size="16sp",
                               size_hint_y=None, height=dp(34),
                               background_normal="", background_active="",
                               background_color=THEME["grey"],
                               foreground_color=THEME["text"],
                               input_filter=float_filter if kind == "num" else None,
                               input_type="number" if kind == "num" else "text",
                               padding=[dp(8), dp(6), dp(8), dp(4)])
        box.add_widget(widget)
        return box, widget


    class RepairApp(App):
        title = "Стройка и ремонт"

        def build(self):
            try:
                return self._real_build()
            except Exception:
                import traceback
                global DEBUG_TB
                DEBUG_TB = traceback.format_exc()
                print("ОТЛАДКА: ошибка в build():\n" + DEBUG_TB)
                return self._error_screen(DEBUG_TB)

        def _error_screen(self, tb):
            return make_error_screen(tb)

        def _real_build(self):
            _diag("СТАДИЯ 5: строю экраны")
            self.field_widgets = {}
            self.saved = self.load_state()
            self.recent = [c for c in self.saved.get("_recent", [])
                           if c in SCREEN_BY_ID][:6]
            name = self.saved.get("_theme", DEFAULT_THEME)
            self.theme_name = name if name in THEMES else DEFAULT_THEME
            apply_theme(self.theme_name)
            sm = ScreenManager()
            sm.transition = SlideTransition(duration=0.2)
            sm.add_widget(self.home_screen())
            for cfg in SCREENS:
                sm.add_widget(self.calc_screen(cfg))
            sm.add_widget(self.privacy_screen())
            sm.add_widget(self.recent_screen())
            sm.current = "home"
            self._refresh_recent()
            _diag("СТАДИЯ 5.5: экраны готовы")
            try:
                from kivy.core.window import Window
                Window.clearcolor = THEME["bg"]
                Window.bind(on_keyboard=self._on_key)
            except Exception:
                pass
            _diag("СТАДИЯ 6: ВСЁ ГОТОВО")
            _DIAG["done"] = True
            return sm

        def set_theme(self, spinner, value):
            if value == self.theme_name or value not in THEMES:
                return
            self.theme_name = value
            apply_theme(value)
            self.save_state()
            try:
                from kivy.core.window import Window
                Window.clearcolor = THEME["bg"]
            except Exception:
                pass
            sm = self.root
            sm.clear_widgets()
            self.field_widgets = {}
            sm.add_widget(self.home_screen())
            for cfg in SCREENS:
                sm.add_widget(self.calc_screen(cfg))
            sm.add_widget(self.privacy_screen())
            sm.add_widget(self.recent_screen())
            sm.current = "home"
            self._refresh_recent()

        # --- сохранение ввода ---
        def _state_path(self):
            try:
                return os.path.join(self.user_data_dir, "repaircalc.json")
            except Exception:
                return None

        def load_state(self):
            path = self._state_path()
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}

        def save_state(self):
            path = self._state_path()
            if not path:
                return
            data = {}
            for sid, ws in self.field_widgets.items():
                data[sid] = {k: w.text for k, w in ws.items() if hasattr(w, "text")}
            data["_theme"] = getattr(self, "theme_name", DEFAULT_THEME)
            data["_recent"] = list(getattr(self, "recent", []))
            try:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
            except Exception:
                pass

        def on_stop(self):
            self.save_state()

        def on_pause(self):
            self.save_state()
            return True

        # --- экраны ---
        def _on_key(self, window, key, *_args):
            if key == 27 and self.root and self.root.current != "home":
                self.root.current = "home"
                return True
            return False

        def _blur_all(self, *_args):
            for ws in self.field_widgets.values():
                for w in ws.values():
                    if hasattr(w, "focus") and w.focus:
                        w.focus = False

        def _maybe_blur(self, sid):
            def handler(instance, touch):
                for w in self.field_widgets.get(sid, {}).values():
                    if hasattr(w, "focus") and w.focus and not w.collide_point(*touch.pos):
                        w.focus = False
            return handler

        def do_reset(self, cfg, widgets, result_card, how=None):
            for f in cfg["fields"]:
                key, default = f[0], (f[3] if len(f) > 3 else "")
                widgets[key].text = default
            result_card.clear_widgets()
            result_card.add_widget(
                self._wrapped_label("Нажмите «Рассчитать»", "14sp", THEME["muted"]))
            if how is not None:
                how.height = dp(0)
            self._last_share = ""
            self._blur_all()
            self.save_state()

        def open_screen(self, cid):
            if cid in SCREEN_BY_ID:
                rec = list(getattr(self, "recent", []))
                if cid in rec:
                    rec.remove(cid)
                rec.insert(0, cid)
                self.recent = rec[:6]
                self.save_state()
                self._refresh_recent()
            self._blur_all()
            self.root.current = cid

        def home_screen(self):
            screen = Screen(name="home")
            root = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
            root.add_widget(self.make_ad_placeholder())
            header = Panel(bg=THEME["accent"], radius=18, size_hint_y=None, height=dp(104),
                           padding=[dp(16), dp(10), dp(16), dp(10)])
            header.add_widget(Label(text="Стройка и ремонт", font_size="24sp", bold=True,
                                    color=(1, 1, 1, 1), halign="left", valign="middle",
                                    size_hint_y=None, height=dp(34)))
            sub = Label(text=str(N_CALCS) + " калькуляторов материалов · версия " + APP_VERSION,
                        font_size="13sp", color=(1, 1, 1, 0.85),
                        halign="left", valign="top")
            sub.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            header.add_widget(sub)
            root.add_widget(header)

            body = BoxLayout(orientation="vertical", spacing=dp(12), size_hint_y=None)
            body.bind(minimum_height=body.setter("height"))
            color_i = 0
            for sec_title, items in SECTIONS:
                sec_lbl = Label(text=sec_title, font_size="16sp", bold=True,
                                color=THEME["accent_dark"], size_hint_y=None, height=dp(26),
                                halign="left", valign="middle")
                sec_lbl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
                body.add_widget(sec_lbl)
                rows = (len(items) + 1) // 2
                grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None,
                                  height=dp(108 * rows + 10 * max(0, rows - 1)))
                for cid, icon, title, subtitle in items:
                    card = Panel(bg=THEME["soft"][color_i % len(THEME["soft"])], radius=14,
                                 size_hint=(1, None), height=dp(108),
                                 padding=[dp(10), dp(8), dp(10), dp(8)])
                    card.opacity = 0
                    Clock.schedule_once(
                        lambda dt, w=card: Animation(opacity=1, d=0.18).start(w),
                        color_i * 0.04)
                    color_i += 1
                    card.add_widget(Label(text=icon, font_size="24sp", size_hint_y=None, height=dp(26)))
                    tl = Label(text=title, font_size="15sp", bold=True, color=THEME["text"],
                               halign="left", valign="middle",
                               size_hint_y=None, height=dp(22))
                    tl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
                    card.add_widget(tl)
                    sl = Label(text=subtitle, font_size="12sp", color=THEME["muted"],
                               halign="left", valign="top",
                               size_hint_y=None, height=dp(36))
                    sl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
                    card.add_widget(sl)
                    card.bind(on_touch_down=self._card_tap(cid))
                    grid.add_widget(card)
                body.add_widget(grid)
            scroll = ScrollView(do_scroll_x=False)
            scroll.add_widget(body)
            root.add_widget(scroll)

            foot = Panel(radius=12, size_hint_y=None, height=dp(48),
                         padding=[dp(12), dp(6), dp(12), dp(6)])
            foot_row = BoxLayout(orientation="horizontal", spacing=dp(8))
            t_lbl = Label(text="Тема", font_size="14sp", color=THEME["muted"],
                          size_hint_x=None, width=dp(64), halign="left", valign="middle")
            t_lbl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            foot_row.add_widget(t_lbl)
            theme_spinner = Spinner(text=self.theme_name, values=list(THEMES.keys()),
                                    font_size="14sp", size_hint_y=None, height=dp(36),
                                    color=THEME["text"],
                                    background_normal="", background_down="",
                                    background_color=THEME["grey"])
            theme_spinner.bind(text=self.set_theme)
            foot_row.add_widget(theme_spinner)
            foot.add_widget(foot_row)
            root.add_widget(foot)
            root.add_widget(self.make_nav("home"))
            screen.add_widget(root)
            return screen

        def _card_tap(self, cid):
            def handler(instance, touch):
                if instance.collide_point(*touch.pos) and self.root:
                    self.open_screen(cid)
            return handler

        def _wrapped_label(self, text, font_size, color):
            """Подпись с переносом по ширине."""
            lbl = Label(text=text, font_size=font_size, color=color,
                        halign="left", valign="top", size_hint_y=None)
            lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            lbl.bind(texture_size=lbl.setter("size"))
            return lbl

        def make_ad_placeholder(self):
            """Место под рекламный баннер РСЯ: пустая плашка сверху, заменим SDK-баннером."""
            ad = Panel(bg=THEME["grey"], radius=12, size_hint_y=None, height=dp(50),
                       padding=[dp(8), dp(4), dp(8), dp(4)])
            lbl = Label(text="здесь будет реклама", font_size="11sp",
                        color=THEME["muted"], halign="center", valign="middle")
            lbl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            ad.add_widget(lbl)
            return ad

        def make_result_row(self, name, value):
            """Строка результата — кнопка: тап копирует «наименование: количество»."""
            row = Tile(bg=THEME["card"], radius=10, size_hint_y=None, height=dp(48),
                       padding=[dp(12), dp(4), dp(12), dp(4)])
            box = BoxLayout(orientation="vertical")
            nm = Label(text=name, font_size="12sp", color=THEME["muted"],
                       halign="left", valign="bottom", size_hint_y=None, height=dp(16))
            nm.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            vl = Label(text=value, font_size="15sp", bold=True, color=THEME["accent_dark"],
                       halign="left", valign="top")
            vl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            box.add_widget(nm)
            box.add_widget(vl)
            row.add_widget(box)
            row.bind(on_release=lambda inst, t=name + ": " + value: self._copy_item(t))
            return row

        def _copy_item(self, text):
            try:
                from jnius import autoclass
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Context = autoclass("android.content.Context")
                ClipData = autoclass("android.content.ClipData")
                clipboard = PythonActivity.mActivity.getSystemService(Context.CLIPBOARD_SERVICE)
                clipboard.setPrimaryClip(ClipData.newPlainText("repaircalc", text))
                self._toast("Скопировано: " + text[:40])
            except Exception:
                self._toast("Не удалось скопировать")

        def _show_result_error(self, result_card, msg):
            result_card.clear_widgets()
            row = Panel(bg=THEME["card"], radius=10, size_hint_y=None,
                        padding=[dp(12), dp(8), dp(12), dp(8)])
            row.bind(minimum_height=row.setter("height"))
            row.add_widget(self._wrapped_label("⚠ " + msg, "13sp", DANGER))
            result_card.add_widget(row)

        def make_nav(self, active):
            """Нижняя навигация: три раздела."""
            bar = Panel(bg=THEME["card"], radius=18, size_hint_y=None, height=dp(62),
                        padding=[dp(6), dp(6), dp(6), dp(6)])
            row = BoxLayout(orientation="horizontal", spacing=dp(6))
            for sid, icon, label in [
                ("home", "🧱", "Калькуляторы"),
                ("recent", "🕘", "Недавние"),
                ("privacy", "📋", "Политика"),
            ]:
                btn = Tile(bg=THEME["accent_soft"] if sid == active else (0, 0, 0, 0),
                           radius=10, size_hint_x=1)
                col = BoxLayout(orientation="vertical")
                col.add_widget(Label(text=icon, font_size="18sp", size_hint_y=None,
                                     height=dp(24)))
                col.add_widget(Label(text=label, font_size="11sp", color=THEME["text"],
                                     halign="center", valign="middle",
                                     size_hint_y=None, height=dp(16)))
                btn.add_widget(col)
                btn.bind(on_release=lambda inst, s=sid: self.open_screen(s))
                row.add_widget(btn)
            bar.add_widget(row)
            return bar

        def recent_screen(self):
            screen = Screen(name="recent")
            root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(10))
            header = Panel(bg=THEME["accent"], radius=16, size_hint_y=None, height=dp(54),
                           padding=[dp(6), dp(6), dp(12), dp(6)])
            header_row = BoxLayout(orientation="horizontal", spacing=dp(8))
            back = Tile(bg=(1, 1, 1, 0.25), radius=10, text="←", font_size="20sp",
                        bold=True, color=(1, 1, 1, 1), size_hint=(None, 1), width=dp(44))
            back.bind(on_release=lambda inst: self.open_screen("home"))
            header_row.add_widget(back)
            title = Label(text="Недавние", font_size="19sp", bold=True, color=(1, 1, 1, 1),
                          halign="left", valign="middle")
            title.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            header_row.add_widget(title)
            header.add_widget(header_row)
            root.add_widget(header)
            scroll = ScrollView(do_scroll_x=False)
            body = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(8))
            body.bind(minimum_height=body.setter("height"))
            scroll.add_widget(body)
            root.add_widget(scroll)
            root.add_widget(self.make_nav("recent"))
            screen.add_widget(root)
            self._recent_body = body
            return screen

        def _refresh_recent(self):
            body = getattr(self, "_recent_body", None)
            if not body:
                return
            body.clear_widgets()
            if not self.recent:
                empty = Label(text="Пока пусто.\nОткрой любой калькулятор — он появится здесь.",
                              font_size="15sp", color=THEME["muted"],
                              halign="center", valign="middle",
                              size_hint_y=None, height=dp(90))
                empty.bind(size=lambda inst, s: setattr(inst, "text_size", s))
                body.add_widget(empty)
                return
            for i, cid in enumerate(self.recent):
                cfg = SCREEN_BY_ID.get(cid)
                if not cfg:
                    continue
                item = Tile(bg=THEME["soft"][i % len(THEME["soft"])], radius=12,
                            size_hint_y=None, height=dp(56),
                            padding=[dp(12), dp(8), dp(12), dp(8)])
                lbl = Label(text=ICON_BY_ID.get(cid, "•") + "  " + cfg["title"],
                            font_size="16sp", bold=True, color=THEME["text"],
                            halign="left", valign="middle")
                lbl.bind(size=lambda inst, s: setattr(inst, "text_size", s))
                item.add_widget(lbl)
                item.bind(on_release=lambda inst, s=cid: self.open_screen(s))
                body.add_widget(item)

        def privacy_screen(self):
            screen = Screen(name="privacy")
            root = BoxLayout(orientation="vertical",
                             padding=[dp(12), dp(12), dp(12), dp(20)], spacing=dp(10))
            header = Panel(bg=THEME["accent"], radius=16, size_hint_y=None, height=dp(54),
                           padding=[dp(6), dp(6), dp(12), dp(6)])
            header_row = BoxLayout(orientation="horizontal", spacing=dp(8))
            back = Tile(bg=(1, 1, 1, 0.25), radius=10, text="←", font_size="20sp",
                        bold=True, color=(1, 1, 1, 1), size_hint=(None, 1), width=dp(44))
            back.bind(on_release=lambda inst: self.open_screen("home"))
            header_row.add_widget(back)
            title = Label(text="Политика конфиденциальности", font_size="17sp", bold=True,
                          color=(1, 1, 1, 1), halign="left", valign="middle")
            title.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            header_row.add_widget(title)
            header.add_widget(header_row)
            root.add_widget(header)
            scroll = ScrollView(do_scroll_x=False)
            grid = GridLayout(cols=1, size_hint_y=None)
            grid.bind(minimum_height=grid.setter("height"))
            lbl = Label(text=PRIVACY_TEXT, font_size="13sp", color=THEME["text"],
                        halign="left", valign="top", size_hint_y=None)
            lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            lbl.bind(texture_size=lbl.setter("size"))
            grid.add_widget(lbl)
            scroll.add_widget(grid)
            root.add_widget(scroll)
            root.add_widget(self.make_nav("privacy"))
            screen.add_widget(root)
            return screen

        def calc_screen(self, cfg):
            screen = Screen(name=cfg["id"])
            root = BoxLayout(orientation="vertical", padding=[dp(12), dp(12), dp(12), dp(20)], spacing=dp(10))
            root.bind(on_touch_down=self._maybe_blur(cfg["id"]))
            header = Panel(bg=THEME["accent"], radius=16, size_hint_y=None, height=dp(54),
                           padding=[dp(6), dp(6), dp(12), dp(6)])
            header_row = BoxLayout(orientation="horizontal", spacing=dp(8))
            back = Tile(bg=(1, 1, 1, 0.25), radius=10, text="←", font_size="20sp",
                        bold=True, color=(1, 1, 1, 1), size_hint=(None, 1), width=dp(44))
            back.bind(on_release=lambda inst: self.open_screen("home"))
            header_row.add_widget(back)
            title = Label(text=cfg["title"], font_size="19sp", bold=True, color=(1, 1, 1, 1),
                          halign="left", valign="middle")
            title.bind(size=lambda inst, s: setattr(inst, "text_size", s))
            header_row.add_widget(title)
            header.add_widget(header_row)
            root.add_widget(self.make_ad_placeholder())
            root.add_widget(header)

            scroll = ScrollView(do_scroll_x=False, bar_color=THEME["accent"])
            grid = GridLayout(cols=1, size_hint_y=None, spacing=dp(8),
                              padding=[dp(2), dp(2), dp(2), dp(2)])
            grid.bind(minimum_height=grid.setter("height"))

            widgets = {}
            for f in cfg["fields"]:
                key, label, kind = f[0], f[1], f[2]
                default = f[3] if len(f) > 3 else ""
                options = f[4] if len(f) > 4 else None
                if cfg["id"] in self.saved and key in self.saved[cfg["id"]]:
                    default = self.saved[cfg["id"]][key]
                row, widget = make_row(label, kind, default, options)
                widgets[key] = widget
                grid.add_widget(row)
            result_card = Panel(bg=THEME["accent_soft"], radius=14, orientation="vertical",
                                size_hint_y=None, padding=[dp(10), dp(8), dp(10), dp(8)])
            result_card.bind(minimum_height=result_card.setter("height"))
            result_card.add_widget(
                self._wrapped_label("Нажмите «Рассчитать»", "14sp", THEME["muted"]))
            grid.add_widget(result_card)

            how_wrap = Panel(bg=THEME["card"], radius=12, orientation="vertical",
                             size_hint_y=None, height=dp(0),
                             padding=[dp(10), dp(6), dp(10), dp(6)])
            how_lbl = Label(text="", font_size="13sp", color=THEME["text"],
                            halign="left", valign="top", size_hint_y=None)
            how_lbl.bind(width=lambda inst, w: setattr(inst, "text_size", (w, None)))
            how_lbl.bind(texture_size=how_lbl.setter("size"))
            how_scroll = ScrollView(do_scroll_x=False)
            how_scroll.add_widget(how_lbl)
            how_wrap.add_widget(how_scroll)
            grid.add_widget(how_wrap)

            def toggle_how(*_args):
                if how_wrap.height > dp(10):
                    how_wrap.height = dp(0)
                else:
                    how_lbl.text = (cfg["how"] or
                                    "Формула этого расчёта появится в следующем обновлении.")
                    how_wrap.height = dp(180)

            how_btn = Tile(bg=THEME["grey"], radius=12, text="Как считалось?",
                           font_size="14sp", color=THEME["text"],
                           size_hint_y=None, height=dp(42))
            how_btn.bind(on_release=toggle_how)
            grid.add_widget(how_btn)

            scroll.add_widget(grid)
            root.add_widget(scroll)

            calc_btn = Tile(text="Рассчитать", font_size="17sp", bold=True, color=(1, 1, 1, 1),
                            size_hint_y=None, height=dp(54))
            calc_btn.bind(on_release=lambda inst: self.do_calc(cfg, widgets, result_card))
            root.add_widget(calc_btn)
            btn_row = BoxLayout(orientation="horizontal", spacing=dp(8),
                                size_hint_y=None, height=dp(42))
            reset = Tile(text="Сбросить", font_size="14sp", color=THEME["text"], bg=THEME["grey"],
                         size_hint_x=0.5)
            reset.bind(on_release=lambda inst: self.do_reset(cfg, widgets, result_card, how_wrap))
            share = Tile(text="Отправить", font_size="14sp", color=(1, 1, 1, 1),
                         bg=THEME["accent_dark"], size_hint_x=0.5)
            share.bind(on_release=lambda inst: self.share_result())
            btn_row.add_widget(reset)
            btn_row.add_widget(share)
            root.add_widget(btn_row)
            screen.add_widget(root)

            self.field_widgets[cfg["id"]] = widgets
            return screen

        def do_calc(self, cfg, widgets, result_card):
            values = {}
            try:
                for f in cfg["fields"]:
                    key, kind = f[0], f[2]
                    if kind == "num":
                        values[key] = parse_float(widgets[key].text)
                    else:
                        values[key] = widgets[key].text
                labels = {f[0]: f[1] for f in cfg["fields"]}
                for key in cfg["req"]:
                    if values.get(key) is None:
                        raise ValueError("Заполните поле: " + labels[key])
                items, notes = cfg["compute"](values)
            except ValueError as e:
                self._show_result_error(result_card, str(e))
                return
            except (ZeroDivisionError, KeyError, TypeError):
                self._show_result_error(result_card, "Проверьте введённые числа.")
                return
            result_card.clear_widgets()
            for name, value in items:
                result_card.add_widget(self.make_result_row(name, value))
            if notes:
                result_card.add_widget(self._wrapped_label(notes, "12sp", THEME["muted"]))
            self._last_share = ("Стройка и ремонт — " + cfg["title"] + ":\n"
                                + "\n".join(n + ": " + val for n, val in items)
                                + (("\n" + notes) if notes else ""))
            self.save_state()
            self._blur_all()
            anim = Animation(opacity=0.3, d=0.08) + Animation(opacity=1.0, d=0.25)
            anim.start(result_card)

        def _toast(self, msg):
            try:
                from jnius import autoclass
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Toast = autoclass("android.widget.Toast")
                Toast.makeText(PythonActivity.mActivity, msg, Toast.LENGTH_SHORT).show()
            except Exception:
                pass

        def share_result(self, *_args):
            text = getattr(self, "_last_share", "")
            if not text:
                self._toast("Сначала посчитайте")
                return
            # путь 1: системное меню отправки (если не открылось — покажем причину)
            try:
                from jnius import autoclass
                Intent = autoclass("android.content.Intent")
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                intent = Intent()
                intent.setAction(Intent.ACTION_SEND)
                intent.setType("text/plain")
                intent.putExtra(Intent.EXTRA_TEXT, text)
                chooser = Intent.createChooser(intent, "Отправить расчёт")
                PythonActivity.mActivity.startActivity(chooser)
                return
            except Exception as e:
                self._toast("Меню не открылось: " + type(e).__name__)
            # путь 2 (запасной): копируем в буфер обмена
            try:
                from jnius import autoclass
                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Context = autoclass("android.content.Context")
                ClipData = autoclass("android.content.ClipData")
                clipboard = PythonActivity.mActivity.getSystemService(Context.CLIPBOARD_SERVICE)
                clipboard.setPrimaryClip(ClipData.newPlainText("repaircalc", text))
                self._toast("Скопировано в буфер обмена")
            except Exception:
                self._toast("Не удалось отправить")


    _diag("СТАДИЯ 4: запускаю интерфейс")
    RepairApp().run()
    _runlog("СТАДИЯ 8: run() вернулся")

except Exception:
    _runlog("СТАДИЯ 7: КРАШ\n" + traceback.format_exc())
    CRASH = traceback.format_exc()
    if OLD_RUNLOG:
        CRASH += "\n\n=== ЛОГ ПРОШЛОГО ЗАПУСКА ===\n" + OLD_RUNLOG
    CRASH += "\n\n=== ЛОГ ЭТОГО ЗАПУСКА ===\n" + _read_runlog()
    traceback.print_exc()
    if not _crash_screen(CRASH):
        if not _crash_share(CRASH):
            if _crash_file(CRASH):
                _crash_toast("Ошибка записана в Download/repaircalc_crash.txt")
