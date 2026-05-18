# =============================================================================
# main.py — бэкенд приложения "Конструктор расписания"
# Фреймворк: FastAPI + SQLAlchemy (PostgreSQL) + openpyxl для экспорта
# =============================================================================

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import create_engine, Column, Integer, String, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from typing import List
import io
from openpyxl import Workbook

# -----------------------------------------------------------------------------
# Параметры подключения к БД читаются из переменных окружения.
# Они задаются в файле .env и подхватываются через env_file в docker-compose.yml
# -----------------------------------------------------------------------------
import os

DB_USER     = os.environ.get("DB_USER",     "schedule_user")
DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
DB_NAME     = os.environ.get("DB_NAME",     "schedule_db")

DATABASE_URL = f"postgresql://{DB_USER}:{DB_PASSWORD}@postgres:5432/{DB_NAME}"

# Движок SQLAlchemy: pool_pre_ping=True — автопереподключение при обрыве связи
engine = create_engine(DATABASE_URL, pool_pre_ping=True)

# Фабрика сессий: autocommit=False — транзакции подтверждаем вручную
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Базовый класс для всех ORM-моделей
Base = declarative_base()


# =============================================================================
# МОДЕЛИ БАЗЫ ДАННЫХ (ORM)
# =============================================================================

class Teacher(Base):
    """Справочник преподавателей."""
    __tablename__ = "teachers"
    id   = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)   # ФИО преподавателя


class Subject(Base):
    """Справочник учебных дисциплин."""
    __tablename__ = "subjects"
    id    = Column(Integer, primary_key=True, index=True)
    title = Column(String, unique=True, nullable=False)  # Название предмета


class StudentGroup(Base):
    """Справочник учебных групп."""
    __tablename__ = "student_groups"
    id   = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)   # Название группы, напр. «ИС-32»


class Room(Base):
    """Справочник аудиторий."""
    __tablename__ = "rooms"
    id     = Column(Integer, primary_key=True, index=True)
    number = Column(String, unique=True, nullable=False) # Номер/название аудитории


class Lesson(Base):
    """
    Текущее расписание занятий.
    Одна запись = одна пара в конкретный день/пару для конкретной группы.
    """
    __tablename__ = "lessons"
    id         = Column(Integer, primary_key=True, index=True)
    day        = Column(String,  nullable=False)  # Напр. «1-ПОНЕДЕЛЬНИК»
    period     = Column(Integer, nullable=False)  # Номер пары: 1..5
    group_name = Column(String,  nullable=False)  # Название группы
    subject    = Column(String,  nullable=False)  # Название предмета
    teacher    = Column(String,  nullable=False)  # ФИО преподавателя
    room       = Column(String,  nullable=False)  # Номер аудитории


class TemplateLesson(Base):
    """
    Шаблонные занятия (сохранённые расписания).
    slot = 1..4 — номер ячейки шаблона.
    Структура идентична Lesson, добавлено поле slot.
    """
    __tablename__ = "template_lessons"
    id         = Column(Integer, primary_key=True, index=True)
    slot       = Column(Integer, nullable=False)   # Номер шаблона: 1, 2, 3 или 4
    day        = Column(String,  nullable=False)
    period     = Column(Integer, nullable=False)
    group_name = Column(String,  nullable=False)
    subject    = Column(String,  nullable=False)
    teacher    = Column(String,  nullable=False)
    room       = Column(String,  nullable=False)


class TemplateWeek(Base):
    """
    Хранит дату начала недели (понедельник) для каждого шаблона.
    slot = 0  → дата текущего активного расписания
    slot = 1..4 → дата недели, сохранённой в соответствующем шаблоне
    """
    __tablename__ = "template_weeks"
    id         = Column(Integer, primary_key=True, index=True)
    slot       = Column(Integer, nullable=False, unique=True)
    week_start = Column(String,  nullable=True)  # Дата понедельника: «дд.мм.гг»


