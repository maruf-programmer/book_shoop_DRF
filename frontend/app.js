const API = '/api';
const state = {
  token: localStorage.getItem('token') || '',
  user: null,
  books: [],
  categories: [],
  genres: [],
  cart: [],
};

const $ = (selector) => document.querySelector(selector);
const money = (value) => `${Number(value || 0).toLocaleString('uz-UZ')} so'm`;

function authHeaders(extra = {}) {
  return {
    'Content-Type': 'application/json',
    ...(state.token ? { Authorization: `Token ${state.token}` } : {}),
    ...extra,
  };
}

async function request(path, options = {}) {
  const response = await fetch(`${API}${path}`, { ...options, headers: authHeaders(options.headers || {}) });
  const text = await response.text();
  const data = text ? JSON.parse(text) : null;
  if (!response.ok) {
    const detail = data?.detail || Object.values(data || {}).flat().join(' ') || 'Xatolik yuz berdi';
    throw new Error(detail);
  }
  return data;
}

function toast(message, isError = false) {
  const el = $('#toast');
  el.textContent = message;
  el.className = `toast ${isError ? 'error' : ''}`;
  setTimeout(() => el.classList.add('hidden'), 3200);
}

function selectedPayment() {
  return document.querySelector('input[name="payment"]:checked')?.value || 'click';
}

function renderUser() {
  $('#userBadge').textContent = state.user ? `Salom, ${state.user.username}` : 'Mehmon';
  $('#logoutBtn').classList.toggle('hidden', !state.token);
}

function setSession(payload) {
  state.token = payload.token;
  state.user = payload.user;
  localStorage.setItem('token', payload.token);
  renderUser();
  refreshPrivate();
}

async function loadMe() {
  if (!state.token) return;
  try {
    state.user = await request('/auth/me/');
  } catch {
    state.token = '';
    localStorage.removeItem('token');
  }
  renderUser();
}

async function loadLookups() {
  const [categories, genres] = await Promise.all([request('/categories/'), request('/genres/')]);
  state.categories = categories;
  state.genres = genres;
  $('#categoryFilter').innerHTML = '<option value="">Barcha bo\'limlar</option>' + categories.map((item) => `<option value="${item.slug}">${item.name}</option>`).join('');
  $('#genreFilter').innerHTML = '<option value="">Barcha janrlar</option>' + genres.map((item) => `<option value="${item.slug}">${item.name}</option>`).join('');
}

async function loadBooks(featured = false) {
  const params = new URLSearchParams();
  const search = $('#searchInput').value.trim();
  if (search) params.set('search', search);
  if ($('#categoryFilter').value) params.set('category', $('#categoryFilter').value);
  if ($('#genreFilter').value) params.set('genre', $('#genreFilter').value);
  if ($('#orderingFilter').value) params.set('ordering', $('#orderingFilter').value);
  if (featured) params.set('featured', 'true');
  state.books = await request(`/books/?${params.toString()}`);
  renderBooks();
}

function renderStars(book) {
  const full = Math.round(Number(book.rating || 0));
  return Array.from({ length: 5 }, (_, index) => `<button class="star ${index < full ? 'active' : ''}" data-star="${book.id}" data-rating="${index + 1}" title="${index + 1} yulduz">★</button>`).join('');
}

function renderBooks() {
  $('#resultCount').textContent = `${state.books.length} ta kitob`;
  if (state.books.length) {
    const deal = state.books.find((book) => book.is_featured) || state.books[0];
    $('#featuredTitle').textContent = deal.title;
    $('#featuredMeta').textContent = `${deal.author.full_name} • ${deal.category.name} • ${money(deal.rent_price)} ijara`;
  }
  $('#bookGrid').innerHTML = state.books.length ? state.books.map((book) => `
    <article class="product-card">
      <div class="image-wrap">
        <img src="${book.cover_url}" alt="${book.title}">
        <button class="heart ${book.is_liked ? 'liked' : ''}" data-like="${book.id}" title="Yoqtirish">♥</button>
      </div>
      <div class="product-body">
        <div class="labels">
          <span>${book.category.name}</span>
          <span>${book.published_year}</span>
          <span>${book.stock} dona</span>
        </div>
        <h3>${book.title}</h3>
        <p class="muted">${book.author.full_name} • ${book.pages} bet • ${book.language}</p>
        <p class="desc">${book.description}</p>
        <div class="stars">${renderStars(book)} <b>${book.rating}</b></div>
        <div class="price-box">
          <div><span>Sotib olish</span><strong>${money(book.price)}</strong></div>
          <div><span>Ijara</span><strong>${money(book.rent_price)}</strong><small>${book.rent_days} kunlik</small></div>
        </div>
        <div class="rent-line">
          <label>${book.title} uchun ijara kuni</label>
          <input id="rentDays-${book.id}" type="number" min="1" value="${book.rent_days}">
        </div>
        <div class="actions">
          <button data-cart="${book.id}" data-action="buy">Sotib olish</button>
          <button class="outline" data-cart="${book.id}" data-action="rent">Ijaraga olish</button>
        </div>
        <form class="comment-box" data-comment="${book.id}">
          <textarea name="text" placeholder="Kitob haqida fikr qoldiring"></textarea>
          <button class="outline" type="submit">Comment yozish (${book.comments_count})</button>
        </form>
      </div>
    </article>
  `).join('') : '<div class="empty">Kitob topilmadi.</div>';
}

