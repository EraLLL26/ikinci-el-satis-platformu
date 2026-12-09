renderNav();
const form = document.getElementById('register-form');
const alertBox = document.getElementById('alert');
const btn = document.getElementById('submit-btn');

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  hideAlert(alertBox);
  clearFieldErrors(form);

  const fullName = form.fullName.value.trim();
  const email = form.email.value.trim();
  const password = form.password.value;

  if (password !== form.password2.value) {
    showFieldErrors(form, { password2: 'Şifreler eşleşmiyor.' });
    return;
  }

  btn.disabled = true;
  try {
    await api('/auth/register', { method: 'POST', body: { fullName, email, password } });
    showAlert(alertBox, 'Kayıt başarılı! Giriş sayfasına yönlendiriliyorsunuz...', 'success');
    setTimeout(() => (location.href = 'login.html'), 1200);
  } catch (err) {
    showFieldErrors(form, err.errors);
    showAlert(alertBox, err.message, 'error');
    btn.disabled = false;
  }
});
