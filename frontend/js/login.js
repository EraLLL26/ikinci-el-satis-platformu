renderNav();
const form = document.getElementById('login-form');
const alertBox = document.getElementById('alert');
const btn = document.getElementById('submit-btn');

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(alertBox);
  clearFieldErrors(form);

  const email = form.email.value.trim();
  const password = form.password.value;
  const errors = {};
  if (!email) errors.email = 'E-posta zorunludur.';
  if (!password) errors.password = 'Şifre zorunludur.';
  if (Object.keys(errors).length) return showFieldErrors(form, errors);

  btn.disabled = true;
  try {
    await api('/auth/login', { method: 'POST', body: { email, password } });
    location.href = 'index.html';
  } catch (err) {
    showAlert(alertBox, err.message, 'error');
    btn.disabled = false;
  }
});