async function refreshPrivate() {
  if (!state.token) {
    state.cart = [];
    $('#cartCount').textContent = '0';
    $('#cartTotal').textContent = money(0);
    $('#cartList').innerHTML = '<div class="stack-item">Savatcha uchun avval tizimga kiring.</div>';
    $('#favoriteList').innerHTML = '<div class="stack-item">Yoqtirgan kitoblar shu yerda chiqadi.</div>';
    $('#loanList').innerHTML = '<div class="stack-item">Ijara daftari login qilingandan keyin ochiladi.</div>';
    return;
  }
  await Promise.all([loadCart(), loadFavorites(), loadLoans()]);
}

async function loadCart() {
  state.cart = await request('/cart/');
  const total = state.cart.reduce((sum, item) => sum + Number(item.line_total), 0);
  $('#cartCount').textContent = state.cart.length;
  $('#cartTotal').textContent = money(total);
  $('#cartList').innerHTML = state.cart.length ? state.cart.map((item) => `
    <div class="stack-item cart-item">
      <strong>${item.book.title}</strong>
      <span>${item.action === 'buy' ? 'Sotib olish' : `${item.rent_days} kunga ijara`} • ${item.quantity} dona</span>
      <b>${money(item.line_total)}</b>
      <button class="outline small" data-remove-cart="${item.id}">O'chirish</button>
    </div>
  `).join('') : '<div class="stack-item">Savatcha bo‘sh.</div>';
}

async function loadFavorites() {
  const items = await request('/favorites/');
  $('#favoriteList').innerHTML = items.length ? items.map((item) => `
    <div class="stack-item">
      <strong>${item.book.title}</strong>
      <span>${item.book.author.full_name} • ${item.book.category.name} • ${money(item.book.rent_price)} ijara</span>
    </div>
  `).join('') : '<div class="stack-item">Hali yoqtirilgan kitob yo‘q.</div>';
}

async function loadLoans() {
  const params = new URLSearchParams();
  if ($('#loanBorrowerSearch').value.trim()) params.set('borrower', $('#loanBorrowerSearch').value.trim());
  if ($('#loanBookSearch').value.trim()) params.set('book', $('#loanBookSearch').value.trim());
  const items = await request(`/loans/?${params.toString()}`);
  $('#loanList').innerHTML = items.length ? items.map((item) => `
    <div class="loan-card">
      <strong>${item.book.title}</strong>
      <span>Olgan foydalanuvchi: ${item.borrower}</span>
      <span>${item.action === 'rent' ? `${item.rent_days} kun ijara` : 'Sotib olingan'} • To'lov: ${item.payment_method}</span>
      <span>Topshirish muddati: ${item.due_date || '-'}</span>
      <span>Holat: ${item.is_returned ? 'Topshirildi' : 'Topshirilmadi'} • ${item.read_status === 'read' ? 'Oqildi' : 'Oqilmadi'}</span>
      ${item.action === 'rent' && !item.is_returned ? `
        <div class="return-box">
          <input type="date" id="returnDate-${item.id}">
          <select id="readStatus-${item.id}">
            <option value="read">Oqib chiqildim</option>
            <option value="unread">Oqilmadi</option>
          </select>
          <button class="small" data-return="${item.id}">Topshirildi</button>
        </div>
      ` : ''}
    </div>
  `).join('') : '<div class="stack-item">Ijara yoki buyurtma topilmadi.</div>';
}

