from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import create_engine, Column, Integer, String, func
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from typing import List
import io
from openpyxl import Workbook

DATABASE_URL = "postgresql://schedule_user:0907@postgres:5432/schedule_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==================== МОДЕЛИ ====================
class Teacher(Base):
    __tablename__ = "teachers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)

class Subject(Base):
    __tablename__ = "subjects"
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, unique=True, nullable=False)

class StudentGroup(Base):
    __tablename__ = "student_groups"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)

class Room(Base):
    __tablename__ = "rooms"
    id = Column(Integer, primary_key=True, index=True)
    number = Column(String, unique=True, nullable=False)

class Lesson(Base):
    __tablename__ = "lessons"
    id = Column(Integer, primary_key=True, index=True)
    day = Column(String, nullable=False)
    period = Column(Integer, nullable=False)
    group_name = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    teacher = Column(String, nullable=False)
    room = Column(String, nullable=False)

class TemplateLesson(Base):
    __tablename__ = "template_lessons"
    id = Column(Integer, primary_key=True, index=True)
    slot = Column(Integer, nullable=False)   # 1, 2 или 3
    day = Column(String, nullable=False)
    period = Column(Integer, nullable=False)
    group_name = Column(String, nullable=False)
    subject = Column(String, nullable=False)
    teacher = Column(String, nullable=False)
    room = Column(String, nullable=False)

class TemplateWeek(Base):
    __tablename__ = "template_weeks"
    id = Column(Integer, primary_key=True, index=True)
    slot = Column(Integer, nullable=False, unique=True)
    week_start = Column(String, nullable=True)  # дата понедельника в формате дд.мм.гг

Base.metadata.create_all(bind=engine)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==================== Pydantic ====================
class DictionaryItem(BaseModel):
    id: int | None = None
    value: str
    class Config: from_attributes = True

class LessonCreate(BaseModel):
    day: str
    period: int
    group_name: str
    subject: str
    teacher: str
    room: str

class LessonOut(LessonCreate):
    id: int
    class Config: from_attributes = True

class GeneratorRequirement(BaseModel):
    group_name: str
    subject: str
    teacher: str
    room: str
    lessons_count: int

class GenerationPayload(BaseModel):
    requirements: List[GeneratorRequirement]
    merge_existing: bool

def get_db():
    db = SessionLocal()
    try: yield db
    finally: db.close()

# ==================== CRUD СПРАВОЧНИКОВ ====================
def register_dictionary_crud(prefix: str, model):
    @app.get(f"/api/{prefix}", response_model=List[DictionaryItem])
    def read_items(db: Session = Depends(get_db)):
        if hasattr(model, "name"): field = model.name
        elif hasattr(model, "title"): field = model.title
        elif hasattr(model, "number"): field = model.number
        else: raise ValueError(f"Model {model.__name__} has no name/title/number")
        return [{"id": x.id, "value": getattr(x, field.key)} for x in db.query(model).order_by(field).all()]

    @app.post(f"/api/{prefix}", response_model=DictionaryItem)
    def create_item(item: DictionaryItem, db: Session = Depends(get_db)):
        field_name = "name" if hasattr(model, "name") else ("title" if hasattr(model, "title") else "number")
        if db.query(model).filter(getattr(model, field_name) == item.value.strip()).first():
            raise HTTPException(status_code=400, detail="Уже существует")
        db_item = model(**{field_name: item.value.strip()})
        db.add(db_item); db.commit(); db.refresh(db_item)
        return {"id": db_item.id, "value": getattr(db_item, field_name)}

    @app.delete(f"/api/{prefix}/{{item_id}}")
    def delete_item(item_id: int, db: Session = Depends(get_db)):
        db_item = db.query(model).filter(model.id == item_id).first()
        if not db_item: raise HTTPException(status_code=404, detail="Не найдено")
        db.delete(db_item); db.commit()
        return {"status": "success"}

register_dictionary_crud("teachers", Teacher)
register_dictionary_crud("subjects", Subject)
register_dictionary_crud("groups", StudentGroup)
register_dictionary_crud("rooms", Room)

# ==================== ОСНОВНЫЕ ЭНДПОИНТЫ ====================
@app.get("/api/lessons", response_model=List[LessonOut])
def get_lessons(db: Session = Depends(get_db)):
    return db.query(Lesson).order_by(Lesson.day, Lesson.period).all()

