// ── Глобальное состояние ──────────────────────────────────────────
        let requirements = []; // Список требований к нагрузке (план генерации)

        // Смещение каждого дня от понедельника (0=Пн, 5=Сб)
        const dayOffsets = { "1-ПОНЕДЕЛЬНИК": 0, "2-ВТОРНИК": 1, "3-СРЕДА": 2, "4-ЧЕТВЕРГ": 3, "5-ПЯТНИЦА": 4, "6-СУББОТА": 5 };

        // Форматирует Date в строку «дд.мм.гг»
        function formatDate(d) {
            return String(d.getDate()).padStart(2,'0') + '.' +
                   String(d.getMonth()+1).padStart(2,'0') + '.' +
                   String(d.getFullYear()).slice(-2);
        }

        // Возвращает дату конкретного дня недели по ключу, опираясь на сохранённую дату Пн
        async function getDayDate(dayKey) {
            try {
                const res = await fetch('/api/current-week');
                const data = await res.json();
                if (!data.week_start) return null;
                const parts = data.week_start.split('.');
                const monday = new Date(`20${parts[2]}-${parts[1]}-${parts[0]}T00:00:00`);
                const offset = dayOffsets[dayKey] ?? 0;
                const d = new Date(monday);
                d.setDate(d.getDate() + offset);
                return d;
            } catch(e) { return null; }
        }
        let selectedSaveSlot = null;
        let templateInfo = {};       // Кэш состояния слотов шаблонов
        let dicts = { groups: [], teachers: [], subjects: [], rooms: [] };
        const daysList = ["1-ПОНЕДЕЛЬНИК", "2-ВТОРНИК", "3-СРЕДА", "4-ЧЕТВЕРГ", "5-ПЯТНИЦА", "6-СУББОТА"];

        const reqForm = document.getElementById('req-form');
        const reqList = document.getElementById('req-list');
        const btnAppend = document.getElementById('btn-append');
        const btnRebuild = document.getElementById('btn-rebuild');
        const tHead = document.getElementById('table-head');
        const tBody = document.getElementById('table-body');

        // ── Справочники (НСИ) ────────────────────────────────────────────
        // Загружает группы, предметы, преподавателей и аудитории с сервера
        async function loadDictionaries() {
            try {
                dicts.groups = (await (await fetch('/api/groups')).json()) || [];
                dicts.teachers = (await (await fetch('/api/teachers')).json()) || [];
                dicts.subjects = (await (await fetch('/api/subjects')).json()) || [];
                dicts.rooms = (await (await fetch('/api/rooms')).json()) || [];
            } catch(e) {
                console.error("Ошибка загрузки справочников", e);
            }
            document.getElementById('req-group').innerHTML = dicts.groups.map(g => `<option value="${g.value}">${g.value}</option>`).join('');
            document.getElementById('req-subject').innerHTML = dicts.subjects.map(s => `<option value="${s.value}">${s.value}</option>`).join('');
            document.getElementById('req-teacher').innerHTML = dicts.teachers.map(t => `<option value="${t.value}">${t.value}</option>`).join('');
            document.getElementById('req-room').innerHTML = dicts.rooms.map(r => `<option value="${r.value}">${r.value}</option>`).join('');
        }

        // ====== ШАБЛОНЫ ======
        // Обновляет визуальное состояние кнопок шаблонов:
        // зелёная рамка = есть данные, показывает/скрывает крестик очистки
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

        // Загружает шаблон в текущее расписание, обновляет таблицу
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
                alert(data.message);
                loadTable();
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
            document.getElementById('confirm-save-tpl-btn').disabled = true;
            document.getElementById('save-template-modal').classList.remove('hidden');
        }

        // Закрывает модальное окно сохранения шаблона
        function closeSaveTemplateModal() {
            document.getElementById('save-template-modal').classList.add('hidden');
        }

        // Подсвечивает выбранный слот в модальном окне сохранения
        function selectTemplateSlot(slot) {
            const slotInfo = templateInfo[String(slot)];
            if (slotInfo && slotInfo.has_data) {
                alert(`Шаблон ${slot} уже занят. Сначала очистите его кнопкой ✕ рядом с кнопкой шаблона.`);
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

        // Сохраняет текущее расписание в выбранный слот шаблона
        async function confirmSaveTemplate() {
            if (!selectedSaveSlot) return;
            const res = await fetch(`/api/templates/save/${selectedSaveSlot}`, { method: 'POST' });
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

        // ── Форма учебной нагрузки ───────────────────────────────────────
        reqForm.addEventListener('submit', (e) => {
            e.preventDefault();
            const newReq = {
                group_name: document.getElementById('req-group').value,
                subject: document.getElementById('req-subject').value,
                teacher: document.getElementById('req-teacher').value,
                room: document.getElementById('req-room').value,
                lessons_count: parseInt(document.getElementById('req-count').value)
            };
            if (!newReq.group_name || !newReq.subject) return alert("Заполните группу и дисциплину");
            requirements.push(newReq);
            renderRequirements();
        });

        // Перерисовывает список требований в левой панели + управляет кнопками генерации
        function renderRequirements() {
            reqList.innerHTML = '';
            const hasReq = requirements.length > 0;
            btnAppend.classList.toggle('hidden', !hasReq);
            btnRebuild.classList.toggle('hidden', !hasReq);
            requirements.forEach((r, i) => {
                reqList.insertAdjacentHTML('beforeend', `
                    <div class="p-3 bg-gray-50 border rounded-lg flex justify-between items-center">
                        <span><b>${r.group_name}</b>: ${r.subject} (${r.lessons_count} пар)</span>
                        <button onclick="requirements.splice(${i},1); renderRequirements()" class="text-red-600 font-bold text-lg leading-none">x</button>
                    </div>
                `);
            });
        }

        btnAppend.addEventListener('click', () => triggerGeneration(true));
        btnRebuild.addEventListener('click', async () => {
            if (confirm("Очистить всё расписание и сгенерировать заново?")) {
                await fetch('/api/lessons-clear-all', { method: 'DELETE' });
                triggerGeneration(false);
            }
        });

        // Отправляет план нагрузки на сервер для автоматической генерации расписания
        // mergeExisting=true — добавить к существующему; false — сначала очистить
        async function triggerGeneration(mergeExisting) {
            const res = await fetch('/api/generate', {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ requirements: requirements, merge_existing: mergeExisting })
            });
            if (res.ok) {
                alert("Расписание успешно сгенерировано!");
                requirements = [];
                renderRequirements();
                loadTable();
            } else {
                const err = await res.json();
                alert(err.detail || "Ошибка при генерации");
            }
        }

        // ── Таблица расписания ───────────────────────────────────────────
        // Загружает текущие занятия с сервера и строит таблицу-шахматку,
        // идентичную главной странице (вертикальный день, sticky оба столбца, даты)
        async function loadTable() {
            let lessons = [];
            try {
                const res = await fetch('/api/lessons');
                if (res.ok) lessons = await res.json();
            } catch(e) {}

            const groups = dicts.groups.map(g => g.value).sort((a,b) => a.localeCompare(b, 'ru', {sensitivity: 'base'}));

            // Строим двухуровневую шапку: группы сверху, дисциплина/аудитория снизу
            let headHTML = `<tr><th rowspan="2" class="p-2 col-day">День</th><th rowspan="2" class="p-2 col-period">№</th>`;
            let subHTML  = `<tr>`;
            groups.forEach(g => {
                headHTML += `<th colspan="2" class="p-2 bg-blue-50">${g}</th>`;
                subHTML  += `<th class="col-subject">Дисциплина</th><th class="col-room">Ауд.</th>`;
            });
            tHead.innerHTML = headHTML + `</tr>` + subHTML + `</tr>`;

            tBody.innerHTML = '';

            // Заранее загружаем даты для всех дней (один запрос к API)
            const weekRes = await fetch('/api/current-week').catch(() => null);
            const weekData = weekRes ? await weekRes.json().catch(() => ({})) : {};
            const weekStart = weekData.week_start || null;

            function getDayDateLocal(dayKey) {
                if (!weekStart) return null;
                const parts = weekStart.split('.');
                const monday = new Date(`20${parts[2]}-${parts[1]}-${parts[0]}T00:00:00`);
                const offset = dayOffsets[dayKey] ?? 0;
                const d = new Date(monday);
                d.setDate(d.getDate() + offset);
                return d;
            }

            daysList.forEach(dayKey => {
                const dayName = dayKey.split('-')[1];
                const dayDate = getDayDateLocal(dayKey);
                const dayDateStr = dayDate ? `(${formatDate(dayDate)})` : '';

                let isFirst = true;
                for (let p = 1; p <= 5; p++) {
                    // Утолщённая нижняя граница после последней пары дня
                    let row = p === 5 ? `<tr class="border-b-4 border-gray-400">` : `<tr>`;

                    if (isFirst) {
                        // Ячейка дня: вертикальный текст — название дня + дата
                        row += `<td rowspan="5" class="day-cell bg-gray-50 col-day">
				<div class="day-cell-inner">
                                ${dayDateStr ? `<span class="day-date-text">${dayDateStr}</span>` : ''}
                                <span class="day-name-text">${dayName} </span>
                            </div>
                        </td>`;
                        isFirst = false;
                    }

                    row += `<td class="p-2 font-bold bg-gray-50 col-period">${p}</td>`;

                    groups.forEach(group => {
                        const lesson = lessons.find(l => l.day === dayKey && l.period === p &&
                            l.group_name.toLowerCase() === group.toLowerCase());
                        if (lesson) {
                            // Заполненная ячейка: предмет + преподаватель / аудитория
                            row += `<td class="p-2 text-left col-subject">
                                        <div class="font-bold text-xs">${lesson.subject}</div>
                                        <div class="text-[10px] text-gray-500">${lesson.teacher}</div>
                                    </td>
                                    <td class="p-2 font-bold text-xs col-room">${lesson.room}</td>`;
                        } else {
                            // Пустая ячейка
                            row += `<td colspan="2" class="p-2 text-gray-300 text-center text-xs">—</td>`;
                        }
                    });

                    tBody.insertAdjacentHTML('beforeend', row + `</tr>`);
                }
            });

            refreshTemplateInfo();
        }

        document.getElementById('generator-excel-btn').addEventListener('click', async () => {
            let filename = 'Расписание.xlsx';
            try {
                const res = await fetch('/api/current-week');
                const data = await res.json();
                if (data.week_start) {
                    const parts = data.week_start.split('.');
                    const monday = new Date(`20${parts[2]}-${parts[1]}-${parts[0]}T00:00:00`);
                    const saturday = new Date(monday);
                    saturday.setDate(monday.getDate() + 5);
                    filename = `Расписание занятий на ${formatDate(monday)}-${formatDate(saturday)}.xlsx`;
                }
            } catch(e) {}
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
            await loadDictionaries();
            await loadTable();
        });