$('#loginForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    setSession(await request('/auth/login/', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(event.target))) }));
    toast('Tizimga kirdingiz.');
    await loadBooks();
  } catch (error) {
    toast(error.message, true);
  }
});

$('#registerForm').addEventListener('submit', async (event) => {
  event.preventDefault();
  try {
    setSession(await request('/auth/register/', { method: 'POST', body: JSON.stringify(Object.fromEntries(new FormData(event.target))) }));
    toast('Account ochildi.');
    await loadBooks();
  } catch (error) {
    toast(error.message, true);
  }
});

$('#logoutBtn').addEventListener('click', () => {
  state.token = '';
  state.user = null;
  localStorage.removeItem('token');
  renderUser();
  refreshPrivate();
  loadBooks();
});

$('#bookGrid').addEventListener('click', async (event) => {
  const likeId = event.target.dataset.like;
  const cartId = event.target.dataset.cart;
  const starId = event.target.dataset.star;
  try {
    if (likeId) {
      await request(`/books/${likeId}/like/`, { method: 'POST' });
      toast('Yoqtirganlar yangilandi.');
      await Promise.all([loadBooks(), loadFavorites()]);
    }
    if (cartId) {
      const action = event.target.dataset.action;
      await request('/cart/', {
        method: 'POST',
        body: JSON.stringify({
          book_id: Number(cartId),
          action,
          quantity: 1,
          rent_days: Number($(`#rentDays-${cartId}`).value || 14),
        }),
      });
      toast(action === 'rent' ? 'Kitob ijara savatchasiga qo‘shildi.' : 'Kitob sotib olish savatchasiga qo‘shildi.');
      await loadCart();
    }
    if (starId) {
      await request(`/books/${starId}/comments/`, {
        method: 'POST',
        body: JSON.stringify({ text: `${event.target.dataset.rating} yulduz baho berildi.`, rating: Number(event.target.dataset.rating) }),
      });
      toast('Baho saqlandi.');
      await loadBooks();
    }
  } catch (error) {
    toast('Avval tizimga kiring. ' + error.message, true);
  }
});

$('#bookGrid').addEventListener('submit', async (event) => {
  if (!event.target.dataset.comment) return;
  event.preventDefault();
  const text = new FormData(event.target).get('text').trim();
  if (!text) return toast('Fikr matnini yozing.', true);
  try {
    await request(`/books/${event.target.dataset.comment}/comments/`, { method: 'POST', body: JSON.stringify({ text, rating: 5 }) });
    event.target.reset();
    toast('Fikr qo‘shildi.');
    await loadBooks();
  } catch (error) {
    toast('Comment uchun avval kiring. ' + error.message, true);
  }
});

$('#cartList').addEventListener('click', async (event) => {
  if (!event.target.dataset.removeCart) return;
  await request(`/cart/${event.target.dataset.removeCart}/`, { method: 'DELETE' });
  toast('Savatchadan o‘chirildi.');
  await loadCart();
});

$('#checkoutBtn').addEventListener('click', async () => {
  try {
    const order = await request('/orders/checkout/', {
      method: 'POST',
      body: JSON.stringify({ payment_method: selectedPayment(), note: $('#orderNote').value }),
    });
    toast(`Buyurtma yaratildi: ${money(order.total)}`);
    await refreshPrivate();
  } catch (error) {
    toast(error.message, true);
  }
});

$('#loanList').addEventListener('click', async (event) => {
  if (!event.target.dataset.return) return;
  const id = event.target.dataset.return;
  await request(`/loans/${id}/return_book/`, {
    method: 'POST',
    body: JSON.stringify({
      returned_at: $(`#returnDate-${id}`).value,
      read_status: $(`#readStatus-${id}`).value,
    }),
  });
  toast('Kitob topshirildi deb belgilandi.');
  await loadLoans();
});

['categoryFilter', 'genreFilter', 'orderingFilter'].forEach((id) => {
  $(`#${id}`).addEventListener('input', () => loadBooks());
});
$('#searchBtn').addEventListener('click', () => loadBooks());
$('#searchInput').addEventListener('input', () => loadBooks());
$('#loadFeatured').addEventListener('click', () => loadBooks(true));
$('#loanSearchBtn').addEventListener('click', () => loadLoans());

(async function init() {
  try {
    await loadMe();
    await loadLookups();
    await loadBooks();
    await refreshPrivate();
  } catch (error) {
    toast(error.message, true);
  }
})();