@app.post("/api/lessons", response_model=LessonOut)
def create_lesson(lesson: LessonCreate, db: Session = Depends(get_db)):
    if db.query(func.count(Lesson.id)).filter(Lesson.group_name == lesson.group_name).scalar() >= 23:
        raise HTTPException(status_code=400, detail=f"Лимит 23 пары для группы {lesson.group_name}")
    if db.query(Lesson).filter(Lesson.day == lesson.day, Lesson.period == lesson.period, Lesson.teacher == lesson.teacher).first():
        raise HTTPException(status_code=400, detail="Преподаватель занят")
    if db.query(Lesson).filter(Lesson.day == lesson.day, Lesson.period == lesson.period, Lesson.room == lesson.room).first():
        raise HTTPException(status_code=400, detail="Аудитория занята")
    db_lesson = Lesson(**lesson.model_dump())
    db.add(db_lesson); db.commit(); db.refresh(db_lesson)
    return db_lesson

@app.put("/api/lessons/{lesson_id}", response_model=LessonOut)
def update_lesson(lesson_id: int, lesson: LessonCreate, db: Session = Depends(get_db)):
    db_lesson = db.query(Lesson).filter(Lesson.id == lesson_id).first()
    if not db_lesson: raise HTTPException(status_code=404, detail="Не найдено")
    if db_lesson.group_name != lesson.group_name and db.query(func.count(Lesson.id)).filter(Lesson.group_name == lesson.group_name).scalar() >= 23:
        raise HTTPException(status_code=400, detail=f"Группа {lesson.group_name} перегружена")
    for k, v in lesson.model_dump().items(): setattr(db_lesson, k, v)
    db.commit(); return db_lesson

@app.delete("/api/lessons/{lesson_id}")
def delete_lesson(lesson_id: int, db: Session = Depends(get_db)):
    db.query(Lesson).filter(Lesson.id == lesson_id).delete()
    db.commit(); return {"status": "success"}

@app.delete("/api/lessons-clear-all")
def clear_all_lessons(db: Session = Depends(get_db)):
    db.query(Lesson).delete(); db.commit(); return {"status": "success"}

