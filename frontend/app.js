const byId = id => document.getElementById(id);
const input = byId('file');
const drop = byId('drop-zone');
const format = byId('format');
const error = byId('error');
const creative = byId('try-sound');
const dialog = document.querySelector('dialog');
let formats, file, source;
let preferSound = false;

async function getJson(url) {
  const response = await fetch(url, {signal: AbortSignal.timeout(15000)});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error);
  return data;
}

async function loadFormats() {
  try {
    formats = await getJson('/api/formats');
    for (const [name, targets] of Object.entries(formats)) {
      const row = byId('pairs').insertRow();
      row.insertCell().textContent = name.toUpperCase();
      row.insertCell().textContent = targets.join(', ').toUpperCase();
    }
    drop.disabled = creative.disabled = false;
    byId('retry').hidden = true;
    error.textContent = '';
  } catch {
    error.textContent = 'Сервер недоступен. Проверьте подключение.';
    byId('retry').hidden = false;
  }
}

function reset() {
  input.value = '';
  file = null;
  error.textContent = '';
  drop.hidden = false;
  byId('settings').hidden = byId('result').hidden = true;
  byId('actions').hidden = false;
}

function choose(files) {
  if (!files.length) return;
  reset();
  if (files.length !== 1) return error.textContent = 'Выберите только один файл.';
  const item = files[0];
  const ext = item.name.split('.').pop().toLowerCase();
  source = ext === 'jpeg' ? 'jpg' : ext;
  if (!item.name.includes('.') || !Object.hasOwn(formats, source))
    return error.textContent = 'Неподдерживаемое расширение файла.';
  if (!item.size) return error.textContent = 'Файл пуст.';
  if (item.size > 50 * 1024 ** 2) return error.textContent = 'Файл больше 50 МБ.';
  file = item;
  byId('filename').textContent = file.name;
  byId('size').textContent = Math.ceil(file.size / 1024) + ' КБ';
  byId('extension').textContent = source.toUpperCase();
  format.replaceChildren(...formats[source].map(name => new Option(name.toUpperCase(), name)));
  if (preferSound && isPicture()) format.value = 'wav';
  format.onchange();
  drop.hidden = true;
  byId('settings').hidden = false;
  format.focus();
}

function isPicture() {
  return ['jpg','png','bmp','webp'].includes(source);
}

format.onchange = () => byId('sound').hidden = !(isPicture() && format.value === 'wav');
drop.onclick = () => {
  preferSound = false;
  input.click();
};
creative.onclick = () => {
  preferSound = true;
  input.click();
};
input.onchange = () => choose(Array.from(input.files));
byId('clear').onclick = byId('again').onclick = reset;
byId('retry').onclick = loadFormats;
byId('show-formats').onclick = () => dialog.showModal();
byId('close').onclick = () => dialog.close();
drop.ondragover = event => {
  event.preventDefault();
  drop.classList.add('dragging');
};
drop.ondragleave = () => drop.classList.remove('dragging');
drop.ondrop = event => {
  event.preventDefault();
  drop.classList.remove('dragging');
  preferSound = false;
  if (!drop.disabled) choose(Array.from(event.dataTransfer.files));
};

function upload() {
  const body = new FormData();
  body.append('file', file);
  for (const key of ['format','duration','direction']) body.append(key, byId(key).value);
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open('POST', '/api/convert');
    request.responseType = 'json';
    request.timeout = 120000;
    request.upload.onprogress = event => {
      if (event.lengthComputable) byId('progress').value = event.loaded / event.total * 100;
    };
    request.onerror = request.ontimeout = () => reject(new Error('Загрузка прервана. Повторите попытку.'));
    request.onload = () => {
      if (request.response?.task_id) resolve(request.response.task_id);
      else reject(new Error(request.response?.error || 'Не удалось загрузить файл.'));
    };
    request.send(body);
  });
}

byId('converter').onsubmit = async event => {
  event.preventDefault();
  if (!file || creative.disabled) return;
  creative.disabled = byId('clear').disabled = byId('actions').hidden = true;
  byId('tracking').hidden = false;
  error.textContent = '';
  byId('stage').textContent = 'Загружается…';
  byId('progress').value = 0;
  try {
    const id = await upload();
    byId('stage').textContent = 'Конвертируется…';
    byId('progress').value = 0;
    while (true) {
      await new Promise(resolve => setTimeout(resolve, 1000));
      const state = await getJson('/api/status/' + id);
      byId('progress').value = state.progress;
      if (state.status === 'error') throw new Error(state.error);
      if (state.status === 'done') break;
    }
    byId('download').href = '/api/download/' + id;
    byId('result').hidden = false;
  } catch (reason) {
    error.textContent = 'Ошибка: ' + (reason instanceof TypeError ? 'Нет связи с сервером.' : reason.message);
    byId('actions').hidden = false;
  } finally {
    byId('tracking').hidden = true;
    creative.disabled = byId('clear').disabled = false;
  }
};

loadFormats();
