const dicts = [
            { id: 'groups', title: '👥 Учебные группы', placeholder: 'Напр: ИС-32' },
            { id: 'teachers', title: '👨‍🏫 Преподаватели', placeholder: 'Напр: Смирнов А.А.' },
            { id: 'subjects', title: '📚 Дисциплины (Предметы)', placeholder: 'Напр: Веб-дизайн' },
            { id: 'rooms', title: '🚪 Аудитории', placeholder: 'Напр: 402а' }
        ];

        function init() {
            const container = document.getElementById('dictionaries-container');
            container.innerHTML = '';
            
            dicts.forEach(d => {
                const card = `
                    <div class="bg-white p-5 rounded-xl shadow-sm border border-gray-200 flex flex-col h-[400px]">
                        <h2 class="font-bold text-gray-700 text-lg mb-3">${d.title}</h2>
                        <form onsubmit="addItem(event, '${d.id}')" class="flex gap-2 mb-3">
                            <input type="text" id="input-${d.id}" placeholder="${d.placeholder}" class="flex-1 rounded-lg border p-2 text-sm outline-none focus:border-indigo-500" required>
                            <button type="submit" class="bg-indigo-600 text-white px-4 py-2 rounded-lg text-sm font-medium hover:bg-indigo-700">+</button>
                        </form>
                        <div id="list-${d.id}" class="flex-1 overflow-y-auto space-y-1 pr-1 text-sm text-gray-700"></div>
                    </div>
                `;
                container.insertAdjacentHTML('beforeend', card);
                loadDictData(d.id);
            });
        }

        async function loadDictData(type) {
            const res = await fetch(`/api/${type}`);
            const data = await res.json();
            const listContainer = document.getElementById(`list-${type}`);
            listContainer.innerHTML = '';
            
            if(data.length === 0) {
                listContainer.innerHTML = `<div class="text-gray-400 text-center py-4">Список пуст</div>`;
                return;
            }

            data.forEach(item => {
                listContainer.insertAdjacentHTML('beforeend', `
                    <div class="flex justify-between items-center bg-gray-50 p-2 rounded-lg border">
                        <span>${item.value}</span>
                        <button onclick="deleteItem('${type}', ${item.id})" class="text-red-500 hover:text-red-700 font-bold px-1">✕</button>
                    </div>
                `);
            });
        }

        async function addItem(e, type) {
            e.preventDefault();
            const input = document.getElementById(`input-${type}`);
            const response = await fetch(`/api/${type}`, {
                method: 'POST',
                headers: {'Content-Type': 'application/json'},
                body: JSON.stringify({ value: input.value })
            });
            if (response.ok) { input.value = ''; loadDictData(type); } 
            else { const err = await response.json(); alert(err.detail); }
        }

        async function deleteItem(type, id) {
            if(confirm('Удалить элемент из справочника?')) {
                await fetch(`/api/${type}/${id}`, { method: 'DELETE' });
                loadDictData(type);
            }
        }

        window.addEventListener('DOMContentLoaded', init);