@app.get("/api/export-excel")
def export_excel(db: Session = Depends(get_db)):
    from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
    from openpyxl.utils import get_column_letter
    from datetime import datetime, timedelta

    lessons  = db.query(Lesson).all()
    groups   = sorted([g.name for g in db.query(StudentGroup).all()],
                      key=lambda x: x.lower())
    week_row = db.query(TemplateWeek).filter(TemplateWeek.slot == 0).first()
    week_start = week_row.week_start if week_row else None  # дд.мм.гг

    DAYS_ORDER = ["1-ПОНЕДЕЛЬНИК","2-ВТОРНИК","3-СРЕДА","4-ЧЕТВЕРГ","5-ПЯТНИЦА","6-СУББОТА"]
    DAY_NAMES  = ["ПОНЕДЕЛЬНИК","ВТОРНИК","СРЕДА","ЧЕТВЕРГ","ПЯТНИЦА","СУББОТА"]

    def get_day_date(offset):
        if not week_start:
            return None
        try:
            dd, mm, yy = week_start.split('.')
            monday = datetime(2000 + int(yy), int(mm), int(dd))
            return (monday + timedelta(days=offset)).strftime('%d.%m.%Y')
        except:
            return None

    def get_lesson(day, period, group):
        for l in lessons:
            if l.day == day and l.period == period and l.group_name.lower() == group.lower():
                return l
        return None

    def thin_side():  return Side(style='thin',   color='000000')
    def med_side():   return Side(style='medium', color='000000')
    def all_thin():   s = thin_side(); return Border(left=s, right=s, top=s, bottom=s)
    def bottom_med(old_border):
        return Border(left=old_border.left, right=old_border.right,
                      top=old_border.top,   bottom=med_side())

    FILL_HEADER  = PatternFill('solid', fgColor='D9E1F2')
    FILL_DAY     = PatternFill('solid', fgColor='BDD7EE')
    FILL_PERIOD  = PatternFill('solid', fgColor='EDEDED')
    FILL_SUBHEAD = PatternFill('solid', fgColor='F2F2F2')
    FILL_WHITE   = PatternFill('solid', fgColor='FFFFFF')
    FONT_ARIAL   = 'Arial'

    def set_cell(cell, value=None, bold=False, size=11, fill=None, wrap=True):
        if value is not None:
            cell.value = value
        cell.font      = Font(name=FONT_ARIAL, bold=bold, size=size)
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=wrap)
        if fill:
            cell.fill  = fill
        cell.border    = all_thin()

    wb = Workbook()
    ws = wb.active
    ws.title = "Расписание"

    n = len(groups)
    COL_DAY, COL_PERIOD, COL_START = 1, 2, 3
    last_col = COL_START + n * 2 - 1

    ws.column_dimensions[get_column_letter(COL_DAY)].width    = 22
    ws.column_dimensions[get_column_letter(COL_PERIOD)].width = 5
    for i in range(n):
        ws.column_dimensions[get_column_letter(COL_START + i * 2)].width     = 28
        ws.column_dimensions[get_column_letter(COL_START + i * 2 + 1)].width = 7

    def apply_border_to_merged(ws, min_row, max_row, min_col, max_col):
        """Apply thin border to all cells in a merged range (outer edges + inner)."""
        s = thin_side(); m = med_side()
        for r in range(min_row, max_row + 1):
            for c in range(min_col, max_col + 1):
                left   = s if c == min_col else Side(style=None)
                right  = s if c == max_col else Side(style=None)
                top    = s if r == min_row else Side(style=None)
                bottom = s if r == max_row else Side(style=None)
                ws.cell(r, c).border = Border(left=left, right=right, top=top, bottom=bottom)

    # Строка 1 — заголовок
    ws.row_dimensions[1].height = 45
    ws.merge_cells(start_row=1, start_column=COL_START, end_row=1, end_column=last_col)
    c = ws.cell(1, COL_START)
    c.value = "Расписание учебных занятий"
    c.font  = Font(name=FONT_ARIAL, size=22)
    c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    c.fill  = FILL_WHITE
    apply_border_to_merged(ws, 1, 1, COL_START, last_col)
    for col in [COL_DAY, COL_PERIOD]:
        cell = ws.cell(1, col); cell.fill = FILL_WHITE; cell.border = all_thin()

    # Строки 2-3 — шапка групп
    ws.row_dimensions[2].height = 28
    ws.row_dimensions[3].height = 22
    # Столбец "День" — объединяем только по одному столбцу
    ws.merge_cells(start_row=2, start_column=COL_DAY, end_row=3, end_column=COL_DAY)
    apply_border_to_merged(ws, 2, 3, COL_DAY, COL_DAY)
    set_cell(ws.cell(2, COL_DAY), 'День недели', bold=True, size=12, fill=FILL_HEADER)
    # Столбец "№" — отдельная ячейка
    ws.merge_cells(start_row=2, start_column=COL_PERIOD, end_row=3, end_column=COL_PERIOD)
    apply_border_to_merged(ws, 2, 3, COL_PERIOD, COL_PERIOD)
    set_cell(ws.cell(2, COL_PERIOD), '№', bold=True, size=12, fill=FILL_HEADER)

    for i, grp in enumerate(groups):
        sc = COL_START + i * 2; rc = sc + 1
        ws.merge_cells(start_row=2, start_column=sc, end_row=2, end_column=rc)
        apply_border_to_merged(ws, 2, 2, sc, rc)
        set_cell(ws.cell(2, sc), grp, bold=True, size=13, fill=FILL_HEADER)
        set_cell(ws.cell(3, sc), 'Дисциплина', size=11, fill=FILL_SUBHEAD)
        set_cell(ws.cell(3, rc), 'Ауд.',        size=11, fill=FILL_SUBHEAD)

    # Дни
    cur = 4
    for day_idx, (day_key, day_name) in enumerate(zip(DAYS_ORDER, DAY_NAMES)):
        date_str  = get_day_date(day_idx)
        day_label = f"{day_name}\n{date_str}" if date_str else day_name
        row_start = cur
        row_end   = cur + 4  # пары 1..5

        for rr in range(row_start, row_end + 1):
            ws.row_dimensions[rr].height = 52

        ws.merge_cells(start_row=row_start, start_column=COL_DAY,
                       end_row=row_end,     end_column=COL_DAY)
        apply_border_to_merged(ws, row_start, row_end, COL_DAY, COL_DAY)
        dc = ws.cell(row_start, COL_DAY)
        dc.value     = day_label
        dc.font      = Font(name=FONT_ARIAL, bold=True, size=12)
        dc.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        dc.fill      = FILL_DAY

        for period_idx, period in enumerate([1, 2, 3, 4, 5]):
            row = cur + period_idx
            set_cell(ws.cell(row, COL_PERIOD), period, bold=True, size=12, fill=FILL_PERIOD)
            for i, grp in enumerate(groups):
                sc = COL_START + i * 2; rc = sc + 1
                les = get_lesson(day_key, period, grp)
                if les:
                    set_cell(ws.cell(row, sc),
                             f"{les.subject}\n{les.teacher}", size=10, fill=FILL_WHITE)
                    set_cell(ws.cell(row, rc),
                             str(les.room), bold=True, size=10, fill=FILL_WHITE)
                else:
                    set_cell(ws.cell(row, sc), '', fill=FILL_WHITE)
                    set_cell(ws.cell(row, rc), '', fill=FILL_WHITE)

        # Утолщённая нижняя граница после каждого дня
        for col in range(1, last_col + 1):
            cell = ws.cell(row_end, col)
            cell.border = bottom_med(cell.border)

        cur = row_end + 1

    ws.freeze_panes = ws.cell(4, COL_START)

    # Формируем динамическое имя файла по дате недели
    if week_start:
        try:
            dd, mm, yy = week_start.split('.')
            monday2 = datetime(2000 + int(yy), int(mm), int(dd))
            saturday2 = monday2 + timedelta(days=5)
            xlsx_filename = f"Расписание занятий на {monday2.strftime('%d.%m.%y')}-{saturday2.strftime('%d.%m.%y')}.xlsx"
        except:
            xlsx_filename = "Расписание.xlsx"
    else:
        xlsx_filename = "Расписание.xlsx"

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