# Создаём таблицы, если ещё не существуют (при первом запуске)
Base.metadata.create_all(bind=engine)


# =============================================================================
# ПРИЛОЖЕНИЕ FastAPI
# =============================================================================

app = FastAPI(title="Конструктор расписания", version="1.0")

# CORS: разрешаем любые источники (подойдёт для локального деплоя).
# В продакшене замените allow_origins=["*"] на конкретный домен.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =============================================================================
# PYDANTIC-СХЕМЫ (валидация входных/выходных данных)
# =============================================================================

class DictionaryItem(BaseModel):
    """Универсальный элемент справочника (учитель / предмет / группа / аудитория)."""
    id: int | None = None
    value: str
    class Config:
        from_attributes = True   # Разрешает создание из ORM-объекта


class LessonCreate(BaseModel):
    """Данные для создания/обновления пары."""
    day:        str
    period:     int
    group_name: str
    subject:    str
    teacher:    str
    room:       str


class LessonOut(LessonCreate):
    """Пара с id — для ответа клиенту."""
    id: int
    class Config:
        from_attributes = True


class GeneratorRequirement(BaseModel):
    """Одна строка учебной нагрузки для автогенератора."""
    group_name:    str
    subject:       str
    teacher:       str
    room:          str
    lessons_count: int   # Сколько пар нужно разместить


class GenerationPayload(BaseModel):
    """Запрос к эндпоинту /api/generate."""
    requirements:    List[GeneratorRequirement]
    merge_existing:  bool  # True — добавить к имеющемуся, False — пересоздать с нуля


class SaveTemplatePayload(BaseModel):
    """Дата недели при сохранении шаблона или установке текущей недели."""
    week_start: str | None = None  # Формат «дд.мм.гг», или None


# =============================================================================
# ЗАВИСИМОСТЬ: сессия БД
# =============================================================================

