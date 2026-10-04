// Относительный путь: запросы уходят на тот же nginx, который отдал страницу, поэтому CORS не нужен
const API = "/api/v1";

const errorBox = document.getElementById("error");
const sellerForm = document.getElementById("seller-form");
const bookForm = document.getElementById("book-form");

let sellers = [];

// Обертка над fetch: отправляет JSON и превращает ответ с ошибкой в исключение
async function api(method, path, body) {
  const options = { method, headers: {} };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  const response = await fetch(API + path, options);
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(formatDetail(data.detail) || `${response.status} ${response.statusText}`);
  }
  return response.status === 204 ? null : response.json();
}

// FastAPI отдает detail строкой или (для ошибок валидации 422) списком {loc, msg}
function formatDetail(detail) {
  if (!detail) return "";
  if (typeof detail === "string") return detail;
  return detail.map((e) => `${e.loc.slice(1).join(".")}: ${e.msg}`).join("; ");
}

function showError(message) {
  errorBox.textContent = message;
  errorBox.hidden = !message;
}

function field(form, name) {
  return form.elements.namedItem(name);
}

// Ячейки создаются через textContent, а не innerHTML: HTML из данных не выполнится (защита от XSS)
function cell(text) {
  const td = document.createElement("td");
  td.textContent = text;
  return td;
}

function button(label, onClick, className) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.textContent = label;
  if (className) btn.className = className;
  btn.addEventListener("click", onClick);
  return btn;
}

function actionsCell(onEdit, onDelete) {
  const td = document.createElement("td");
  td.className = "row-actions";
  td.append(button("Изменить", onEdit, "secondary"), button("Удалить", onDelete, "danger"));
  return td;
}

function emptyRow(columns, text) {
  const tr = document.createElement("tr");
  const td = cell(text);
  td.colSpan = columns;
  td.className = "muted";
  tr.append(td);
  return tr;
}

// Загрузка

async function loadAll() {
  try {
    const [sellersData, booksData] = await Promise.all([api("GET", "/sellers/"), api("GET", "/books/")]);
    sellers = sellersData;
    renderSellers();
    renderSellerSelect();
    renderBooks(booksData.books);
  } catch (err) {
    showError(`Не удалось загрузить данные: ${err.message}`);
  }
  loadHealth();
}

// Показывает версию и экземпляр бэкенда, который ответил (видно, как nginx чередует реплики)
async function loadHealth() {
  const footer = document.getElementById("footer");
  try {
    const response = await fetch("/health");
    const data = await response.json();
    footer.textContent = `Версия ${data.version}, ответил экземпляр бэкенда ${data.instance}`;
  } catch {
    footer.textContent = "Бэкенд недоступен";
  }
}

// Отрисовка

function renderSellers() {
  const body = document.getElementById("sellers-body");
  body.replaceChildren();
  if (sellers.length === 0) {
    body.append(emptyRow(6, "Продавцов пока нет"));
    return;
  }
  for (const s of sellers) {
    const tr = document.createElement("tr");
    tr.append(cell(s.id), cell(s.first_name), cell(s.last_name), cell(s.email), cell(s.books.length), actionsCell(() => editSeller(s), () => deleteSeller(s)));
    body.append(tr);
  }
}

function renderBooks(books) {
  const body = document.getElementById("books-body");
  body.replaceChildren();
  if (books.length === 0) {
    body.append(emptyRow(7, "Книг пока нет"));
    return;
  }
  const sellerNames = new Map(sellers.map((s) => [s.id, `${s.first_name} ${s.last_name}`]));
  for (const b of books) {
    const tr = document.createElement("tr");
    tr.append(cell(b.id), cell(b.title), cell(b.author), cell(b.year), cell(b.pages), cell(sellerNames.get(b.seller_id) ?? `#${b.seller_id}`), actionsCell(() => editBook(b), () => deleteBook(b)));
    body.append(tr);
  }
}