# ==================== ШАБЛОНЫ ====================

@app.get("/api/templates/info")
def get_templates_info(db: Session = Depends(get_db)):
    """Возвращает какие слоты заняты (есть ли данные) и дату недели"""
    result = {}
    weeks = {w.slot: w.week_start for w in db.query(TemplateWeek).all()}
    for slot in [1, 2, 3, 4]:
        count = db.query(func.count(TemplateLesson.id)).filter(TemplateLesson.slot == slot).scalar()
        result[str(slot)] = {"has_data": count > 0, "week_start": weeks.get(slot)}
    return result

class SaveTemplatePayload(BaseModel):
    week_start: str | None = None  # дата понедельника дд.мм.гг

@app.delete("/api/templates/clear/{slot}")
def clear_template(slot: int, db: Session = Depends(get_db)):
    """Очистить шаблон slot"""
    if slot not in [1, 2, 3, 4]:
        raise HTTPException(status_code=400, detail="Номер шаблона должен быть 1–4")
    db.query(TemplateLesson).filter(TemplateLesson.slot == slot).delete()
    db.query(TemplateWeek).filter(TemplateWeek.slot == slot).delete()
    db.commit()
    return {"status": "success"}

@app.post("/api/templates/save/{slot}")
def save_template(slot: int, payload: SaveTemplatePayload = SaveTemplatePayload(), db: Session = Depends(get_db)):
    """Сохранить текущее расписание в шаблон slot (1/2/3/4)"""
    if slot not in [1, 2, 3, 4]:
        raise HTTPException(status_code=400, detail="Номер шаблона должен быть 1, 2 или 3")
    
    lessons = db.query(Lesson).all()
    if not lessons:
        raise HTTPException(status_code=400, detail="Расписание пустое, нечего сохранять")
    
    # Удаляем старый шаблон в этом слоте
    db.query(TemplateLesson).filter(TemplateLesson.slot == slot).delete()
    
    # Копируем текущее расписание в шаблон
    for l in lessons:
        db.add(TemplateLesson(
            slot=slot,
            day=l.day,
            period=l.period,
            group_name=l.group_name,
            subject=l.subject,
            teacher=l.teacher,
            room=l.room
        ))
    
    # Сохраняем дату недели
    existing_week = db.query(TemplateWeek).filter(TemplateWeek.slot == slot).first()
    if existing_week:
        existing_week.week_start = payload.week_start
    else:
        db.add(TemplateWeek(slot=slot, week_start=payload.week_start))
    
    db.commit()
    count = len(lessons)
    return {"status": "success", "message": f"Шаблон {slot} сохранён ({count} пар)"}