def get_db():
    """
    Генератор сессии SQLAlchemy.
    FastAPI вызывает его автоматически через Depends(get_db).
    Сессия закрывается после завершения запроса (блок finally).
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# =============================================================================
# CRUD СПРАВОЧНИКОВ (фабрика эндпоинтов)
# =============================================================================

def register_dictionary_crud(prefix: str, model):
    """
    Регистрирует три эндпоинта для справочника:
      GET    /api/{prefix}           — список всех элементов
      POST   /api/{prefix}           — добавить элемент
      DELETE /api/{prefix}/{item_id} — удалить элемент

    Работает с любой моделью: определяет поле-значение по наличию атрибутов
    name / title / number.
    """

    @app.get(f"/api/{prefix}", response_model=List[DictionaryItem])
    def read_items(db: Session = Depends(get_db)):
        """Возвращает все элементы справочника, отсортированные по значению."""
        # Определяем колонку-значение в зависимости от модели
        if   hasattr(model, "name"):   field = model.name
        elif hasattr(model, "title"):  field = model.title
        elif hasattr(model, "number"): field = model.number
        else:
            raise ValueError(f"Модель {model.__name__} не имеет поля name/title/number")

        return [
            {"id": x.id, "value": getattr(x, field.key)}
            for x in db.query(model).order_by(field).all()
        ]

    @app.post(f"/api/{prefix}", response_model=DictionaryItem)
    def create_item(item: DictionaryItem, db: Session = Depends(get_db)):
        """Добавляет новый элемент; возвращает 400, если значение уже есть."""
        # Вычисляем имя поля в зависимости от модели
        field_name = (
            "name"   if hasattr(model, "name")   else
            "title"  if hasattr(model, "title")  else
            "number"
        )
        # Проверка на дубликат (регистронезависимо не делаем — оставляем как есть)
        if db.query(model).filter(getattr(model, field_name) == item.value.strip()).first():
            raise HTTPException(status_code=400, detail="Уже существует")

        db_item = model(**{field_name: item.value.strip()})
        db.add(db_item)
        db.commit()
        db.refresh(db_item)
        return {"id": db_item.id, "value": getattr(db_item, field_name)}

    @app.delete(f"/api/{prefix}/{'{item_id}'}")
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        """Удаляет элемент справочника по id."""
        db_item = db.query(model).filter(model.id == item_id).first()
        if not db_item:
            raise HTTPException(status_code=404, detail="Не найдено")
        db.delete(db_item)
        db.commit()
        return {"status": "success"}


# Регистрируем CRUD для каждого справочника
register_dictionary_crud("teachers", Teacher)
register_dictionary_crud("subjects", Subject)
register_dictionary_crud("groups",   StudentGroup)
register_dictionary_crud("rooms",    Room)


# =============================================================================
# ЭНДПОИНТЫ РАСПИСАНИЯ (LESSONS)
# =============================================================================

@app.get("/api/lessons", response_model=List[LessonOut])
def get_lessons(db: Session = Depends(get_db)):
    """Возвращает все пары текущего расписания, отсортированные по дню и номеру пары."""
    return db.query(Lesson).order_by(Lesson.day, Lesson.period).all()


@app.post("/api/lessons", response_model=LessonOut)
def create_lesson(lesson: LessonCreate, db: Session = Depends(get_db)):
    """
    Добавляет новую пару.
    Проверки:
      - не более 23 пар на группу за неделю
      - преподаватель не занят в это время
      - аудитория не занята в это время
    """
    # Лимит пар для группы
    if db.query(func.count(Lesson.id)).filter(Lesson.group_name == lesson.group_name).scalar() >= 23:
        raise HTTPException(status_code=400, detail=f"Лимит 23 пары для группы {lesson.group_name}")

    # Конфликт преподавателя
    if db.query(Lesson).filter(
        Lesson.day == lesson.day,
        Lesson.period == lesson.period,
        Lesson.teacher == lesson.teacher
    ).first():
        raise HTTPException(status_code=400, detail="Преподаватель занят")

    # Конфликт аудитории
    if db.query(Lesson).filter(
        Lesson.day == lesson.day,
        Lesson.period == lesson.period,
        Lesson.room == lesson.room
    ).first():
        raise HTTPException(status_code=400, detail="Аудитория занята")

    db_lesson = Lesson(**lesson.model_dump())
    db.add(db_lesson)
    db.commit()
    db.refresh(db_lesson)
    return db_lesson


@app.put("/api/lessons/{lesson_id}", response_model=LessonOut)
def update_lesson(lesson_id: int, lesson: LessonCreate, db: Session = Depends(get_db)):
    """
    Обновляет существующую пару.
    Проверяет лимит, если меняется группа.

    ЗАМЕЧАНИЕ: не проверяет конфликты преподавателя/аудитории при редактировании —
    рекомендуется добавить проверки аналогично create_lesson (исключая саму запись).
    """
    db_lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not db_lesson:
        raise HTTPException(status_code=404, detail="Не найдено")

    # Проверяем лимит только если группа меняется
    if (db_lesson.group_name != lesson.group_name and
        db.query(func.count(Lesson.id)).filter(Lesson.group_name == lesson.group_name).scalar() >= 23):
        raise HTTPException(status_code=400, detail=f"Группа {lesson.group_name} перегружена")

    for k, v in lesson.model_dump().items():
        setattr(db_lesson, k, v)
    db.commit()
    return db_lesson


@app.delete("/api/lessons/{lesson_id}")
def delete_lesson(lesson_id: int, db: Session = Depends(get_db)):
    """Удаляет одну пару по id."""
    db.query(Lesson).filter(Lesson.id == lesson_id).delete()
    db.commit()
    return {"status": "success"}


@app.delete("/api/lessons-clear-all")
def clear_all_lessons(db: Session = Depends(get_db)):
    """Удаляет всё текущее расписание (все пары)."""
    db.query(Lesson).delete()
    db.commit()
    return {"status": "success"}


# =============================================================================
# ЭКСПОРТ В EXCEL
# =============================================================================

@app.get("/api/export-excel")
def export_excel(db: Session = Depends(get_db)):
    """
    Формирует файл .xlsx с текущим расписанием и возвращает его как вложение.
    Имя файла содержит диапазон дат (пн–сб) если задана дата недели.
    """
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    from datetime import datetime, timedelta

    lessons  = db.query(Lesson).all()
    groups   = sorted(
        [g.name for g in db.query(StudentGroup).all()],
        key=lambda x: x.lower()
    )

    # Получаем дату понедельника текущей недели (slot=0)
    week_row   = db.query(TemplateWeek).filter(TemplateWeek.slot == 0).first()
    week_start = week_row.week_start if week_row else None  # «дд.мм.гг» или None

    # Порядок дней и их отображаемые названия
    DAYS_ORDER = ["1-ПОНЕДЕЛЬНИК", "2-ВТОРНИК", "3-СРЕДА", "4-ЧЕТВЕРГ", "5-ПЯТНИЦА", "6-СУББОТА"]
    DAY_NAMES  = ["ПОНЕДЕЛЬНИК",   "ВТОРНИК",   "СРЕДА",   "ЧЕТВЕРГ",   "ПЯТНИЦА",   "СУББОТА"]

    def get_day_date(offset: int) -> str | None:
        """Возвращает дату дня (смещение от понедельника) в формате дд.мм.гггг."""
        if not week_start:
            return None
        try:
            dd, mm, yy = week_start.split('.')
            monday = datetime(2000 + int(yy), int(mm), int(dd))
            return (monday + timedelta(days=offset)).strftime('%d.%m.%Y')
        except Exception:
            return None

    def get_lesson(day: str, period: int, group: str):
        """Быстрый поиск занятия по дню/паре/группе (регистронезависимо)."""
        for l in lessons:
            if l.day == day and l.period == period and l.group_name.lower() == group.lower():
                return l
        return None

    # --- Вспомогательные функции стилей ---
    def thin_side():
        return Side(style='thin', color='000000')

    def med_side():
        return Side(style='medium', color='000000')

    def all_thin():
        s = thin_side()
        return Border(left=s, right=s, top=s, bottom=s)

    def bottom_med(old_border):
        """Заменяет нижнюю границу ячейки на «medium» (граница дня)."""
        return Border(
            left=old_border.left, right=old_border.right,
            top=old_border.top,   bottom=med_side()
        )

    # Цвета заливок
    FILL_HEADER  = PatternFill('solid', fgColor='D9E1F2')  # Шапка групп
    FILL_DAY     = PatternFill('solid', fgColor='BDD7EE')  # Столбец дня
    FILL_PERIOD  = PatternFill('solid', fgColor='EDEDED')  # Столбец номера пары
    FILL_SUBHEAD = PatternFill('solid', fgColor='F2F2F2')  # Подзаголовок «Дисциплина / Ауд.»
    FILL_WHITE   = PatternFill('solid', fgColor='FFFFFF')  # Данные занятий
    FONT_ARIAL   = 'Arial'

    def set_cell(cell, value=None, bold=False, size=11, fill=None, wrap=True):
        """Применяет единый стиль к ячейке (шрифт, выравнивание, заливка, граница)."""
        if value is not None:
            cell.value = value
        cell.font      = Font(name=FONT_ARIAL, bold=bold, size=size)
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=wrap)
        if fill:
            cell.fill  = fill
        cell.border    = all_thin()

    def apply_border_to_merged(ws, min_row, max_row, min_col, max_col):
        """
        Рисует тонкую рамку по периметру объединённого диапазона.
        openpyxl не применяет стиль ко всем ячейкам объединения автоматически,
        поэтому обходим каждую ячейку вручную.
        """
        s = thin_side()
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                left   = s if c == min_col else Side(style=None)
                right  = s if c == max_col else Side(style=None)
                top    = s if r == min_row else Side(style=None)
                bottom = s if r == max_row else Side(style=None)
                ws.cell(r, c).border = Border(left=left, right=right, top=top, bottom=bottom)

    wb = Workbook()
    ws = wb.active
    ws.title = "Расписание"

    n = len(groups)
    COL_DAY, COL_PERIOD, COL_START = 1, 2, 3
    last_col = COL_START + n * 2 - 1   # Последний столбец данных

    # Ширина столбцов
    ws.column_dimensions[get_column_letter(COL_DAY)].width    = 22
    ws.column_dimensions[get_column_letter(COL_PERIOD)].width = 5
    for i in range(n):
        ws.column_dimensions[get_column_letter(COL_START + i * 2)].width     = 28  # Дисциплина
        ws.column_dimensions[get_column_letter(COL_START + i * 2 + 1)].width = 7   # Аудитория

    # --- Строка 1: заголовок «Расписание учебных занятий» ---
    ws.row_dimensions[1].height = 45
    ws.merge_cells(start_row=1, start_column=COL_START, end_row=1, end_column=last_col)
    c = ws.cell(1, COL_START)
    c.value     = "Расписание учебных занятий"
    c.font      = Font(name=FONT_ARIAL, size=22)
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    c.fill      = FILL_WHITE
    apply_border_to_merged(ws, 1, 1, COL_START, last_col)
    for col in [COL_DAY, COL_PERIOD]:
        cell = ws.cell(1, col)
        cell.fill   = FILL_WHITE
        cell.border = all_thin()

    # --- Строки 2-3: шапка с названиями групп ---
    ws.row_dimensions[2].height = 28
    ws.row_dimensions[3].height = 22

    # Объединяем ячейки «День» на 2 строки
    ws.merge_cells(start_row=2, start_column=COL_DAY, end_row=3, end_column=COL_DAY)
    apply_border_to_merged(ws, 2, 3, COL_DAY, COL_DAY)
    set_cell(ws.cell(2, COL_DAY), 'День недели', bold=True, size=12, fill=FILL_HEADER)

    # Объединяем ячейку «№» на 2 строки
    ws.merge_cells(start_row=2, start_column=COL_PERIOD, end_row=3, end_column=COL_PERIOD)
    apply_border_to_merged(ws, 2, 3, COL_PERIOD, COL_PERIOD)
    set_cell(ws.cell(2, COL_PERIOD), '№', bold=True, size=12, fill=FILL_HEADER)

    # Для каждой группы: объединённый заголовок + подзаголовки «Дисциплина / Ауд.»
    for i, grp in enumerate(groups):
        sc = COL_START + i * 2   # Столбец «Дисциплина»
        rc = sc + 1              # Столбец «Аудитория»
        ws.merge_cells(start_row=2, start_column=sc, end_row=2, end_column=rc)
        apply_border_to_merged(ws, 2, 2, sc, rc)
        set_cell(ws.cell(2, sc), grp, bold=True, size=13, fill=FILL_HEADER)
        set_cell(ws.cell(3, sc), 'Дисциплина', size=11, fill=FILL_SUBHEAD)
        set_cell(ws.cell(3, rc), 'Ауд.',        size=11, fill=FILL_SUBHEAD)

    # --- Строки данных: 5 пар × 6 дней ---
    cur = 4   # Текущая строка листа
    for day_idx, (day_key, day_name) in enumerate(zip(DAYS_ORDER, DAY_NAMES)):
        date_str  = get_day_date(day_idx)
        day_label = f"{day_name}\n{date_str}" if date_str else day_name

        row_start = cur
        row_end   = cur + 4   # 5 пар: строки row_start..row_end включительно

        # Высота строк
        for rr in range(row_start, row_end + 1):
            ws.row_dimensions[rr].height = 52

        # Объединяем ячейку «День» по 5 строкам
        ws.merge_cells(start_row=row_start, start_column=COL_DAY,
                       end_row=row_end,     end_column=COL_DAY)
        apply_border_to_merged(ws, row_start, row_end, COL_DAY, COL_DAY)
        dc = ws.cell(row_start, COL_DAY)
        dc.value     = day_label
        dc.font      = Font(name=FONT_ARIAL, bold=True, size=12)
        dc.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        dc.fill      = FILL_DAY

        # Заполняем строки пар
        for period_idx, period in enumerate([1, 2, 3, 4, 5]):
            row = cur + period_idx

            # Номер пары
            set_cell(ws.cell(row, COL_PERIOD), period, bold=True, size=12, fill=FILL_PERIOD)

            # Ячейки каждой группы
            for i, grp in enumerate(groups):
                sc  = COL_START + i * 2
                rc  = sc + 1
                les = get_lesson(day_key, period, grp)
                if les:
                    set_cell(ws.cell(row, sc),
                             f"{les.subject}\n{les.teacher}", size=10, fill=FILL_WHITE)
                    set_cell(ws.cell(row, rc),
                             str(les.room), bold=True, size=10, fill=FILL_WHITE)
                else:
                    # Пустая ячейка
                    set_cell(ws.cell(row, sc), '', fill=FILL_WHITE)
                    set_cell(ws.cell(row, rc), '', fill=FILL_WHITE)

        # Утолщённая нижняя граница: визуально разделяет дни
        for col in range(1, last_col + 1):
            cell = ws.cell(row_end, col)
            cell.border = bottom_med(cell.border)

        cur = row_end + 1

    # Закрепляем заголовок
    ws.freeze_panes = ws.cell(4, COL_START)

    # --- Формируем имя файла ---
    if week_start:
        try:
            dd, mm, yy = week_start.split('.')
            monday2   = datetime(2000 + int(yy), int(mm), int(dd))
            saturday2 = monday2 + timedelta(days=5)
            xlsx_filename = (
                f"Расписание занятий на "
                f"{monday2.strftime('%d.%m.%y')}-{saturday2.strftime('%d.%m.%y')}.xlsx"
            )
        except Exception:
            xlsx_filename = "Расписание.xlsx"
    else:
        xlsx_filename = "Расписание.xlsx"

    # RFC 5987 — корректная передача имени файла с кириллицей
    from urllib.parse import quote
    encoded_name = quote(xlsx_filename, safe='')

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_name}"}
    )


# =============================================================================
# ЭНДПОИНТЫ ШАБЛОНОВ
# =============================================================================

@app.get("/api/templates/info")
def get_templates_info(db: Session = Depends(get_db)):
    """
    Возвращает статус каждого из 4 шаблонных слотов:
    есть ли в нём данные и дата недели.
    """
    result = {}
    weeks  = {w.slot: w.week_start for w in db.query(TemplateWeek).all()}
    for slot in [1, 2, 3, 4]:
        count = db.query(func.count(TemplateLesson.id)).filter(TemplateLesson.slot == slot).scalar()
        result[str(slot)] = {
            "has_data":   count > 0,
            "week_start": weeks.get(slot)
        }
    return result


@app.delete("/api/templates/clear/{slot}")
def clear_template(slot: int, db: Session = Depends(get_db)):
    """Удаляет все занятия и дату недели из шаблона slot (1–4)."""
    if slot not in [1, 2, 3, 4]:
        raise HTTPException(status_code=400, detail="Номер шаблона должен быть 1–4")
    db.query(TemplateLesson).filter(TemplateLesson.slot == slot).delete()
    db.query(TemplateWeek).filter(TemplateWeek.slot == slot).delete()
    db.commit()
    return {"status": "success"}


@app.post("/api/templates/save/{slot}")
def save_template(
    slot: int,
    payload: SaveTemplatePayload = SaveTemplatePayload(),
    db: Session = Depends(get_db)
):
    """
    Копирует текущее расписание (таблица lessons) в шаблон slot.
    Предыдущие данные шаблона перезаписываются.
    Дата недели берётся из payload.week_start.
    """
    if slot not in [1, 2, 3, 4]:
        raise HTTPException(status_code=400, detail="Номер шаблона должен быть 1, 2, 3 или 4")

    lessons = db.query(Lesson).all()
    if not lessons:
        raise HTTPException(status_code=400, detail="Расписание пустое, нечего сохранять")

    # Удаляем старый шаблон
    db.query(TemplateLesson).filter(TemplateLesson.slot == slot).delete()

    # Копируем текущее расписание в шаблон
    for l in lessons:
        db.add(TemplateLesson(
            slot=slot,
            day=l.day, period=l.period, group_name=l.group_name,
            subject=l.subject, teacher=l.teacher, room=l.room
        ))

    # Сохраняем дату недели
    existing_week = db.query(TemplateWeek).filter(TemplateWeek.slot == slot).first()
    if existing_week:
        existing_week.week_start = payload.week_start
    else:
        db.add(TemplateWeek(slot=slot, week_start=payload.week_start))

    db.commit()
    return {"status": "success", "message": f"Шаблон {slot} сохранён ({len(lessons)} пар)"}


@app.post("/api/templates/load/{slot}")
def load_template(slot: int, db: Session = Depends(get_db)):
    """
    Загружает шаблон slot в текущее расписание.
    Текущее расписание предварительно очищается.
    Возвращает дату недели из шаблона (для восстановления поля «Пн» на фронте).
    """
    if slot not in [1, 2, 3, 4]:
        raise HTTPException(status_code=400, detail="Номер шаблона должен быть 1, 2, 3 или 4")

    template_lessons = db.query(TemplateLesson).filter(TemplateLesson.slot == slot).all()
    if not template_lessons:
        raise HTTPException(status_code=404, detail=f"Шаблон {slot} пуст")

    # Очищаем текущее расписание и заполняем из шаблона
    db.query(Lesson).delete()
    for tl in template_lessons:
        db.add(Lesson(
            day=tl.day, period=tl.period, group_name=tl.group_name,
            subject=tl.subject, teacher=tl.teacher, room=tl.room
        ))
    db.commit()

    # Возвращаем дату недели шаблона
    week_row  = db.query(TemplateWeek).filter(TemplateWeek.slot == slot).first()
    week_start = week_row.week_start if week_row else None
    return {
        "status":     "success",
        "message":    f"Шаблон {slot} загружен ({len(template_lessons)} пар)",
        "week_start": week_start
    }


@app.get("/api/current-week")
def get_current_week(db: Session = Depends(get_db)):
    """Возвращает дату понедельника активного расписания (slot=0 в TemplateWeek)."""
    week_row = db.query(TemplateWeek).filter(TemplateWeek.slot == 0).first()
    return {"week_start": week_row.week_start if week_row else None}


@app.post("/api/current-week")
def set_current_week(payload: SaveTemplatePayload, db: Session = Depends(get_db)):
    """Сохраняет дату понедельника текущей недели (slot=0)."""
    week_row = db.query(TemplateWeek).filter(TemplateWeek.slot == 0).first()
    if week_row:
        week_row.week_start = payload.week_start
    else:
        db.add(TemplateWeek(slot=0, week_start=payload.week_start))
    db.commit()
    return {"status": "success"}


# =============================================================================
# АВТОГЕНЕРАЦИЯ РАСПИСАНИЯ
# =============================================================================

@app.post("/api/generate")
def generate_schedule(payload: GenerationPayload, db: Session = Depends(get_db)):
    """
    Автоматически расставляет пары по сетке расписания.

    Алгоритм жадный (greedy):
    1. Сортируем требования по убыванию количества пар — сначала «тяжёлые».
    2. Для каждого требования ищем свободный слот (день × пара), где:
       - преподаватель не занят,
       - аудитория не занята,
       - у группы в этот день не более MAX_PER_DAY пар.
    3. Приоритет: дни с наименьшей нагрузкой у группы.
    4. Если не удалось разместить все пары — возвращаем 400 с описанием.

    merge_existing=True  → сохраняем имеющиеся пары, добавляем новые
    merge_existing=False → очищаем расписание перед генерацией
    """
    DAYS     = ["1-ПОНЕДЕЛЬНИК", "2-ВТОРНИК", "3-СРЕДА", "4-ЧЕТВЕРГ", "5-ПЯТНИЦА", "6-СУББОТА"]
    PERIODS  = [1, 2, 3, 4, 5]
    MAX_PER_DAY = 4   # Максимум пар в день для одной группы

    if not payload.merge_existing:
        db.query(Lesson).delete()
        db.commit()

    # Загружаем уже существующие пары (для проверки конфликтов)
    existing = db.query(Lesson).all()
    busy_teachers = {(l.day, l.period, l.teacher) for l in existing}
    busy_rooms    = {(l.day, l.period, l.room)    for l in existing}

    # Словарь: group_name → {day → [список пар]}
    group_days: dict = {}
    for l in existing:
        group_days.setdefault(l.group_name, {}).setdefault(l.day, []).append(l.period)

    to_add: list[Lesson] = []
    failed: list[str]    = []

    # Обрабатываем требования от самых «тяжёлых» к лёгким
    sorted_reqs = sorted(payload.requirements, key=lambda x: x.lessons_count, reverse=True)

    for req in sorted_reqs:
        remaining = req.lessons_count

        while remaining > 0:
            placed = False

            # Выбираем дни в порядке нарастания нагрузки группы
            day_loads  = {d: len(group_days.get(req.group_name, {}).get(d, [])) for d in DAYS}
            sorted_days = sorted(DAYS, key=lambda d: day_loads[d])

            for day in sorted_days:
                if placed:
                    break
                if day_loads[day] >= MAX_PER_DAY:
                    continue   # День уже перегружен для этой группы

                for period in PERIODS:
                    # Проверяем: нет ли пары группы в этот слот
                    if period in group_days.get(req.group_name, {}).get(day, []):
                        continue
                    # Преподаватель занят?
                    if (day, period, req.teacher) in busy_teachers:
                        continue
                    # Аудитория занята?
                    if (day, period, req.room) in busy_rooms:
                        continue

                    # Слот свободен — размещаем пару
                    busy_teachers.add((day, period, req.teacher))
                    busy_rooms.add((day, period, req.room))
                    group_days.setdefault(req.group_name, {}).setdefault(day, []).append(period)
                    day_loads[day] += 1

                    to_add.append(Lesson(
                        day=day, period=period, group_name=req.group_name,
                        subject=req.subject, teacher=req.teacher, room=req.room
                    ))
                    remaining -= 1
                    placed = True
                    break

            if not placed:
                break  # Нет подходящего слота — выходим из цикла

        if remaining > 0:
            failed.append(f"{req.group_name} — {req.subject} ({remaining} пар не размещено)")

    # Сохраняем все удачно размещённые пары одним батчем
    if to_add:
        db.add_all(to_add)
        db.commit()

    if failed:
        raise HTTPException(
            status_code=400,
            detail="⚠️ Частичная генерация:\n" + "\n".join(failed)
        )

    return {"status": "success", "message": f"✅ Успешно сгенерировано {len(to_add)} пар"}


# =============================================================================
# СТАТИЧЕСКИЕ ФАЙЛЫ И HTML-СТРАНИЦЫ
# =============================================================================

from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

# Раздаём /static из папки /app/static внутри контейнера
app.mount("/static", StaticFiles(directory="/app/static"), name="static")

@app.get("/")
def index():
    """Главная страница — сетка расписания."""
    return FileResponse("/app/templates/index.html")

@app.get("/dictionaries.html")
def dictionaries():
    """Страница управления справочниками (НСИ)."""
    return FileResponse("/app/templates/dictionaries.html")

@app.get("/generator.html")
def generator():
    """Страница автогенерации расписания."""
    return FileResponse("/app/templates/generator.html")
