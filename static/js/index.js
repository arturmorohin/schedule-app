// ── Глобальное состояние ──────────────────────────────────────────
        let allLessons = [];         // Все занятия, загруженные с сервера
        let dicts = { groups: [], teachers: [], subjects: [], rooms: [] }; // Справочники НСИ
        let selectedSaveSlot = null; // Слот шаблона, выбранный в модальном окне
        let templateInfo = {};       // Кэш состояния слотов шаблонов
        const daysList = ["1-ПОНЕДЕЛЬНИК", "2-ВТОРНИК", "3-СРЕДА", "4-ЧЕТВЕРГ", "5-ПЯТНИЦА", "6-СУББОТА"];
        // Смещение дня от понедельника (0=пн, 5=сб)
        const dayOffsets = { "1-ПОНЕДЕЛЬНИК": 0, "2-ВТОРНИК": 1, "3-СРЕДА": 2, "4-ЧЕТВЕРГ": 3, "5-ПЯТНИЦА": 4, "6-СУББОТА": 5 };
 
        const tHead = document.getElementById('table-head');
        const tBody = document.getElementById('table-body');
        const modal = document.getElementById('crud-modal');
        const modalForm = document.getElementById('modal-form');
        const btnDelete = document.getElementById('modal-delete-btn');
 
        // ── Работа с датами недели ───────────────────────────────────────
        // formatDate: Date → строка «дд.мм.гг»
        function formatDate(dateObj) {
            // дд.мм.гг
            const d = String(dateObj.getDate()).padStart(2, '0');
            const m = String(dateObj.getMonth() + 1).padStart(2, '0');
            const y = String(dateObj.getFullYear()).slice(-2);
            return `${d}.${m}.${y}`;
        }
 
        // Считывает дату понедельника из поля ввода и возвращает объект Date (или null)
        function getWeekStartFromInput() {
            const val = document.getElementById('week-start-input').value;
            if (!val) return null;
            return new Date(val + 'T00:00:00');
        }
 
        // Возвращает дату конкретного дня по ключу «N-ДЕНЬ» (смещение от понедельника)
        function getDayDate(dayKey) {
            const monday = getWeekStartFromInput();
            if (!monday) return null;
            const offset = dayOffsets[dayKey] ?? 0;
            const d = new Date(monday);
            d.setDate(d.getDate() + offset);
            return d;
        }
 
        // Обновляет текстовую метку «Пн - Сб, дд.мм.гг – дд.мм.гг» в шапке
        function updateWeekRangeDisplay() {
            const monday = getWeekStartFromInput();
            const display = document.getElementById('week-range-display');
            if (!monday) { display.textContent = ''; return; }
            const saturday = new Date(monday);
            saturday.setDate(monday.getDate() + 5);
            display.textContent = `Пн - Сб, ${formatDate(monday)} – ${formatDate(saturday)}`;
        }
 
        function dateInputToStr(dateObj) {
            // Конвертация Date → дд.мм.гг строка
            return dateObj ? formatDate(dateObj) : null;
        }
 
        // Конвертирует строку «дд.мм.гг» в формат «YYYY-MM-DD» для <input type="date">
        function strToDateInput(str) {
            // дд.мм.гг → YYYY-MM-DD для <input type="date">
            if (!str) return '';
            const parts = str.split('.');
            if (parts.length !== 3) return '';
            const [dd, mm, yy] = parts;
            const year = parseInt(yy) + 2000;
            return `${year}-${mm}-${dd}`;
        }
 
        // Вызывается при изменении поля даты — обновляет отображение и сохраняет на сервер
        async function onWeekStartChange() {
            updateWeekRangeDisplay();
            buildTable();
            // Сохраняем на сервер
            const monday = getWeekStartFromInput();
            await fetch('/api/current-week', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ week_start: monday ? dateInputToStr(monday) : null })
            });
        }
 
        // Загружает сохранённую дату понедельника с сервера и восстанавливает поле ввода
        async function loadCurrentWeek() {
            try {
                const res = await fetch('/api/current-week');
                const data = await res.json();
                if (data.week_start) {
                    document.getElementById('week-start-input').value = strToDateInput(data.week_start);
                    updateWeekRangeDisplay();
                }
            } catch(e) {}
        }
 
        // ── Справочники (НСИ) ────────────────────────────────────────────
        // Загружает все справочники с сервера и заполняет select-поля модального окна
        async function loadDictionaries() {
            for (let type of Object.keys(dicts)) {
                const res = await fetch(`/api/${type}`);
                dicts[type] = await res.json();
            }
            fillSelect('modal-group', dicts.groups);
            fillSelect('modal-subject', dicts.subjects);
            fillSelect('modal-teacher', dicts.teachers);
            fillSelect('modal-room', dicts.rooms);
        }
 
        function fillSelect(id, items) {
            const el = document.getElementById(id);
            el.innerHTML = items.map(i => `<option value="${i.value}">${i.value}</option>`).join('');
        }
 
        // Основная функция обновления страницы: справочники + занятия + шаблоны
        async function loadData() {
            await loadDictionaries();
            const res = await fetch('/api/lessons');
            allLessons = await res.json();
            buildTable();
            refreshTemplateInfo();
        }
 
        // ── Шаблоны расписания ───────────────────────────────────────────
        // Запрашивает сервер и подсвечивает кнопки шаблонов (зелёная рамка = есть данные)
        // Также показывает/скрывает крестик-кнопку очистки рядом с каждым шаблоном
        async function refreshTemplateInfo() {
            try {
                const res = await fetch('/api/templates/info');
                const info = await res.json();
                templateInfo = info;
                for (let slot of [1, 2, 3, 4]) {
                    const btn = document.getElementById(`tpl-${slot}`);
                    const slotInfo = info[String(slot)];
                    const hasData = slotInfo && slotInfo.has_data;
                    const weekStart = slotInfo && slotInfo.week_start;
                    // Найти кнопку-крестик рядом с этой кнопкой шаблона
                    const clearBtn = btn.parentElement.querySelector('.tpl-clear-btn');
                    if (hasData) {
                        btn.classList.add('has-data', 'border-green-500', 'text-green-700');
                        btn.classList.remove('border-gray-300', 'text-gray-700');
                        btn.title = weekStart ? `Шаблон ${slot}: ${weekStart}` : `Шаблон ${slot}: есть данные`;
                        if (clearBtn) clearBtn.classList.remove('hidden');
                    } else {
                        btn.classList.remove('has-data', 'border-green-500', 'text-green-700');
                        btn.classList.add('border-gray-300', 'text-gray-700');
                        btn.title = `Шаблон ${slot}: пуст`;
                        if (clearBtn) clearBtn.classList.add('hidden');
                    }
                }
            } catch(e) {}
        }

        // Удаляет все занятия выбранного шаблона после подтверждения пользователем
        async function clearTemplate(slot) {
            if (!confirm(`Очистить шаблон ${slot}?`)) return;
            await fetch(`/api/templates/clear/${slot}`, { method: 'DELETE' });
            refreshTemplateInfo();
        }
 
        // Загружает шаблон в текущее расписание, восстанавливает дату недели
        async function loadTemplate(slot) {
            const slotInfo = templateInfo[String(slot)];
            if (!slotInfo || !slotInfo.has_data) {
                alert(`Шаблон ${slot} пуст — загрузить нечего.`);
                return;
            }
            if (!confirm(`Загрузить шаблон ${slot}?\n\nТекущее расписание будет заменено!`)) return;
            const res = await fetch(`/api/templates/load/${slot}`, { method: 'POST' });
            if (res.ok) {
                const data = await res.json();
                // Восстанавливаем дату недели из шаблона
                if (data.week_start) {
                    document.getElementById('week-start-input').value = strToDateInput(data.week_start);
                    updateWeekRangeDisplay();
                    await fetch('/api/current-week', {
                        method: 'POST',
                        headers: {'Content-Type': 'application/json'},
                        body: JSON.stringify({ week_start: data.week_start })
                    });
                }
                alert(data.message);
                loadData();
            } else {
                const err = await res.json();
                alert(err.detail);
            }
        }
 
        // Открывает модальное окно выбора слота для сохранения шаблона
        function openSaveTemplateModal() {
            selectedSaveSlot = null;
            document.querySelectorAll('.save-slot-btn').forEach(b => {
                b.classList.remove('border-amber-500', 'bg-amber-50', 'text-amber-700');
                b.classList.add('border-gray-300', 'text-gray-700');
            });
            // Пометить занятые слоты серым с замком
            for (let slot of [1, 2, 3, 4]) {
                const btn = document.getElementById(`save-tpl-${slot}`);
                const slotInfo = templateInfo[String(slot)];
                if (slotInfo && slotInfo.has_data) {
                    btn.classList.add('opacity-40', 'cursor-not-allowed');
                    btn.title = `Шаблон ${slot} занят — сначала очистите его`;
                } else {
                    btn.classList.remove('opacity-40', 'cursor-not-allowed');
                    btn.title = `Шаблон ${slot}: свободен`;
                }
            }
            document.getElementById('confirm-save-tpl-btn').disabled = true;
            document.getElementById('save-template-modal').classList.remove('hidden');
        }
 
        // Закрывает модальное окно сохранения шаблона
        function closeSaveTemplateModal() {
            document.getElementById('save-template-modal').classList.add('hidden');
        }
 
        // Выделяет кнопку выбранного слота в модальном окне сохранения
        function selectTemplateSlot(slot) {
            const slotInfo = templateInfo[String(slot)];
            if (slotInfo && slotInfo.has_data) {
                alert(`Шаблон ${slot} уже занят. Сначала очистите его кнопкой ✕ на главной странице.`);
                return;
            }
            selectedSaveSlot = slot;
            document.querySelectorAll('.save-slot-btn').forEach(b => {
                b.classList.remove('border-amber-500', 'bg-amber-50', 'text-amber-700');
                b.classList.add('border-gray-300', 'text-gray-700');
            });
            const btn = document.getElementById(`save-tpl-${slot}`);
            btn.classList.add('border-amber-500', 'bg-amber-50', 'text-amber-700');
            btn.classList.remove('border-gray-300', 'text-gray-700');
            document.getElementById('confirm-save-tpl-btn').disabled = false;
        }
 
        // Отправляет запрос сохранения текущего расписания в выбранный слот шаблона
        async function confirmSaveTemplate() {
            if (!selectedSaveSlot) return;
            const monday = getWeekStartFromInput();
            const weekStartStr = monday ? dateInputToStr(monday) : null;
            const res = await fetch(`/api/templates/save/${selectedSaveSlot}`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ week_start: weekStartStr })
            });
            closeSaveTemplateModal();
            if (res.ok) {
                const data = await res.json();
                alert(data.message);
                refreshTemplateInfo();
            } else {
                const err = await res.json();
                alert(err.detail);
            }
        }
 
        // ── Построение таблицы расписания ────────────────────────────────
        // Генерирует HTML-таблицу: заголовок с группами + строки по дням/парам
        function buildTable() {
            const groups = dicts.groups.map(g => g.value).sort((a,b) => a.localeCompare(b, 'ru', {sensitivity:'base'}));
            if(!groups.length) return;
 
            let head = `<tr><th rowspan="2" class="p-2 col-day">День</th><th rowspan="2" class="p-2 col-period">№</th>`;
            let subhead = `<tr>`;
            groups.forEach(g => {
                head += `<th colspan="2" class="p-2 bg-blue-50">${g}</th>`;
                subhead += `<th class="col-subject">Дисциплина</th><th class="col-room">Ауд.</th>`;
            });
            tHead.innerHTML = head + `</tr>` + subhead + `</tr>`;
 
            tBody.innerHTML = '';
            daysList.forEach(dayKey => {
                // Получаем дату для этого дня
                const dayDate = getDayDate(dayKey);
                const dayDateStr = dayDate ? `(${formatDate(dayDate)})` : '';
                const dayName = dayKey.split('-')[1];
 
                let isFirst = true;
                for (let period = 1; period <= 5; period++) {
                    let row = period === 5 ? `<tr class="border-b-4 border-gray-400">` : `<tr>`;
                    if (isFirst) {
                        // Ячейка дня: вертикальный текст — название дня сверху, дата снизу
                        row += `<td rowspan="5" class="day-cell bg-gray-50 col-day">
                            <div class="day-cell-inner">
                                ${dayDateStr ? `<span class="day-date-text">${dayDateStr}</span>` : ''}
                                <span class="day-name-text">${dayName} </span>
			    </div>
                        </td>`;
                        isFirst = false;
                    }
                    row += `<td class="p-2 font-bold bg-gray-50 col-period">${period}</td>`;
 
                    groups.forEach(group => {
                        const lesson = allLessons.find(l => l.day === dayKey && l.period === period && l.group_name.toLowerCase() === group.toLowerCase());
                        if (lesson) {
                            row += `<td onclick="openUpdateModal(${lesson.id})" class="p-2 text-left cursor-pointer hover:bg-yellow-50 col-subject">
                                <div class="font-bold">${lesson.subject}</div>
                                <div class="text-[10px] text-gray-500">${lesson.teacher}</div>
                            </td>
                            <td onclick="openUpdateModal(${lesson.id})" class="p-2 font-bold cursor-pointer hover:bg-yellow-50 col-room">${lesson.room}</td>`;
                        } else {
                            row += `<td onclick="openCreateModal('${dayKey}', ${period}, '${group}')" colspan="2" class="p-2 cursor-pointer hover:bg-indigo-50 text-gray-300 text-center">+</td>`;
                        }
                    });
                    tBody.insertAdjacentHTML('beforeend', row + `</tr>`);
                }
            });
        }
 
        // Открывает модальное окно для создания нового занятия
        function openCreateModal(day, period, group) {
            document.getElementById('modal-title').textContent = "Новое занятие";
            document.getElementById('modal-id').value = "";
            document.getElementById('modal-day').value = day;
            document.getElementById('modal-period').value = period;
            document.getElementById('modal-group').value = group;
            btnDelete.classList.add('hidden');
            modal.classList.remove('hidden');
        }
 
        // Открывает модальное окно редактирования существующего занятия
        function openUpdateModal(id) {
            const lesson = allLessons.find(l => l.id === id);
            if (!lesson) return;
            document.getElementById('modal-title').textContent = "Редактировать";
            document.getElementById('modal-id').value = lesson.id;
            document.getElementById('modal-day').value = lesson.day;
            document.getElementById('modal-period').value = lesson.period;
            document.getElementById('modal-group').value = lesson.group_name;
            document.getElementById('modal-subject').value = lesson.subject;
            document.getElementById('modal-teacher').value = lesson.teacher;
            document.getElementById('modal-room').value = lesson.room;
            btnDelete.classList.remove('hidden');
            modal.classList.remove('hidden');
        }
 
        // Закрывает модальное окно занятия
        function closeModal() { modal.classList.add('hidden'); }
 
        modalForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const id = document.getElementById('modal-id').value;
            const payload = {
                day: document.getElementById('modal-day').value,
                period: parseInt(document.getElementById('modal-period').value),
                group_name: document.getElementById('modal-group').value,
                subject: document.getElementById('modal-subject').value,
                teacher: document.getElementById('modal-teacher').value,
                room: document.getElementById('modal-room').value
            };
            const res = await fetch(id ? `/api/lessons/${id}` : '/api/lessons', {
                method: id ? 'PUT' : 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify(payload)
            });
            if (res.ok) { closeModal(); loadData(); } 
            else { const err = await res.json(); alert(err.detail); }
        });
 
        btnDelete.addEventListener('click', async () => {
            const id = document.getElementById('modal-id').value;
            if (id && confirm('Удалить пару?')) {
                await fetch(`/api/lessons/${id}`, { method: 'DELETE' });
                closeModal(); loadData();
            }
        });
 
        document.getElementById('clear-all-btn').addEventListener('click', async () => {
            if (confirm('Очистить всё расписание?')) {
                await fetch('/api/lessons-clear-all', { method: 'DELETE' });
                loadData();
            }
        });
 
        document.getElementById('generator-excel-btn').addEventListener('click', async () => {
            const monday = getWeekStartFromInput();
            let filename = 'Расписание.xlsx';
            if (monday) {
                const saturday = new Date(monday);
                saturday.setDate(monday.getDate() + 5);
                filename = `Расписание занятий на ${formatDate(monday)}-${formatDate(saturday)}.xlsx`;
            }
            const res = await fetch('/api/export-excel');
            if (res.ok) {
                const blob = await res.blob();
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url; a.download = filename; a.click();
                URL.revokeObjectURL(url);
            }
        });
 
        window.addEventListener('DOMContentLoaded', async () => {
            await loadCurrentWeek();
            await loadData();
        });