@app.post("/api/templates/load/{slot}")
def load_template(slot: int, db: Session = Depends(get_db)):
    """Загрузить шаблон slot в текущее расписание (текущее стирается)"""
    if slot not in [1, 2, 3, 4]:
        raise HTTPException(status_code=400, detail="Номер шаблона должен быть 1, 2 или 3")
    
    template_lessons = db.query(TemplateLesson).filter(TemplateLesson.slot == slot).all()
    if not template_lessons:
        raise HTTPException(status_code=404, detail=f"Шаблон {slot} пуст")
    
    # Очищаем текущее расписание
    db.query(Lesson).delete()
    
    # Загружаем из шаблона
    for tl in template_lessons:
        db.add(Lesson(
            day=tl.day,
            period=tl.period,
            group_name=tl.group_name,
            subject=tl.subject,
            teacher=tl.teacher,
            room=tl.room
        ))
    db.commit()
    
    # Возвращаем дату недели шаблона
    week_row = db.query(TemplateWeek).filter(TemplateWeek.slot == slot).first()
    week_start = week_row.week_start if week_row else None
    return {"status": "success", "message": f"Шаблон {slot} загружен ({len(template_lessons)} пар)", "week_start": week_start}

@app.get("/api/current-week")
def get_current_week(db: Session = Depends(get_db)):
    """Возвращает текущую дату понедельника активного расписания"""
    # Храним в отдельной записи TemplateWeek с slot=0
    week_row = db.query(TemplateWeek).filter(TemplateWeek.slot == 0).first()
    return {"week_start": week_row.week_start if week_row else None}

@app.post("/api/current-week")
def set_current_week(payload: SaveTemplatePayload, db: Session = Depends(get_db)):
    """Сохраняет текущую дату понедельника"""
    week_row = db.query(TemplateWeek).filter(TemplateWeek.slot == 0).first()
    if week_row:
        week_row.week_start = payload.week_start
    else:
        db.add(TemplateWeek(slot=0, week_start=payload.week_start))
    db.commit()
    return {"status": "success"}

# ==================== 🤖 АВТОГЕНЕРАЦИЯ ====================
@app.post("/api/generate")
def generate_schedule(payload: GenerationPayload, db: Session = Depends(get_db)):
    DAYS = ["1-ПОНЕДЕЛЬНИК", "2-ВТОРНИК", "3-СРЕДА", "4-ЧЕТВЕРГ", "5-ПЯТНИЦА", "6-СУББОТА"]
    PERIODS = [1, 2, 3, 4, 5]
    MAX_PER_DAY = 4

    if not payload.merge_existing:
        db.query(Lesson).delete()
        db.commit()

    existing = db.query(Lesson).all()
    busy_teachers = {(l.day, l.period, l.teacher) for l in existing}
    busy_rooms = {(l.day, l.period, l.room) for l in existing}
    group_days = {}
    
    for l in existing:
        group_days.setdefault(l.group_name, {}).setdefault(l.day, []).append(l.period)

    to_add = []
    failed = []
    sorted_reqs = sorted(payload.requirements, key=lambda x: x.lessons_count, reverse=True)

    for req in sorted_reqs:
        remaining = req.lessons_count
        while remaining > 0:
            placed = False
            day_loads = {d: len(group_days.get(req.group_name, {}).get(d, [])) for d in DAYS}
            sorted_days = sorted(DAYS, key=lambda d: day_loads[d])

            for day in sorted_days:
                if placed: break
                if day_loads[day] >= MAX_PER_DAY: continue
                for period in PERIODS:
                    if period in group_days.get(req.group_name, {}).get(day, []): continue
                    if (day, period, req.teacher) in busy_teachers: continue
                    if (day, period, req.room) in busy_rooms: continue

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
            if not placed: break
        if remaining > 0:
            failed.append(f"{req.group_name} — {req.subject} ({remaining} пар не размещено)")

    if to_add:
        db.add_all(to_add)
        db.commit()

    if failed:
        raise HTTPException(status_code=400, detail="⚠️ Частичная генерация:\n" + "\n".join(failed))

    return {"status": "success", "message": f"✅ Успешно сгенерировано {len(to_add)} пар"}


# ==================== СТАТИЧЕСКИЕ ФАЙЛЫ И HTML ====================
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import os

app.mount("/static", StaticFiles(directory="/app/static"), name="static")

@app.get("/")
def index():
    return FileResponse("/app/templates/index.html")

@app.get("/dictionaries.html")
def dictionaries():
    return FileResponse("/app/templates/dictionaries.html")

@app.get("/generator.html")
def generator():
    return FileResponse("/app/templates/generator.html")