// Выпадающий список продавцов в форме книги. Без продавцов форма книги недоступна
function renderSellerSelect() {
  const select = document.getElementById("seller-select");
  const selected = select.value;
  select.replaceChildren();
  for (const s of sellers) {
    const option = document.createElement("option");
    option.value = s.id;
    option.textContent = `${s.first_name} ${s.last_name} (${s.email})`;
    select.append(option);
  }
  if (sellers.some((s) => String(s.id) === selected)) select.value = selected;

  document.getElementById("book-fields").disabled = sellers.length === 0;
  document.getElementById("book-form-hint").hidden = sellers.length > 0;
}

// Сохранение: если в скрытом поле id есть значение - обновляем (PUT), иначе создаем (POST)

async function save(basePath, id, data, resetForm) {
  try {
    if (id) await api("PUT", basePath + id, data);
    else await api("POST", basePath, data);
    showError("");
    resetForm();
    await loadAll();
  } catch (err) {
    showError(err.message);
  }
}

async function remove(path) {
  try {
    await api("DELETE", path);
    showError("");
    await loadAll();
  } catch (err) {
    showError(err.message);
  }
}

// Продавцы

sellerForm.addEventListener("submit", (event) => {
  event.preventDefault(); // не перезагружать страницу, как при обычной отправке формы
  const data = { first_name: field(sellerForm, "first_name").value.trim(), last_name: field(sellerForm, "last_name").value.trim(), email: field(sellerForm, "email").value.trim() };
  save("/sellers/", field(sellerForm, "id").value, data, resetSellerForm);
});

function editSeller(s) {
  field(sellerForm, "id").value = s.id;
  field(sellerForm, "first_name").value = s.first_name;
  field(sellerForm, "last_name").value = s.last_name;
  field(sellerForm, "email").value = s.email;
  document.getElementById("seller-form-title").textContent = `Редактирование продавца #${s.id}`;
  sellerForm.scrollIntoView({ behavior: "smooth" });
}

function resetSellerForm() {
  sellerForm.reset();
  field(sellerForm, "id").value = "";
  document.getElementById("seller-form-title").textContent = "Новый продавец";
}

function deleteSeller(s) {
  const warning = s.books.length ? ` Вместе с ним удалятся его книги: ${s.books.length} шт.` : "";
  if (!confirm(`Удалить продавца ${s.first_name} ${s.last_name}?${warning}`)) return;
  if (field(sellerForm, "id").value === String(s.id)) resetSellerForm();
  remove(`/sellers/${s.id}`);
}

// Книги

bookForm.addEventListener("submit", (event) => {
  event.preventDefault();
  const data = {
    title: field(bookForm, "title").value.trim(),
    author: field(bookForm, "author").value.trim(),
    year: Number(field(bookForm, "year").value),
    pages: Number(field(bookForm, "pages").value),
    seller_id: Number(field(bookForm, "seller_id").value),
  };
  save("/books/", field(bookForm, "id").value, data, resetBookForm);
});

function editBook(b) {
  field(bookForm, "id").value = b.id;
  field(bookForm, "title").value = b.title;
  field(bookForm, "author").value = b.author;
  field(bookForm, "year").value = b.year;
  field(bookForm, "pages").value = b.pages;
  field(bookForm, "seller_id").value = b.seller_id;
  document.getElementById("book-form-title").textContent = `Редактирование книги #${b.id}`;
  bookForm.scrollIntoView({ behavior: "smooth" });
}

function resetBookForm() {
  bookForm.reset();
  field(bookForm, "id").value = "";
  document.getElementById("book-form-title").textContent = "Новая книга";
}

function deleteBook(b) {
  if (!confirm(`Удалить книгу "${b.title}"?`)) return;
  if (field(bookForm, "id").value === String(b.id)) resetBookForm();
  remove(`/books/${b.id}`);
}

// Старт

for (const btn of document.querySelectorAll("[data-cancel]")) {
  btn.addEventListener("click", () => (btn.form === sellerForm ? resetSellerForm() : resetBookForm()));
}
field(bookForm, "year").max = new Date().getFullYear();
loadAll();
